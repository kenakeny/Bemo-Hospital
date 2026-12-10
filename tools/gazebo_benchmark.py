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

# Avoid FastDDS /dev/shm port-lock failures in WSL across sequential Gazebo launches.
os.environ.setdefault("FASTDDS_BUILTIN_TRANSPORTS", "UDPv4")

ROOT = Path(__file__).resolve().parent.parent
RESULTS_DIR = ROOT / "results" / "gazebo"
RUN_LOGS_DIR = RESULTS_DIR / "runs"

SINGLE_EXPECTED_OUTCOMES: dict[str, dict[str, str]] = {
    "static": {"S1": "COMPLETED", "S2": "COMPLETED", "S3": "COMPLETED"},
    "dynamic": {"D1": "COMPLETED", "D2": "COMPLETED", "D3": "COMPLETED"},
    "emergency": {"R1": "COMPLETED", "R2": "COMPLETED", "R3": "COMPLETED", "U1": "COMPLETED"},
}
TERMINAL_STATUSES = {"COMPLETED", "FAILED", "ACCESS_DENIED", "REJECTED"}

MULTI_TASK_BATCHES = {
    "static": [
        {"id": "S1", "pickup": "Pharmacy", "destination": "Ward", "priority": 2, "authorization": 1},
        {"id": "S2", "pickup": "Laboratory", "destination": "Reception", "priority": 1, "authorization": 1},
        {"id": "S3", "pickup": "Pharmacy", "destination": "Emergency", "priority": 1, "authorization": 1},
    ],
    "dynamic": [
        {"id": "D1", "pickup": "Pharmacy", "destination": "Ward", "priority": 2, "authorization": 1},
        {"id": "D2", "pickup": "Laboratory", "destination": "Reception", "priority": 1, "authorization": 1},
        {"id": "D3", "pickup": "Pharmacy", "destination": "Emergency", "priority": 1, "authorization": 1},
    ],
    # same as the single-robot emergency: 3 routine tasks + an urgent ICU order (level 2) 20 s in
    "emergency": [
        {"id": "R1", "pickup": "Pharmacy", "destination": "Laboratory", "priority": 1, "authorization": 1},
        {"id": "R2", "pickup": "Reception", "destination": "Ward", "priority": 1, "authorization": 1},
        {"id": "R3", "pickup": "Laboratory", "destination": "Reception", "priority": 1, "authorization": 1},
    ],
}
MULTI_MIDRUN_EMERGENCY = {"id": "U1", "pickup": "Emergency", "destination": "ICU", "priority": 5, "authorization": 2}
MULTI_EXPECTED_DONE = {"static": 3, "dynamic": 3, "emergency": 4}


def _kill_proc_group(proc: subprocess.Popen | None) -> None:
    if proc is not None:
        try:
            os.killpg(os.getpgid(proc.pid), signal.SIGINT)
            proc.wait(timeout=8)
        except Exception:
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
                proc.wait(timeout=3)
            except Exception:
                pass
    for pat in (
        "ros2 launch",
        "gz sim",
        "parameter_bridge",
        "fleet_node",
        "delivery_manager",
        "scenario_runner",
        "obstacle_mover",
        "nav2_amcl",
        "nav2_map_server",
        "lifecycle_manager",
        "robot_state_publisher",
        "cmd_vel_relay",
    ):
        subprocess.run(["pkill", "-9", "-f", pat], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    subprocess.run(["bash", "-c", "rm -f /dev/shm/fastrtps_* 2>/dev/null || true"], stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
    time.sleep(3.0)


def _read_single_metrics(csv_path: Path, scenario: str | None = None) -> dict:
    """Parse delivery_manager CSV and evaluate terminal completion, timing, and distance.

    delivery_manager writes scenario_core.MissionController metrics with columns
    ``task, status, t_submit, t_start, t_end, distance_m, ...`` (including QUEUED/ACTIVE rows).
    A single-robot run is finished only when every expected task ID has reached a terminal
    status, and passes only when every expected task matches its required outcome
    (every delivery, including the urgent U1 of emergency, must end COMPLETED).
    """
    expected = SINGLE_EXPECTED_OUTCOMES.get(scenario, {}) if scenario else {}
    expected_deliveries = sum(1 for st in expected.values() if st == "COMPLETED")
    if not csv_path.is_file():
        return {
            "total_rows": 0,
            "completed": 0,
            "expected_deliveries": expected_deliveries,
            "all_terminal": False,
            "passed": False,
            "sim_s": None,
            "distance_m": 0.0,
            "statuses": {},
        }
    with open(csv_path, newline="", encoding="utf-8") as f:
        rows = list(csv.DictReader(f))

    statuses: dict[str, str] = {}
    t_submits: list[float] = []
    t_ends: list[float] = []
    fallback_sim_s: list[float] = []
    dist_m = 0.0
    for r in rows:
        tid = str(r.get("task", "")).strip()
        st = str(r.get("status", "")).strip().upper()
        if tid:
            statuses[tid] = st
        for k in ("t_submit",):
            if r.get(k) not in (None, "", "None"):
                try:
                    t_submits.append(float(r[k]))
                except ValueError:
                    pass
        if r.get("t_end") not in (None, "", "None"):
            try:
                t_ends.append(float(r["t_end"]))
            except ValueError:
                pass
        for k in ("finish_s", "sim_s", "duration_s", "elapsed_s"):
            if r.get(k) not in (None, "", "None"):
                try:
                    fallback_sim_s.append(float(r[k]))
                except ValueError:
                    pass
        if r.get("distance_m") not in (None, "", "None"):
            try:
                dist_m += float(r["distance_m"])
            except ValueError:
                pass

    if t_ends:
        t_start_ref = min(t_submits) if t_submits else 0.0
        sim_s: float | None = round(max(0.0, max(t_ends) - t_start_ref), 1)
    elif fallback_sim_s:
        sim_s = round(max(fallback_sim_s), 1)
    else:
        sim_s = None

    completed = sum(1 for st in statuses.values() if st == "COMPLETED")
    if expected:
        all_terminal = all(statuses.get(tid) in TERMINAL_STATUSES for tid in expected)
        passed = all(statuses.get(tid) == exp_st for tid, exp_st in expected.items())
    else:
        all_terminal = bool(statuses) and all(st in TERMINAL_STATUSES for st in statuses.values())
        passed = all_terminal and all(st == "COMPLETED" for st in statuses.values())

    return {
        "total_rows": len(rows),
        "completed": completed,
        "expected_deliveries": expected_deliveries or len(rows),
        "all_terminal": all_terminal,
        "passed": passed,
        "sim_s": sim_s,
        "distance_m": round(dist_m, 1),
        "statuses": statuses,
    }


def _history_started(history_md: Path) -> bool:
    if not history_md.is_file():
        return False
    try:
        return "| STARTED |" in history_md.read_text(encoding="utf-8", errors="ignore")
    except Exception:
        return False


def _run_single(
    scenario: str,
    algorithm: str,
    controller: str,
    speed: float,
    timeout_s: float,
    headless: bool,
    startup_grace_s: float = 90.0,
    max_attempts: int = 2,
) -> dict:
    RUN_LOGS_DIR.mkdir(parents=True, exist_ok=True)
    tag = f"single_{scenario}_{algorithm}_{controller}"
    metrics_csv = RUN_LOGS_DIR / f"{tag}_metrics.csv"
    history_md = RUN_LOGS_DIR / f"{tag}_history.md"
    log_path = RUN_LOGS_DIR / f"{tag}.log"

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

    status = "TIMEOUT"
    wall_s = 0.0
    for attempt in range(1, max_attempts + 1):
        for p in (metrics_csv, history_md):
            if p.is_file():
                p.unlink()
        t_boot = time.time()
        t_active: float | None = None
        status = "TIMEOUT"
        proc = None
        with open(log_path, "w", encoding="utf-8") as lf:
            proc = subprocess.Popen(cmd, stdout=lf, stderr=subprocess.STDOUT, preexec_fn=os.setsid)
            try:
                while True:
                    if proc.poll() is not None:
                        status = "CRASHED"
                        break
                    now = time.time()
                    if t_active is None:
                        if _history_started(history_md):
                            t_active = now
                        elif now - t_boot >= startup_grace_s:
                            status = "BOOT_STALL"
                            break
                    else:
                        if now - t_active >= timeout_s:
                            status = "TIMEOUT"
                            break
                    m = _read_single_metrics(metrics_csv, scenario=scenario)
                    if m["all_terminal"]:
                        status = "PASS" if m["passed"] else "FAIL"
                        break
                    time.sleep(2.0)
            finally:
                wall_s = round(time.time() - (t_active if t_active is not None else t_boot), 1)
                _kill_proc_group(proc)
        if status != "BOOT_STALL" or attempt == max_attempts:
            break
        print(f"    [retry {attempt}/{max_attempts - 1}] AMCL/TF did not start within {startup_grace_s:.0f}s; retrying...", flush=True)

    m = _read_single_metrics(metrics_csv, scenario=scenario)
    if status == "TIMEOUT" and m["all_terminal"]:
        status = "PASS" if m["passed"] else "FAIL"
    comp_str = f"{m['completed']}/{m['expected_deliveries']}"
    return dict(
        mode="single",
        scenario=scenario,
        algorithm=algorithm,
        controller=controller,
        allocator="n/a",
        status=status,
        completed=comp_str,
        wall_s=wall_s,
        sim_s=m["sim_s"],
        distance_m=m["distance_m"],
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


def _run_multi(
    scenario: str,
    algorithm: str,
    controller: str,
    allocator: str,
    speed: float,
    timeout_s: float,
    headless: bool,
    startup_grace_s: float = 90.0,
    max_attempts: int = 2,
) -> dict:
    RUN_LOGS_DIR.mkdir(parents=True, exist_ok=True)
    tag = f"multi_{scenario}_{algorithm}_{controller}_{allocator}"
    log_path = RUN_LOGS_DIR / f"{tag}.log"
    launch_scenario = "dynamic" if scenario == "emergency" else scenario
    cmd = [
        "ros2", "launch", "robot_workshop", "multi_delivery.launch.py",
        f"scenario:={launch_scenario}",
        f"algorithm:={algorithm}",
        f"controller:={controller}",
        f"allocator:={allocator}",
        f"speed:={speed}",
        f"headless:={'true' if headless else 'false'}",
        "rviz:=false",
    ]
    expected_done = MULTI_EXPECTED_DONE[scenario]
    expected_rejected = 0
    status = "TIMEOUT"
    completed = 0
    wall_s = 0.0
    sim_s: float | None = None
    distance_m: float | None = None

    for attempt in range(1, max_attempts + 1):
        t_boot = time.time()
        t_submit: float | None = None
        status = "TIMEOUT"
        completed = 0
        sim_s = None
        distance_m = None
        proc = None
        client = _FleetClient()
        with open(log_path, "w", encoding="utf-8") as lf:
            proc = subprocess.Popen(cmd, stdout=lf, stderr=subprocess.STDOUT, preexec_fn=os.setsid)
            try:
                # Wait for fleet_node to receive /map AND initialize SwarmFleet
                ready = False
                while time.time() - t_boot < startup_grace_s:
                    if proc.poll() is not None:
                        status = "CRASHED"
                        break
                    st = client.latest
                    if st is not None and isinstance(st.get("summary"), dict) and "per_robot" in st["summary"]:
                        ready = True
                        break
                    time.sleep(0.5)
                if not ready:
                    if status != "CRASHED":
                        status = "BOOT_STALL"
                else:
                    # Allow 15s for Gazebo diff_drive_controllers & AMCL TFs to settle before sending tasks
                    time.sleep(15.0)
                    t_submit = time.time()
                    client.publish_tasks(MULTI_TASK_BATCHES[scenario])
                    emerg_sent = scenario != "emergency"
                    while time.time() - t_submit < timeout_s:
                        if proc.poll() is not None:
                            status = "CRASHED"
                            break
                        if not emerg_sent and time.time() - t_submit >= 20.0:
                            client.publish_tasks([MULTI_MIDRUN_EMERGENCY])
                            emerg_sent = True
                        st = client.latest
                        if st is not None and isinstance(st.get("summary"), dict):
                            summary = st["summary"]
                            completed = int(summary.get("completed_count", 0))
                            failed = int(summary.get("failed_count", 0))
                            rejected = int(summary.get("rejected_count", 0))
                            if "t" in st and st["t"] is not None:
                                sim_s = round(float(st["t"]), 1)
                            if "distance_m" in summary and summary["distance_m"] is not None:
                                distance_m = round(float(summary["distance_m"]), 1)
                            if failed > 0 and (completed + failed) >= expected_done:
                                status = "FAIL"
                                break
                            if completed >= expected_done and rejected >= expected_rejected and failed == 0:
                                status = "PASS"
                                break
                        # Early clock-stall detection: if /clock hasn't moved past 0.5s after 60s, abort & retry
                        if time.time() - t_submit > 60.0 and (sim_s is None or sim_s < 0.5):
                            status = "CLOCK_STALL"
                            break
                        time.sleep(1.0)
            finally:
                wall_s = round(time.time() - (t_submit if t_submit is not None else t_boot), 1)
                client.close()
                _kill_proc_group(proc)
        if status not in ("BOOT_STALL", "CLOCK_STALL") or attempt == max_attempts:
            break
        print(f"    [retry {attempt}/{max_attempts - 1}] {status}; cleaning up and retrying...", flush=True)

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
        distance_m=distance_m,
    )


def _fmt_num(val: float | None) -> str:
    return f"{val:.1f}" if isinstance(val, (int, float)) else "—"


def _save_results(rows: list[dict]) -> None:
    if not rows:
        return
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(RESULTS_DIR / "gazebo_benchmark.csv", "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    scenarios_run = ", ".join(dict.fromkeys(r["scenario"] for r in rows))
    modes_run = ", ".join(dict.fromkeys(r["mode"] for r in rows))
    md = [
        f"# Live Gazebo Harmonic Timed Benchmark ({modes_run}: {scenarios_run})",
        "",
        "| Mode | Scenario | Planner | Controller | Allocator | Status | Completed | Wall Time (s) | Sim Time (s) | Distance (m) |",
        "|---|---|---|---|---|---|---:|---:|---:|---:|",
    ]
    for r in rows:
        md.append(
            f"| `{r['mode']}` | `{r['scenario']}` | `{r['algorithm']}` | `{r['controller']}` | `{r['allocator']}` | "
            f"**{r['status']}** | {r['completed']} | {_fmt_num(r['wall_s'])} | {_fmt_num(r['sim_s'])} | {_fmt_num(r['distance_m'])} |"
        )
    (RESULTS_DIR / "GAZEBO_BENCHMARK.md").write_text("\n".join(md) + "\n", encoding="utf-8")


def main() -> None:
    ap = argparse.ArgumentParser(description="Timed live Gazebo benchmark across all 3 scenarios.")
    ap.add_argument("--modes", nargs="+", choices=("single", "multi"), default=["single", "multi"])
    ap.add_argument("--scenarios", nargs="+", choices=("static", "dynamic", "emergency"), default=["static", "dynamic", "emergency"])
    ap.add_argument("--algorithms", nargs="+", choices=("astar", "dijkstra", "astar8"), default=["astar8"])
    ap.add_argument("--controllers", nargs="+", choices=("pursuit", "pid", "ddqn", "ppo", "hybrid_ddqn", "hybrid_ppo"), default=["pursuit", "pid", "ddqn", "ppo"])
    ap.add_argument("--allocators", nargs="+", choices=("pso", "priority_distance"), default=["pso"])
    ap.add_argument("--speed", type=float, default=0.35)
    ap.add_argument("--timeout", type=float, default=420.0, help="Per-run wall timeout in seconds")
    ap.add_argument("--gui", action="store_true", help="Launch Gazebo GUI instead of headless")
    ap.add_argument("--merge", action="store_true", help="Merge new runs into existing results/gazebo_benchmark.csv")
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
    csv_existing = RESULTS_DIR / "gazebo_benchmark.csv"
    if args.merge and csv_existing.is_file():
        with open(csv_existing, newline="", encoding="utf-8") as f:
            for r in csv.DictReader(f):
                for num_k in ("wall_s", "sim_s", "distance_m"):
                    v = r.get(num_k, "")
                    r[num_k] = float(v) if v not in ("", "None", None) else None
                rows.append(r)

    def _row_key(r: dict) -> tuple:
        return (r["mode"], r["scenario"], r["algorithm"], r["controller"], r["allocator"])

    for i, (mode, sc, alg, ctl, alloc) in enumerate(plan, 1):
        print(f"\n>>> Running [{i}/{len(plan)}] {mode} | {sc} | {alg} | {ctl} | {alloc} ...", flush=True)
        if mode == "single":
            row = _run_single(sc, alg, ctl, args.speed, args.timeout, headless=not args.gui)
        else:
            row = _run_multi(sc, alg, ctl, alloc, args.speed, args.timeout, headless=not args.gui)
        key = _row_key(row)
        replaced = False
        for idx, prev in enumerate(rows):
            if _row_key(prev) == key:
                rows[idx] = row
                replaced = True
                break
        if not replaced:
            rows.append(row)
        _save_results(rows)
        print(f"<<< {row['status']} | completed={row['completed']} | wall={_fmt_num(row['wall_s'])}s | sim={_fmt_num(row['sim_s'])}s", flush=True)

    print(f"\nFinished {len(rows)} Gazebo runs -> results/GAZEBO_BENCHMARK.md")


if __name__ == "__main__":
    main()
