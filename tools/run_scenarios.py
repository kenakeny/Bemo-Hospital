#!/usr/bin/env python3
"""Offline scenario runner: static / dynamic / high_traffic / emergency, A* vs Dijkstra.

No ROS or Gazebo needed.  It drives the SAME MissionController the ROS node
uses, on YOUR saved SLAM map (src/bemo_control/maps/hospital_map.pgm), while a ground-truth world
(from make_world_compact.py) provides a simulated 5 Hz LiDAR, walking people and a corridor blocker.

    python3 tools/run_scenarios.py                       # everything -> results/
    python3 tools/run_scenarios.py --scenario emergency --algorithm astar
    python3 tools/run_scenarios.py --benchmark-only

What it does not model: wheel slip, SLAM drift, LiDAR noise, the robot's own shell (that is why the
node limits the scan to +-2.0 rad).  Collision = robot centre closer than ROBOT_R to a solid.
"""
import argparse
import csv
import math
import os
import re
import sys
import time
from multiprocessing import Pool

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "src", "robot_workshop"))
sys.path.insert(0, os.path.join(ROOT, "src", "hospital_obstacles"))
sys.path.insert(0, HERE)

import offline_nav_check as onc                                         # noqa: E402
from hospital_obstacles import agent_model                              # noqa: E402
from robot_workshop.grid_tools import GridInfo                          # noqa: E402
from robot_workshop.hospital_nav_core import PLACES, plan_route        # noqa: E402
from robot_workshop.motion import ROBOT, Pose, slew, step              # noqa: E402
from robot_workshop.scenario_core import MissionController, Scan      # noqa: E402

MAP_YAML = os.path.join(ROOT, "src", "bemo_control", "maps", "hospital_map.yaml")
AGENTS_YAML = os.path.join(ROOT, "src", "hospital_obstacles", "config", "agents_24x14.yaml")
OFF = onc.mw.SPAWN                  # map frame = world - (1.5, 7.0)
ROBOT_R = ROBOT.footprint_radius    # unified physical footprint from motion.py (0.310 m)
PERSON_R = 0.25
DT = 0.05
SCAN_EVERY = 4                      # 5 Hz LiDAR
CONTROLLER = "pursuit"
ALGORITHMS = ("astar", "dijkstra", "astar8")

EMERGENCY_AT_S = 20   # s after start: R1 has its item (picked ~10 s) and is driving to the Laboratory
EMERGENCY = dict(id="E1", destination="Ward", priority=5, authorization=1, payload="emergency supplies")

# blocked corridor (emergency): two stretchers across the corridor, map frame (x0, y0, x1, y1)
BLOCKER = (10.3 - OFF[0], 5.6 - OFF[1], 10.9 - OFF[0], 8.4 - OFF[1])

SCENARIOS = {
    "static": dict(agents="static", blocker=False, tasks=[
        (0, dict(id="S1", pickup="Pharmacy", destination="Ward", priority=2)),
        (0, dict(id="S2", pickup="Laboratory", destination="Reception", priority=1)),
        (0, dict(id="S3", pickup="Pharmacy", destination="Emergency", priority=1))]),
    "dynamic": dict(agents="dynamic", blocker=False, tasks=[
        (0, dict(id="D1", pickup="Pharmacy", destination="Ward", priority=2)),
        (0, dict(id="D2", pickup="Laboratory", destination="Reception", priority=1)),
        (0, dict(id="D3", pickup="Pharmacy", destination="Emergency", priority=1))]),
    "high_traffic": dict(agents="high_traffic", blocker=False, tasks=[
        (0, dict(id="H1", pickup="Pharmacy", destination="Ward", priority=2)),
        (0, dict(id="H2", pickup="Laboratory", destination="Reception", priority=1)),
        (0, dict(id="H3", pickup="Pharmacy", destination="Emergency", priority=1)),
        (0, dict(id="H4", pickup="Reception", destination="Laboratory", priority=1))]),
    # a -> b -> c: M1 = Pharmacy (a) -> Laboratory (b).  The emergency at c = Ward is injected at
    # --emergency-at seconds (default 30 s, BEMO is then driving from a to b), see EMERGENCY.
    "emergency_reroute": dict(agents="dynamic", blocker=False, tasks=[
        (0, dict(id="M1", pickup="Pharmacy", destination="Laboratory", priority=1))]),
    "emergency": dict(agents="dynamic", blocker=False, tasks=[
        (0, dict(id="R1", pickup="Pharmacy", destination="Laboratory", priority=1)),
        (0, dict(id="R2", pickup="Reception", destination="Ward", priority=1)),
        (0, dict(id="R3", pickup="Laboratory", destination="Reception", priority=1)),
        # urgent ICU order (ICU needs level 2) while R1 is under way: BEMO reroutes, then resumes R1
        (EMERGENCY_AT_S, dict(id="U1", pickup="Emergency", destination="ICU", priority=5, authorization=2))]),
}


# ---------------------------------------------------------------- map and world
def read_map(yaml_file):
    text = open(yaml_file).read()
    res = float(re.search(r"resolution:\s*([\d.]+)", text).group(1))
    ox, oy = [float(v) for v in re.search(r"origin:\s*\[([^\]]+)\]", text).group(1).split(",")[:2]]
    img = re.search(r"image:\s*(\S+)", text).group(1)
    raw = open(os.path.join(os.path.dirname(yaml_file), img), "rb").read()
    m = re.match(rb"P5\s+(?:#[^\n]*\n\s*)*(\d+)\s+(\d+)\s+(\d+)\s", raw)
    w, h = int(m.group(1)), int(m.group(2))
    pix = np.frombuffer(raw[m.end():], dtype=np.uint8).reshape(h, w)[::-1]
    grid = np.full((h, w), -1, dtype=np.int8)
    grid[pix >= 250] = 0
    grid[pix <= 5] = 100
    return grid, GridInfo(res, ox, oy, w, h)


class World:
    """Ground truth: static solids + people + blocker, and a LiDAR that ray-casts into them."""

    def __init__(self, scenario, boxes=()):
        self.people_scale = 1.0              # 0.4 = people walk at 40 % of the yaml speeds (as in Gazebo v7)
        self.boxes = list(boxes)            # random fixed boxes (map frame), see robot_workshop/random_obstacles.py
        truth, self.info = onc.build_truth()
        self.occ = truth >= 65
        from scipy import ndimage
        self.dist = ndimage.distance_transform_edt(~self.occ) * self.info.resolution
        cfg = agent_model.load_config(AGENTS_YAML)
        self.agents = agent_model.build_agents(cfg, SCENARIOS[scenario]["agents"], True)
        self.blocker = BLOCKER if SCENARIOS[scenario]["blocker"] else None
        self.rays = np.linspace(-2.356, 2.356, 180)
        self.samples = np.arange(0.12, 10.0, 0.03)

    def people(self, t):
        return np.array([(x - OFF[0], y - OFF[1]) for x, y in (a.position(t * self.people_scale) for a in self.agents)]
                        ).reshape(-1, 2)

    def static_hit(self, pts):
        r = self.info.resolution
        c = np.floor((pts[..., 0] - self.info.origin_x) / r).astype(int)
        rw = np.floor((pts[..., 1] - self.info.origin_y) / r).astype(int)
        ok = (rw >= 0) & (rw < self.occ.shape[0]) & (c >= 0) & (c < self.occ.shape[1])
        hit = np.zeros(pts.shape[:-1], dtype=bool)
        hit[ok] = self.occ[rw[ok], c[ok]]
        hit[~ok] = True
        if self.blocker is not None:
            x0, y0, x1, y1 = self.blocker
            hit |= ((pts[..., 0] > x0) & (pts[..., 0] < x1) & (pts[..., 1] > y0) & (pts[..., 1] < y1))
        for b in self.boxes:
            hit |= ((np.abs(pts[..., 0] - b["x"]) < b["sx"] / 2) & (np.abs(pts[..., 1] - b["y"]) < b["sy"] / 2))
        return hit

    def _cast_scan(self, t, pose, sensor_x, sensor_yaw):
        lx = pose.x + sensor_x * math.cos(pose.theta)
        ly = pose.y + sensor_x * math.sin(pose.theta)
        ang = self.rays + pose.theta + sensor_yaw
        pts = np.stack([lx + self.samples[None, :] * np.cos(ang)[:, None],
                        ly + self.samples[None, :] * np.sin(ang)[:, None]], axis=-1)
        hit = self.static_hit(pts)
        ppl = self.people(t)
        for px, py in ppl:
            hit |= np.hypot(pts[..., 0] - px, pts[..., 1] - py) < PERSON_R
        first = np.where(hit.any(axis=1), hit.argmax(axis=1), -1)
        ranges = np.where(first >= 0, self.samples[np.maximum(first, 0)], np.inf)
        return Scan(self.rays.copy(), ranges, stamp=t)

    def scan(self, t, pose):
        return self._cast_scan(t, pose, 0.30, 0.0)

    def rear_scan(self, t, pose):
        return self._cast_scan(t, pose, -0.30, math.pi)

    def contact_kind(self, t, pose, limit=ROBOT_R):
        """None when nothing touches BEMO, else 'static', 'person_front' or 'person_rear'."""
        if self.clearance(t, pose) >= limit:
            return None
        for px, py in self.people(t):
            if math.hypot(pose.x - px, pose.y - py) - PERSON_R < limit:
                bearing = math.atan2(py - pose.y, px - pose.x) - pose.theta
                bearing = math.atan2(math.sin(bearing), math.cos(bearing))
                return "person_front" if abs(bearing) <= math.radians(100) else "person_rear"
        return "static"

    def clearance(self, t, pose):
        """Distance from robot centre to the nearest solid (people count with their radius)."""
        r = self.info.resolution
        c = int((pose.x - self.info.origin_x) / r)
        rw = int((pose.y - self.info.origin_y) / r)
        d = self.dist[rw, c] if 0 <= rw < self.dist.shape[0] and 0 <= c < self.dist.shape[1] else 0.0
        for px, py in self.people(t):
            d = min(d, math.hypot(pose.x - px, pose.y - py) - PERSON_R)
        if self.blocker is not None:
            x0, y0, x1, y1 = self.blocker
            dx = max(x0 - pose.x, 0.0, pose.x - x1)
            dy = max(y0 - pose.y, 0.0, pose.y - y1)
            d = min(d, math.hypot(dx, dy))
        for b in self.boxes:
            dx = max(abs(pose.x - b["x"]) - b["sx"] / 2, 0.0)
            dy = max(abs(pose.y - b["y"]) - b["sy"] / 2, 0.0)
            d = min(d, math.hypot(dx, dy))
        return d


def in_forbidden_zone(pose, authorization, exempt_zones=()):
    """True when the robot centre is inside a restricted room its current task may not enter.
    (The map frame is world - (1.5, 7.0) and so are the zone rectangles.)"""
    from robot_workshop.restricted_zones import RESTRICTED_ZONES, has_access
    return any(
        z.contains(pose.x, pose.y)
        and z.name not in exempt_zones
        and not has_access(authorization, z.required_authorization)
        for z in RESTRICTED_ZONES
    )


# ---------------------------------------------------------------- one run
def run(scenario, algorithm, speed=0.30, t_max=1500.0, png_dir=None, controller=CONTROLLER,
        emergency_at=None):
    grid, info = read_map(MAP_YAML)
    world = World(scenario)
    mc = MissionController(grid, info, algorithm=algorithm, speed=speed, dt=DT,
                           controller=controller, smooth=False)   # raw routes, as the live node and RL env
    tasks = list(SCENARIOS[scenario]["tasks"])
    if scenario == "emergency_reroute" and emergency_at is not None:
        tasks.append((emergency_at, dict(EMERGENCY)))    # fixed-time emergency
    pending = sorted(tasks, key=lambda e: e[0])
    # default: the emergency appears 5 s after BEMO has collected the item at a, i.e. while it
    # is driving from a to b (the a -> b -> c example of the brief)
    auto_emergency = scenario == "emergency_reroute" and emergency_at is None
    picked_t = None
    pose, t, k = Pose(0.0, 0.0, 0.0), 0.0, 0
    cmd_v, cmd_w = 0.0, 0.0
    scan = None
    rear_scan = None
    traj, col_steps, near_steps, min_clear, zone_steps = [], 0, 0, 9.9, 0
    kinds = {}
    last_task_key = None
    exit_exempt = set()
    from robot_workshop.restricted_zones import RESTRICTED_ZONES, zones_containing
    t0 = time.time()
    n_tasks = len(pending)
    while t < t_max:
        while pending and pending[0][0] <= t:
            mc.submit(pending.pop(0)[1], t)
        if k % SCAN_EVERY == 0:
            scan = world.scan(t, pose)
            rear_scan = world.rear_scan(t, pose)
        v, w = mc.step(t, pose, scan, rear_scan)
        task_key = (mc.active.task_id, mc.active.stage) if mc.active is not None else None
        if task_key != last_task_key:
            last_task_key = task_key
            exit_exempt = set(zones_containing(pose.x, pose.y, margin=0.05)) if mc.active is not None else set()
        if exit_exempt:
            exit_exempt = {z.name for z in RESTRICTED_ZONES if z.name in exit_exempt and z.contains(pose.x, pose.y)}
        if auto_emergency:
            if picked_t is None and any(e[1] == "PICKED_UP" for e in mc.events):
                picked_t = t
            if picked_t is not None and t >= picked_t + 5.0:
                mc.submit(dict(EMERGENCY), t)
                auto_emergency, n_tasks = False, n_tasks + 1
        cmd_v, cmd_w = slew(cmd_v, cmd_w, v, w, DT)       # same limiter as the live delivery_manager
        pose = step(pose, cmd_v, cmd_w, DT)
        c = world.clearance(t, pose)
        min_clear = min(min_clear, c)
        kind = world.contact_kind(t, pose) if c < ROBOT_R else None
        if kind:
            kinds[kind] = kinds.get(kind, 0) + 1
        near_steps += c < ROBOT_R + 0.10
        if mc.active is not None and in_forbidden_zone(pose, mc.active.authorization, exit_exempt):
            zone_steps += 1
        if k % 4 == 0:
            traj.append((pose.x, pose.y))
        t += DT
        k += 1
        if not pending and not auto_emergency and not mc.busy() and mc.state == "idle":
            break
    rows = []
    for m in mc.metrics.values():
        rows.append(dict(m, scenario=scenario, algorithm=algorithm,
                         duration_s=round((m["t_end"] or t) - (m["t_start"] if m["t_start"] is not None
                                                               else m["t_submit"]), 1)))
    summary = dict(scenario=scenario, algorithm=algorithm, tasks=n_tasks, completed=len(mc.completed),
                   failed=len(mc.failed), denied=len(mc.denied), sim_s=round(t, 1),
                   distance_m=round(sum(r["distance_m"] for r in rows), 1),
                   replans=sum(r["replans"] for r in rows), wait_s=round(sum(r["wait_s"] for r in rows), 1),
                   expanded=sum(r["expanded"] for r in rows), plan_ms=round(sum(r["plan_ms"] for r in rows), 1),
                   static_contact_s=round(kinds.get('static', 0) * DT, 1),
                   person_front_s=round(kinds.get('person_front', 0) * DT, 1),
                   person_rear_s=round(kinds.get('person_rear', 0) * DT, 1), near_miss_s=round(near_steps * DT, 1),
                   min_clearance_m=round(min_clear, 2), guard_stops=mc.guard_stops,
                   takeover_pct=round(100.0 * mc.fallback_ticks / max(1, mc.nav_ticks), 1),
                   restricted_zone_s=round(zone_steps * DT, 1), wall_s=round(time.time() - t0, 1))
    if png_dir:
        save_png(png_dir, scenario, algorithm, grid, info, world, traj, mc)
    return summary, rows, mc.events


def save_png(folder, scenario, algorithm, grid, info, world, traj, mc):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt
    os.makedirs(folder, exist_ok=True)
    fig, ax = plt.subplots(figsize=(11, 6.5))
    ext = [info.origin_x, info.origin_x + info.width * info.resolution,
           info.origin_y, info.origin_y + info.height * info.resolution]
    img = np.where(grid >= 65, 0.0, np.where(grid == 0, 1.0, 0.75))
    ax.imshow(img, cmap="gray", vmin=0, vmax=1, origin="lower", extent=ext)
    tr = np.array(traj)
    ax.plot(tr[:, 0], tr[:, 1], "-", color="tab:blue", lw=1.6, label="BEMO trajectory")
    for name, (x, y) in PLACES.items():
        ax.plot(x, y, "o", color="tab:green", ms=4)
        ax.annotate(name, (x, y), fontsize=7, xytext=(3, 3), textcoords="offset points")
    if world.blocker is not None:
        x0, y0, x1, y1 = world.blocker
        ax.add_patch(plt.Rectangle((x0, y0), x1 - x0, y1 - y0, color="tab:red", alpha=0.7, label="blocker"))
    for a in world.agents:
        p = np.array([(x - OFF[0], y - OFF[1]) for x, y in (a.position(s) for s in np.arange(0, 600, 2))])
        ax.plot(p[:, 0], p[:, 1], ":", color="tab:orange", lw=0.8)
    ax.set_title("%s - %s - %d/%d completed" % (scenario, algorithm, len(mc.completed), len(mc.metrics)))
    ax.legend(loc="lower right", fontsize=7)
    fig.tight_layout()
    fig.savefig(os.path.join(folder, "traj_%s_%s.png" % (scenario, algorithm)), dpi=110)
    plt.close(fig)


# ---------------------------------------------------------------- planner benchmark (56 routes)
def benchmark():
    grid, info = read_map(MAP_YAML)
    names = [n for n in PLACES]
    out = []
    for algo in ALGORITHMS:
        L, E, T, ok = [], [], [], 0
        for a in names:
            for b in names:
                if a == b:
                    continue
                r = plan_route(grid, info, PLACES[a], PLACES[b], 0.40, True, authorization=0,
                               smooth=False, algorithm=algo)
                if not r["ok"]:
                    continue
                ok += 1
                p = r["path_xy"]
                L.append(float(np.sum(np.hypot(*np.diff(p, axis=0).T))))
                E.append(r["expanded"])
                T.append(r["plan_ms"])
        out.append(dict(algorithm=algo, routes_ok=ok, routes=len(names) * (len(names) - 1),
                        mean_length_m=round(float(np.mean(L)), 2), mean_expanded=round(float(np.mean(E))),
                        mean_plan_ms=round(float(np.mean(T)), 1), max_plan_ms=round(float(np.max(T)), 1)))
    return out


def _job(args):
    return run(*args)


def write_csv(path, rows):
    keys = list(dict.fromkeys(k for r in rows for k in r))
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def md_table(rows, cols):
    s = "| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n"
    for r in rows:
        s += "| " + " | ".join(str(r.get(c, "")) for c in cols) + " |\n"
    return s


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--scenario", choices=list(SCENARIOS) + ["all"], default="all")
    ap.add_argument("--algorithm", choices=list(ALGORITHMS) + ["all"], default="all")
    ap.add_argument("--speed", type=float, default=0.35)
    ap.add_argument("--out", default=os.path.join(ROOT, "results"))
    ap.add_argument("--controller", choices=["pursuit", "pid", "ddqn", "ppo", "hybrid_ddqn", "hybrid_ppo"], default="pursuit")
    ap.add_argument("--emergency-at", type=float, default=None,
                    help="emergency_reroute: fixed second for the emergency at c (Ward); default = 5 s after the pickup at a")
    ap.add_argument("--benchmark-only", action="store_true")
    a = ap.parse_args()
    os.makedirs(a.out, exist_ok=True)
    bench = benchmark() if (a.benchmark_only or a.scenario == "all") else []
    if bench:
        print(md_table(bench, list(bench[0])))
    if a.benchmark_only:
        return
    scs = list(SCENARIOS) if a.scenario == "all" else [a.scenario]
    algs = list(ALGORITHMS) if a.algorithm == "all" else [a.algorithm]
    jobs = [(s, g, a.speed, 1500.0, a.out, a.controller, a.emergency_at) for s in scs for g in algs]
    with Pool(min(len(jobs), os.cpu_count() or 1)) as pool:
        res = pool.map(_job, jobs)
    summaries = [r[0] for r in res]
    tasks = [row for r in res for row in r[1]]
    write_csv(os.path.join(a.out, "summary.csv"), summaries)
    write_csv(os.path.join(a.out, "tasks.csv"), tasks)
    if bench:
        write_csv(os.path.join(a.out, "planner_benchmark.csv"), bench)
    with open(os.path.join(a.out, "events.log"), "w") as f:
        for (s, g, *_), r in zip(jobs, res):
            f.write("=== %s / %s\n" % (s, g))
            for ev in r[2]:
                f.write("%7.1f  %-14s %-4s %s\n" % ev)
    cols = ["scenario", "algorithm", "completed", "tasks", "denied", "failed", "sim_s", "distance_m",
            "replans", "wait_s", "expanded", "plan_ms", "static_contact_s", "person_front_s", "person_rear_s", "near_miss_s", "min_clearance_m", "restricted_zone_s"]
    with open(os.path.join(a.out, "RESULTS.md"), "w") as f:
        f.write("# BEMO scenario results (offline, user's saved map)\n\n")
        if bench:
            f.write("## Planner benchmark, 56 routes\n\n" + md_table(bench, list(bench[0])))
        f.write("\n## Scenarios\n\n" + md_table(summaries, cols))
        f.write("\n## Per task\n\n" + md_table(tasks, ["scenario", "algorithm", "task", "priority", "status",
                                                      "duration_s", "distance_m", "planned_m", "replans",
                                                      "wait_s", "preemptions"]))
    print(md_table(summaries, cols))


if __name__ == "__main__":
    main()
