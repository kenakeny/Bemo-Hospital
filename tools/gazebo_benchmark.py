#!/usr/bin/env python3
"""Timed live Gazebo Harmonic benchmark suite across all 3 real scenarios and controllers.

Run inside WSL ROS 2 Jazzy (where Gazebo Harmonic & colcon install/ live):
    source /opt/ros/jazzy/setup.bash && source install/setup.bash
    python3 tools/gazebo_benchmark.py --modes single multi --scenarios static dynamic emergency \
        --controllers pursuit pid ddqn ppo

Supports --dry-run to print the exact matrix without launching Gazebo.
Saves incremental results to results/gazebo_benchmark.csv and results/GAZEBO_BENCHMARK.md.
"""

from __future__ import annotations

import argparse
import csv
import json
import os
import signal
import subprocess
import time
from pathlib import Path

ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = ROOT / "results"
RUN_LOGS_DIR = RESULTS_DIR / "gazebo_runs"

SINGLE_EXPECTED_ROWS = {"static": 3, "dynamic": 3, "emergency": 4}

MULTI_TASK_BATCHES = {
    "static": [
        {"id": "S1", "pickup": "Pharmacy", "destination": "Ward", "priority": 1, "authorization": 1},
        {"id": "S2", "pickup": "Laboratory", "destination": "Reception", "priority": 1, "authorization": 1},
        {"id": "S3", "pickup": "Emergency", "destination": "Pharmacy", "priority": 1, "authorization": 1},
        {"id": "S4", "pickup": "Reception", "destination": "ICU", "priority": 2, "authorization": 2},
    ],
    "dynamic": [
        {"id": "D1", "pickup": "Pharmacy", "destination": "Ward", "priority": 2, "authorization": 1},
        {"id": "D2", "pickup": "Laboratory", "destination": "Reception", "priority": 1, "authorization": 1},
        {"id": "D3", "pickup": "Pharmacy", "destination": "Emergency", "priority": 1, "authorization": 1},
        {"id": "D4", "pickup": "Emergency", "destination": "ICU", "priority": 3, "authorization": 2},
    ],
    "emergency": [
        {"id": "R1", "pickup": "Pharmacy", "destination": "Ward", "priority": 1, "authorization": 1},
        {"id": "R2", "pickup": "Laboratory", "destination": "Reception", "priority": 1, "authorization": 1},
        {"id": "X1", "destination": "Operating_Theatre", "priority": 3, "authorization": 1},
        {"id": "U1", "pickup": "Emergency", "destination": "ICU", "priority": 5, "authorization": 2},
    ],
}
MULTI_EXPECTED_DONE = {"static": 4, "dynamic": 4, "emergency": 3}


def _kill_proc_group(proc: subprocess.Popen | None) -> None:
    if proc is None:
        return
    try:
        os.killpg(os.getpgid(proc.pid), signal.SIGINT)
        proc.wait(timeout=8)
    except Exception:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
        except Exception:
            pass
    subprocess.run(["pkill", "-f", "gz sim"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(2.0)


def _read_single_metrics(csv_path: Path) -> tuple[int, int, float, float]:
    """Return (total_rows, completed_rows, max_sim_s, total_dist_m) from delivery_manager CSV."""
    if not csv_path.is_file():
        return 0, 0, 0.0, 0.0
    rows = []
    with open(csv_path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))
    completed = sum(1 for r in rows if str(r.get("status", "")).lower() in ("completed", "done", "ok"))
    sim_s = 0.0
    dist_m = 0.0
    for r in rows:
        for k in ("finish_s", "sim_s", "duration_s", "elapsed_s"):
            if k in r and r[k]:
                try:
                    sim_s = max(sim_s, float(r[k]))
                except ValueError:
                    pass
        if "distance_m" in r and r["distance_m"]:
            try:
                dist_m += float(r["distance_m"])
            except ValueError:
                pass
    return len(rows), completed, round(sim_s, 1), round(dist_m, 1)


def _run_single(scenario: str, algorithm: str, controller: str, speed: float, timeout_s: float, headless: bool) -> dict:
    RUN_LOGS_DIR.mkdir(parents=True, exist_ok=True)
    tag = f"single_{scenario}_{algorithm}_{controller}"
    metrics_csv = RUN_LOGS_DIR / f"{tag}_metrics.csv"
    history_md = RUN_LOGS_DIR / f"{tag}_history.md"
    log_path = RUN_LOGS_DIR / f"{tag}.log"
    for p in (metrics_csv, history_md):
        if p.is_file():
            p.unlink()

    cmd = [
        "ros2", "launch", "robot_workshop", "delivery_scenario.launch.py",
        f"scenario:={scenario}",
        f"algorithm:={algorithm}",
        f"controller:={controller}",
        f"speed:={speed}",
        f"headless:={'true' if headless else 'false'}",
        "auto_tasks:=true",
        f"metrics_file:={metrics_csv}",
        f"history_file:={history_md}",
    ]
    expected = SINGLE_EXPECTED_ROWS[scenario]
    t0 = time.time()
    status = "TIMEOUT"
    proc = None
    with open(log_path, "w", encoding="utf-8") as lf:
        proc = subprocess.Popen(cmd, stdout=lf, stderr=subprocess.STDOUT, preexec_fn=os.setsid)
        try:
            while time.time() - t0 < timeout_s:
                if proc.poll() is not None:
                    status = "CRASHED"
                    break
                n_rows, _, _, _ = _read_single_metrics(metrics_csv)
                if n_rows >= expected:
                    status = "PASS"
                    break
                time.sleep(2.0)
        finally:
            wall_s = round(time.time() - t0, 1)
            _kill_proc_group(proc)

    n_rows, completed, sim_s, dist_m = _read_single_metrics(metrics_csv)
    return dict(
        mode="single",
        scenario=scenario,
        algorithm=algorithm,
        controller=controller,
        allocator="n/a",
        status=status,
        completed=f"{completed}/{expected}",
        wall_s=wall_s,
        sim_s=sim_s,
        distance_m=dist_m,
    )


class _FleetClient:
    """Native rclpy subscriber/publisher matching multi_control_panel.py (/fleet/status & /delivery_tasks)."""

    def __init__(self) -> None:
        import threading
        import rclpy
        from std_msgs.msg import String

        self._rclpy = rclpy
        self._String = String
        if not rclpy.ok():
            rclpy.init()
        self.node = rclpy.create_node("gazebo_benchmark_client")
        self.latest: dict | None = None
        self.pub = self.node.create_publisher(String, "/delivery_tasks", 10)
        self.node.create_subscription(String, "/fleet/status", self._on_status, 10)
        self._stop = False
        self._thread = threading.Thread(target=self._spin, daemon=True)
        self._thread.start()

    def _on_status(self, msg) -> None:
        try:
            obj = json.loads(msg.data)
            if isinstance(obj, dict):
                self.latest = obj
        except Exception:
            pass

    def _spin(self) -> None:
        while not self._stop and self._rclpy.ok():
            self._rclpy.spin_once(self.node, timeout_sec=0.1)

    def publish_tasks(self, tasks: list[dict]) -> None:
        self.pub.publish(self._String(data=json.dumps(tasks)))

    def close(self) -> None:
        self._stop = True
        self._thread.join(timeout=2.0)
        self.node.destroy_node()


def _run_multi(scenario: str, algorithm: str, controller: str, allocator: str, speed: float, timeout_s: float, headless: bool) -> dict:
    RUN_LOGS_DIR.mkdir(parents=True, exist_ok=True)
    tag = f"multi_{scenario}_{algorithm}_{controller}_{allocator}"
    log_path = RUN_LOGS_DIR / f"{tag}.log"
    cmd = [
        "ros2", "launch", "robot_workshop", "multi_delivery.launch.py",
        f"scenario:={scenario}",
        f"algorithm:={algorithm}",
        f"controller:={controller}",
        f"allocator:={allocator}",
        f"speed:={speed}",
        f"headless:={'true' if headless else 'false'}",
        "rviz:=false",
    ]
    expected_done = MULTI_EXPECTED_DONE[scenario]
    t0 = time.time()
    status = "TIMEOUT"
    completed = 0
    sim_s = 0.0
    proc = None
    client = _FleetClient()
    with open(log_path, "w", encoding="utf-8") as lf:
        proc = subprocess.Popen(cmd, stdout=lf, stderr=subprocess.STDOUT, preexec_fn=os.setsid)
        try:
            # Wait for fleet_node to receive /map and initialize SwarmFleet (summary populated)
            ready = False
            while time.time() - t0 < 60.0:
                st = client.latest
                if st is not None and isinstance(st.get("summary"), dict) and "per_robot" in st["summary"]:
                    ready = True
                    break
                time.sleep(0.5)
            if not ready:
                status = "NO_FLEET"
            else:
                # Allow 15s for Gazebo diff_drive_controllers & AMCL TFs to settle before sending tasks
                time.sleep(15.0)
                t_submit = time.time()
                client.publish_tasks(MULTI_TASK_BATCHES[scenario])
                while time.time() - t_submit < timeout_s:
                    if proc.poll() is not None:
                        status = "CRASHED"
                        break
                    st = client.latest
                    if st is not None and isinstance(st.get("summary"), dict):
                        completed = int(st["summary"].get("completed_count", 0))
                        sim_s = round(float(st.get("t", 0.0)), 1)
                        if completed >= expected_done:
                            status = "PASS"
                            break
                    time.sleep(1.0)
        finally:
            wall_s = round(time.time() - t0, 1)
            client.close()
            _kill_proc_group(proc)

    return dict(
        mode="multi_3x",
        scenario=scenario,
        algorithm=algorithm,
        controller=controller,
        allocator=allocator,
        status=status,
        completed=f"{completed}/{expected_done}",
        wall_s=wall_s,
        sim_s=sim_s,
        distance_m=0.0,
    )


def _save_results(rows: list[dict]) -> None:
    if not rows:
        return
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(RESULTS_DIR / "gazebo_benchmark.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    md = [
        "# Live Gazebo Harmonic Timed Benchmark (All 3 Scenarios)",
        "",
        "| Mode | Scenario | Planner | Controller | Allocator | Status | Completed | Wall Time (s) | Sim Time (s) | Distance (m) |",
        "|---|---|---|---|---|---|---:|---:|---:|---:|",
    ]
    for r in rows:
        md.append(
            f"| `{r['mode']}` | `{r['scenario']}` | `{r['algorithm']}` | `{r['controller']}` | `{r['allocator']}` | "
            f"**{r['status']}** | {r['completed']} | {r['wall_s']:.1f} | {r['sim_s']:.1f} | {r['distance_m']:.1f} |"
        )
    (RESULTS_DIR / "GAZEBO_BENCHMARK.md").write_text("\n".join(md) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description="Timed live Gazebo benchmark across all 3 scenarios.")
    ap.add_argument("--modes", nargs="+", choices=("single", "multi"), default=["single", "multi"])
    ap.add_argument("--scenarios", nargs="+", choices=("static", "dynamic", "emergency"), default=["static", "dynamic", "emergency"])
    ap.add_argument("--algorithms", nargs="+", choices=("astar", "dijkstra"), default=["astar"])
    ap.add_argument("--controllers", nargs="+", choices=("pursuit", "pid", "ddqn", "ppo"), default=["pursuit", "pid", "ddqn", "ppo"])
    ap.add_argument("--allocators", nargs="+", choices=("pso", "priority_distance"), default=["pso"])
    ap.add_argument("--speed", type=float, default=0.35)
    ap.add_argument("--timeout", type=float, default=420.0, help="Per-run wall timeout in seconds")
    ap.add_argument("--gui", action="store_true", help="Launch Gazebo GUI instead of headless")
    ap.add_argument("--dry-run", action="store_true", help="Print test matrix without launching Gazebo")
    args = ap.parse_args()

    plan: list[tuple] = []
    if "single" in args.modes:
        for sc in args.scenarios:
            for alg in args.algorithms:
                for ctl in args.controllers:
                    plan.append(("single", sc, alg, ctl, "n/a"))
    if "multi" in args.modes:
        for sc in args.scenarios:
            for alg in args.algorithms:
                for ctl in args.controllers:
                    for alloc in args.allocators:
                        plan.append(("multi", sc, alg, ctl, alloc))

    print(f"Gazebo benchmark matrix: {len(plan)} run(s) (headless={not args.gui}, timeout={args.timeout:.0f}s)")
    for i, item in enumerate(plan, 1):
        print(f"  [{i:2d}/{len(plan)}] mode={item[0]:6s} scenario={item[1]:9s} alg={item[2]:8s} ctl={item[3]:7s} alloc={item[4]}")
    if args.dry_run:
        return

    rows: list[dict] = []
    for i, (mode, sc, alg, ctl, alloc) in enumerate(plan, 1):
        print(f"\n>>> Running [{i}/{len(plan)}] {mode} | {sc} | {alg} | {ctl} | {alloc} ...", flush=True)
        if mode == "single":
            row = _run_single(sc, alg, ctl, args.speed, args.timeout, headless=not args.gui)
        else:
            row = _run_multi(sc, alg, ctl, alloc, args.speed, args.timeout, headless=not args.gui)
        rows.append(row)
        _save_results(rows)
        print(f"<<< {row['status']} | completed={row['completed']} | wall={row['wall_s']}s | sim={row['sim_s']}s", flush=True)

    print(f"\nFinished {len(rows)} Gazebo runs -> results/GAZEBO_BENCHMARK.md")


if __name__ == "__main__":
    main()
