#!/usr/bin/env python3
"""Offline multi-robot hospital benchmark: 1 BEMO vs. 3 BEMOs (SwarmFleet).

Runs the exact same SLAM hospital map (24 x 14 m), kinematics, front+rear LiDAR
raycasting (including peer BEMO footprints as circular obstacles), moving
hospital staff, and restricted-zone safety checks as ``tools/run_scenarios.py``.

Examples:
    python tools/run_multi_scenarios.py --scenario all
    python tools/run_multi_scenarios.py --scenario concurrent_emergency --save results/MULTI_RESULTS.md
"""

from __future__ import annotations

import argparse
import math
import os
import sys
import time
from multiprocessing import Pool
from typing import Any

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "src", "robot_workshop"))
sys.path.insert(0, os.path.join(ROOT, "src", "hospital_obstacles"))
sys.path.insert(0, HERE)

import run_scenarios as rs  # noqa: E402
from hospital_obstacles import agent_model  # noqa: E402
from robot_workshop.motion import ROBOT, Pose, step as motion_step  # noqa: E402
from robot_workshop.restricted_zones import RESTRICTED_ZONES, zones_containing  # noqa: E402
from robot_workshop.scenario_core import Scan  # noqa: E402
from robot_workshop.swarm_core import (  # noqa: E402
    DEFAULT_DOCK_POSES,
    DEFAULT_ROBOT_IDS,
    DiscretePSOScheduler,
    SwarmFleet,
)

ROBOT_R = ROBOT.footprint_radius
PERSON_R = rs.PERSON_R
DT = rs.DT
SCAN_EVERY = rs.SCAN_EVERY
OFF = rs.OFF

# 4 concurrent multi-robot hospital scenarios covering all 7 departments.
MULTI_SCENARIOS: dict[str, dict[str, Any]] = {
    "concurrent_static": {
        "description": "6 concurrent routine deliveries across all 7 departments (no moving people)",
        "agent_ids": [],
        "tasks": [
            (0.0, dict(id="S1", pickup="Pharmacy", destination="Ward", priority=1, authorization=1)),
            (0.0, dict(id="S2", pickup="Laboratory", destination="Reception", priority=1, authorization=1)),
            (0.0, dict(id="S3", pickup="Emergency", destination="Pharmacy", priority=1, authorization=1)),
            (0.0, dict(id="S4", pickup="Reception", destination="ICU", priority=2, authorization=2)),
            (0.0, dict(id="S5", pickup="Ward", destination="Laboratory", priority=1, authorization=1)),
            (0.0, dict(id="S6", pickup="Emergency", destination="Operating_Theatre", priority=2, authorization=3)),
        ],
    },
    "concurrent_dynamic": {
        "description": "6 concurrent deliveries (incl. authorized ICU) + 3 moving hospital staff",
        "agent_ids": [1, 2, 3],
        "tasks": [
            (0.0, dict(id="D1", pickup="Pharmacy", destination="Ward", priority=2, authorization=1)),
            (0.0, dict(id="D2", pickup="Laboratory", destination="Reception", priority=1, authorization=1)),
            (0.0, dict(id="D3", pickup="Pharmacy", destination="Emergency", priority=1, authorization=1)),
            (0.0, dict(id="D4", pickup="Emergency", destination="ICU", priority=3, authorization=2)),
            (0.0, dict(id="D5", pickup="Reception", destination="Laboratory", priority=1, authorization=1)),
            (0.0, dict(id="D6", pickup="Ward", destination="Pharmacy", priority=1, authorization=1)),
        ],
    },
    "concurrent_high_traffic": {
        "description": "6 concurrent deliveries + 4 moving hospital staff in corridors",
        "agent_ids": [1, 2, 5, 6],
        "tasks": [
            (0.0, dict(id="H1", pickup="Pharmacy", destination="Ward", priority=2, authorization=1)),
            (0.0, dict(id="H2", pickup="Laboratory", destination="Reception", priority=1, authorization=1)),
            (0.0, dict(id="H3", pickup="Pharmacy", destination="Emergency", priority=1, authorization=1)),
            (0.0, dict(id="H4", pickup="Reception", destination="Laboratory", priority=1, authorization=1)),
            (0.0, dict(id="H5", pickup="Emergency", destination="ICU", priority=2, authorization=2)),
            (0.0, dict(id="H6", pickup="Ward", destination="Reception", priority=1, authorization=1)),
        ],
    },
    "concurrent_emergency": {
        "description": "5 routine + 2 mid-run emergencies (ICU/OT) + 1 unauthorized OT task + moving staff",
        "agent_ids": [1, 2, 3],
        "tasks": [
            (0.0, dict(id="R1", pickup="Pharmacy", destination="Ward", priority=1, authorization=1)),
            (0.0, dict(id="R2", pickup="Laboratory", destination="Reception", priority=1, authorization=1)),
            (0.0, dict(id="R3", pickup="Pharmacy", destination="Emergency", priority=1, authorization=1)),
            (0.0, dict(id="R4", pickup="Reception", destination="Laboratory", priority=1, authorization=1)),
            (0.0, dict(id="R5", pickup="Ward", destination="Pharmacy", priority=1, authorization=1)),
            (5.0, dict(id="X1", destination="Operating_Theatre", priority=3, authorization=1)),
            (20.0, dict(id="U1", pickup="Emergency", destination="ICU", priority=5, authorization=2)),
            (30.0, dict(id="U2", pickup="Laboratory", destination="Operating_Theatre", priority=5, authorization=3)),
        ],
    },
}


class MultiRobotWorld:
    """Hospital ground-truth world with static map, moving staff, and peer-aware LiDAR."""

    def __init__(self, agent_ids: list[int]):
        self.people_scale = 1.0
        truth, self.info = rs.onc.build_truth()
        self.occ = truth >= 65
        from scipy import ndimage

        self.dist = ndimage.distance_transform_edt(~self.occ) * self.info.resolution
        cfg = agent_model.load_config(rs.AGENTS_YAML)
        by_id = {a["id"]: a for a in cfg["agents"]}
        self.agents = []
        for aid in agent_ids:
            a = by_id[aid]
            wp = a["wp_fixed"] if "wp_fixed" in a else a["wp"]
            self.agents.append(agent_model.Agent(a["id"], a["kind"], a["speed"], a["phase"], wp))
        self.rays = np.linspace(-2.356, 2.356, 180)
        self.samples = np.arange(0.12, 10.0, 0.03)

    def people(self, t: float) -> np.ndarray:
        if not self.agents:
            return np.zeros((0, 2), dtype=float)
        return np.array(
            [(x - OFF[0], y - OFF[1]) for x, y in (a.position(t * self.people_scale) for a in self.agents)],
            dtype=float,
        ).reshape(-1, 2)

    def static_hit(self, pts: np.ndarray) -> np.ndarray:
        r = self.info.resolution
        c = np.floor((pts[..., 0] - self.info.origin_x) / r).astype(int)
        rw = np.floor((pts[..., 1] - self.info.origin_y) / r).astype(int)
        ok = (rw >= 0) & (rw < self.occ.shape[0]) & (c >= 0) & (c < self.occ.shape[1])
        hit = np.zeros(pts.shape[:-1], dtype=bool)
        hit[ok] = self.occ[rw[ok], c[ok]]
        hit[~ok] = True
        return hit

    def _cast_scan(
        self,
        t: float,
        pose: Pose,
        peer_poses: list[Pose],
        sensor_x: float,
        sensor_yaw: float,
    ) -> Scan:
        lx = pose.x + sensor_x * math.cos(pose.theta)
        ly = pose.y + sensor_x * math.sin(pose.theta)
        ang = self.rays + pose.theta + sensor_yaw
        pts = np.stack(
            [
                lx + self.samples[None, :] * np.cos(ang)[:, None],
                ly + self.samples[None, :] * np.sin(ang)[:, None],
            ],
            axis=-1,
        )
        hit = self.static_hit(pts)
        for px, py in self.people(t):
            hit |= np.hypot(pts[..., 0] - px, pts[..., 1] - py) < PERSON_R
        for peer in peer_poses:
            hit |= np.hypot(pts[..., 0] - peer.x, pts[..., 1] - peer.y) < ROBOT_R
        first = np.where(hit.any(axis=1), hit.argmax(axis=1), -1)
        ranges = np.where(first >= 0, self.samples[np.maximum(first, 0)], np.inf)
        return Scan(self.rays.copy(), ranges, stamp=t)

    def scan(self, t: float, pose: Pose, peer_poses: list[Pose]) -> Scan:
        return self._cast_scan(t, pose, peer_poses, 0.30, 0.0)

    def rear_scan(self, t: float, pose: Pose, peer_poses: list[Pose]) -> Scan:
        return self._cast_scan(t, pose, peer_poses, -0.30, math.pi)

    def static_clearance(self, pose: Pose) -> float:
        r = self.info.resolution
        c = int((pose.x - self.info.origin_x) / r)
        rw = int((pose.y - self.info.origin_y) / r)
        if 0 <= rw < self.dist.shape[0] and 0 <= c < self.dist.shape[1]:
            return float(self.dist[rw, c])
        return 0.0

    def person_clearance(self, t: float, pose: Pose) -> float:
        d = float("inf")
        for px, py in self.people(t):
            d = min(d, math.hypot(pose.x - px, pose.y - py) - PERSON_R)
        return d


def run_fleet_scenario(
    scenario_name: str,
    num_robots: int = 3,
    algorithm: str = "astar",
    speed: float = 0.30,
    t_max: float = 1500.0,
    seed: int = 42,
    controller: str | None = None,
) -> dict[str, Any]:
    """Run ``scenario_name`` with ``num_robots`` (1 or 3) using ``SwarmFleet``."""
    spec = MULTI_SCENARIOS[scenario_name]
    grid, info = rs.read_map(rs.MAP_YAML)
    world = MultiRobotWorld(spec["agent_ids"])

    robot_ids = DEFAULT_ROBOT_IDS[:num_robots]
    docks = {rid: DEFAULT_DOCK_POSES[rid] for rid in robot_ids}
    scheduler = DiscretePSOScheduler(nominal_speed=speed, seed=seed)
    ctrl_name = controller or rs.CONTROLLER
    fleet = SwarmFleet(
        grid,
        info,
        robot_ids=robot_ids,
        dock_poses=docks,
        scheduler=scheduler,
        controller_kwargs={"algorithm": algorithm, "speed": speed, "dt": DT, "controller": ctrl_name},
    )

    pending = sorted([(float(ts), dict(td)) for ts, td in spec["tasks"]], key=lambda item: item[0])
    poses = {rid: Pose(d.x, d.y, d.theta) for rid, d in docks.items()}
    scans: dict[str, tuple[Scan | None, Scan | None]] = {rid: (None, None) for rid in robot_ids}
    last_task_key: dict[str, tuple[str, str] | None] = {rid: None for rid in robot_ids}
    exit_exempt: dict[str, set[str]] = {rid: set() for rid in robot_ids}

    peer_contact_steps = 0
    static_contact_steps = 0
    person_contact_steps = 0
    restricted_zone_steps = 0
    min_peer_clearance = float("inf")

    pso_initial_fitness: float | None = None
    pso_final_fitness: float | None = None
    pso_convergence_history: list[float] = []

    t = 0.0
    k = 0
    wall_t0 = time.time()

    while t < t_max:
        batch = []
        while pending and pending[0][0] <= t + 1e-9:
            batch.append(pending.pop(0)[1])
        if batch:
            fleet.submit_tasks(batch, t=t)
            if pso_initial_fitness is None and fleet.last_pso_result is not None:
                hist = fleet.last_pso_result.convergence_history
                pso_convergence_history = [round(v, 2) for v in hist]
                pso_initial_fitness = round(hist[0], 2) if hist else 0.0
                pso_final_fitness = round(hist[-1], 2) if hist else 0.0

        if k % SCAN_EVERY == 0:
            for rid in robot_ids:
                peers = [poses[pid] for pid in robot_ids if pid != rid]
                scans[rid] = (
                    world.scan(t, poses[rid], peers),
                    world.rear_scan(t, poses[rid], peers),
                )

        cmds: dict[str, tuple[float, float]] = {}
        for rid in robot_ids:
            front_scan, rear_scan = scans[rid]
            cmds[rid] = fleet.step_robot(rid, t, poses[rid], front_scan, rear_scan)

            ctrl = fleet.controllers[rid]
            t_key = (ctrl.active.task_id, ctrl.active.stage) if ctrl.active is not None else None
            if t_key != last_task_key[rid]:
                last_task_key[rid] = t_key
                exit_exempt[rid] = (
                    set(zones_containing(poses[rid].x, poses[rid].y, margin=0.05))
                    if ctrl.active is not None
                    else set()
                )
            if exit_exempt[rid]:
                exit_exempt[rid] = {
                    z.name
                    for z in RESTRICTED_ZONES
                    if z.name in exit_exempt[rid] and z.contains(poses[rid].x, poses[rid].y)
                }

        for rid in robot_ids:
            v, w = cmds[rid]
            poses[rid] = motion_step(poses[rid], v, w, DT)

        # Evaluate per-robot static, person, and restricted-zone safety.
        any_static = False
        any_person = False
        any_zone = False
        for rid in robot_ids:
            p = poses[rid]
            if world.static_clearance(p) < ROBOT_R:
                any_static = True
            if world.person_clearance(t, p) < ROBOT_R:
                any_person = True
            ctrl = fleet.controllers[rid]
            if ctrl.active is not None and rs.in_forbidden_zone(p, ctrl.active.authorization, exit_exempt[rid]):
                any_zone = True
        if any_static:
            static_contact_steps += 1
        if any_person:
            person_contact_steps += 1
        if any_zone:
            restricted_zone_steps += 1

        # Evaluate pairwise peer clearance and contact.
        if num_robots > 1:
            step_peer_contact = False
            for i in range(num_robots):
                pi = poses[robot_ids[i]]
                for j in range(i + 1, num_robots):
                    pj = poses[robot_ids[j]]
                    center_d = math.hypot(pi.x - pj.x, pi.y - pj.y)
                    edge_clear = center_d - 2.0 * ROBOT_R
                    if edge_clear < min_peer_clearance:
                        min_peer_clearance = edge_clear
                    if center_d < 2.0 * ROBOT_R:
                        step_peer_contact = True
            if step_peer_contact:
                peer_contact_steps += 1

        t += DT
        k += 1

        if not pending and fleet.all_done():
            break

    summary = fleet.fleet_summary()
    return {
        "scenario": scenario_name,
        "mode": f"{num_robots}-robot",
        "num_robots": num_robots,
        "makespan_s": round(t, 1),
        "completed": summary["completed_count"],
        "failed": summary["failed_count"],
        "rejected": summary["rejected_count"],
        "preemptions": summary["preemptions"],
        "peer_contact_s": round(peer_contact_steps * DT, 2),
        "min_peer_clearance_m": (
            round(min_peer_clearance, 2) if math.isfinite(min_peer_clearance) else "N/A"
        ),
        "static_contact_s": round(static_contact_steps * DT, 2),
        "person_contact_s": round(person_contact_steps * DT, 2),
        "restricted_zone_s": round(restricted_zone_steps * DT, 2),
        "deadlock_breaks": summary["deadlock_breaks"],
        "yield_count": summary["yield_count"],
        "pso_initial_fitness": pso_initial_fitness if pso_initial_fitness is not None else 0.0,
        "pso_final_fitness": pso_final_fitness if pso_final_fitness is not None else 0.0,
        "pso_convergence_history": pso_convergence_history,
        "wall_s": round(time.time() - wall_t0, 1),
    }


def _md_table(rows: list[dict[str, Any]], cols: list[str]) -> str:
    header = "| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n"
    body = ""
    for r in rows:
        body += "| " + " | ".join(str(r.get(c, "")) for c in cols) + " |\n"
    return header + body


def _format_report(
    results: list[dict[str, Any]],
    speedup_rows: list[dict[str, Any]],
) -> str:
    cols = [
        "scenario",
        "mode",
        "makespan_s",
        "completed",
        "failed",
        "rejected",
        "peer_contact_s",
        "min_peer_clearance_m",
        "static_contact_s",
        "person_contact_s",
        "restricted_zone_s",
        "deadlock_breaks",
        "yield_count",
        "pso_initial_fitness",
        "pso_final_fitness",
    ]
    lines = [
        "# Multi-Robot BEMO Benchmark Results (1-Robot vs. 3-Robot SwarmFleet)\n",
        "## Detailed Scenario Metrics\n",
        _md_table(results, cols),
    ]
    if speedup_rows:
        lines.append("\n## Parallelism Speedup Summary (1-Robot vs. 3-Robot)\n")
        lines.append(
            _md_table(
                speedup_rows,
                ["scenario", "1_robot_makespan_s", "3_robot_makespan_s", "speedup", "peer_contact_s", "min_peer_clearance_m"],
            )
        )
    lines.append("\n## PSO Convergence Summary (3-Robot Initial Batch)\n")
    for r in results:
        if r["num_robots"] == 3:
            hist = r["pso_convergence_history"]
            if len(hist) > 10:
                sample_idx = sorted(set([0, 1, 2, 4, 9, 14, 19, 24, 29, len(hist) - 1]))
                curve = ", ".join(f"it{i}={hist[i]}" for i in sample_idx)
            else:
                curve = ", ".join(f"it{i}={v}" for i, v in enumerate(hist))
            lines.append(
                f"- **{r['scenario']}**: initial={r['pso_initial_fitness']}, "
                f"final={r['pso_final_fitness']} ({curve})"
            )
    lines.append("")
    return "\n".join(lines)


def _run_job(job_args: tuple[str, int, str, float, float, int]) -> dict[str, Any]:
    return run_fleet_scenario(*job_args)


def main() -> None:
    parser = argparse.ArgumentParser(description="Offline 1-BEMO vs 3-BEMO SwarmFleet benchmark")
    parser.add_argument(
        "--scenario",
        choices=list(MULTI_SCENARIOS) + ["all"],
        default="all",
        help="Scenario to run (default: all)",
    )
    parser.add_argument(
        "--compare",
        action=argparse.BooleanOptionalAction,
        default=True,
        help="Run both 1-robot baseline and 3-robot swarm and compute speedup (default: True)",
    )
    parser.add_argument(
        "--save",
        default=os.path.join(ROOT, "results", "MULTI_RESULTS.md"),
        help="Path to save Markdown benchmark report (default: results/MULTI_RESULTS.md)",
    )
    parser.add_argument("--algorithm", choices=["astar", "dijkstra", "astar8"], default="astar")
    parser.add_argument("--speed", type=float, default=0.30)
    parser.add_argument("--t-max", type=float, default=1500.0)
    parser.add_argument("--workers", type=int, default=0, help="Parallel worker processes (0 = auto)")
    args = parser.parse_args()

    scenarios = list(MULTI_SCENARIOS) if args.scenario == "all" else [args.scenario]
    modes = [1, 3] if args.compare else [3]
    jobs = [(sc, n, args.algorithm, args.speed, args.t_max, 42) for sc in scenarios for n in modes]

    n_workers = args.workers if args.workers > 0 else min(len(jobs), os.cpu_count() or 1)
    print(f"Running {len(jobs)} benchmark job(s) across {n_workers} worker(s)...", flush=True)
    by_key: dict[tuple[str, int], dict[str, Any]] = {}
    if n_workers > 1 and len(jobs) > 1:
        with Pool(n_workers) as pool:
            for res in pool.imap_unordered(_run_job, jobs):
                by_key[(res["scenario"], res["num_robots"])] = res
                print(
                    f"  {res['scenario']} ({res['mode']}): makespan={res['makespan_s']}s, "
                    f"completed={res['completed']}, failed={res['failed']}, rejected={res['rejected']}, "
                    f"peer_contact={res['peer_contact_s']}s, min_peer_clear={res['min_peer_clearance_m']}m, "
                    f"static={res['static_contact_s']}s, person={res['person_contact_s']}s, "
                    f"zone={res['restricted_zone_s']}s, deadlocks={res['deadlock_breaks']}, "
                    f"yields={res['yield_count']} (wall {res['wall_s']}s)",
                    flush=True,
                )
    else:
        for j in jobs:
            res = _run_job(j)
            by_key[(res["scenario"], res["num_robots"])] = res
            print(
                f"  {res['scenario']} ({res['mode']}): makespan={res['makespan_s']}s, "
                f"completed={res['completed']}, failed={res['failed']}, rejected={res['rejected']}, "
                f"peer_contact={res['peer_contact_s']}s, min_peer_clear={res['min_peer_clearance_m']}m, "
                f"static={res['static_contact_s']}s, person={res['person_contact_s']}s, "
                f"zone={res['restricted_zone_s']}s, deadlocks={res['deadlock_breaks']}, "
                f"yields={res['yield_count']} (wall {res['wall_s']}s)",
                flush=True,
            )
    results = [by_key[(sc, n)] for sc in scenarios for n in modes]

    speedup_rows: list[dict[str, Any]] = []
    if args.compare:
        for sc in scenarios:
            r1 = by_key[(sc, 1)]
            r3 = by_key[(sc, 3)]
            ratio = r1["makespan_s"] / r3["makespan_s"] if r3["makespan_s"] > 0 else 0.0
            speedup_rows.append(
                {
                    "scenario": sc,
                    "1_robot_makespan_s": r1["makespan_s"],
                    "3_robot_makespan_s": r3["makespan_s"],
                    "speedup": f"{ratio:.2f}x",
                    "peer_contact_s": r3["peer_contact_s"],
                    "min_peer_clearance_m": r3["min_peer_clearance_m"],
                }
            )

    report = _format_report(results, speedup_rows)
    print("\n" + report)

    if args.save:
        out_dir = os.path.dirname(os.path.abspath(args.save))
        if out_dir:
            os.makedirs(out_dir, exist_ok=True)
        with open(args.save, "w", encoding="utf-8") as f:
            f.write(report)
        print(f"Saved report to {args.save}")


if __name__ == "__main__":
    main()
