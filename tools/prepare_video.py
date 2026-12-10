#!/usr/bin/env python3
"""Prepare and run the 5-clip comparison video on the exact same 3 hospital tasks.

Compares:
  1. astar_pid        : 1 robot  | A* (astar8) + PID
  2. dijkstra_pursuit : 1 robot  | Dijkstra    + Pure Pursuit
  3. ppo              : 1 robot  | A* (astar8) + Best PPO (Optuna-tuned bemo_ppo.npz)
  4. ddqn             : 1 robot  | A* (astar8) + Best DDQN (24-sector bemo_ddqn.npz)
  5. multi            : 3 robots | A* (astar8) + Best PPO + Discrete PSO Swarm

All 5 runs execute the exact same 3 tasks:
  - Task 1 (p2): Pharmacy   -> Ward
  - Task 2 (p1): Laboratory -> Reception
  - Task 3 (p1): Pharmacy   -> Emergency

Usage:
  # 1. Fast offline run (generates table + CSV + comparison chart for video slides):
  python3 tools/prepare_video.py --offline

  # 2. Preview exact live Gazebo commands without launching:
  python3 tools/prepare_video.py --dry-run

  # 3. Record live Gazebo clips interactively in WSL (pauses before each clip for OBS):
  source /opt/ros/jazzy/setup.bash && source install/setup.bash
  python3 tools/prepare_video.py

  # 4. Re-record specific clip(s) only (merges into existing video_comparison.csv):
  python3 tools/prepare_video.py --only ppo,multi
"""

from __future__ import annotations

import argparse
import csv
import os
import sys
import time
from dataclasses import dataclass
from pathlib import Path
from typing import Any

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
OUT_DIR = ROOT / "results" / "gazebo" / "video_comparison"

sys.path.insert(0, str(ROOT / "src" / "robot_workshop"))
sys.path.insert(0, str(ROOT / "src" / "hospital_obstacles"))
sys.path.insert(0, str(HERE))

# Avoid FastDDS /dev/shm port-lock failures in WSL across sequential Gazebo launches.
os.environ.setdefault("FASTDDS_BUILTIN_TRANSPORTS", "UDPv4")


@dataclass(frozen=True)
class VideoClip:
    key: str
    label: str
    mode: str          # "single" or "multi_3x"
    num_robots: int
    algorithm: str
    controller: str
    allocator: str
    config_note: str


SAME_THREE_TASKS: list[dict[str, Any]] = [
    {"id": "V1", "pickup": "Pharmacy", "destination": "Ward", "priority": 2, "authorization": 1},
    {"id": "V2", "pickup": "Laboratory", "destination": "Reception", "priority": 1, "authorization": 1},
    {"id": "V3", "pickup": "Pharmacy", "destination": "Emergency", "priority": 1, "authorization": 1},
]


def build_clips(multi_controller: str = "ppo") -> list[VideoClip]:
    return [
        VideoClip(
            key="astar_pid",
            label="1x A* + PID",
            mode="single",
            num_robots=1,
            algorithm="astar8",
            controller="pid",
            allocator="n/a",
            config_note="8-connected A* + PID path tracker",
        ),
        VideoClip(
            key="dijkstra_pursuit",
            label="1x Dijkstra + Pure Pursuit",
            mode="single",
            num_robots=1,
            algorithm="dijkstra",
            controller="pursuit",
            allocator="n/a",
            config_note="Dijkstra planner + Pure Pursuit controller",
        ),
        VideoClip(
            key="ppo",
            label="1x Best PPO (Optuna)",
            mode="single",
            num_robots=1,
            algorithm="astar8",
            controller="ppo",
            allocator="n/a",
            config_note="Promoted Optuna-tuned PPO (width 64, bemo_ppo.npz)",
        ),
        VideoClip(
            key="ddqn",
            label="1x Best DDQN (24-sector)",
            mode="single",
            num_robots=1,
            algorithm="astar8",
            controller="ddqn",
            allocator="n/a",
            config_note="Promoted 24-sector DDQN (2x128, bemo_ddqn.npz)",
        ),
        VideoClip(
            key="multi",
            label=f"3x Fleet (PSO + {multi_controller.upper()})",
            mode="multi_3x",
            num_robots=3,
            algorithm="astar8",
            controller=multi_controller,
            allocator="pso",
            config_note=f"3 BEMOs + Discrete PSO allocator + {multi_controller.upper()}",
        ),
    ]


def _live_launch_cmd(clip: VideoClip, scenario: str, speed: float, headless: bool) -> list[str]:
    if clip.mode == "single":
        return [
            "ros2", "launch", "robot_workshop", "delivery_scenario.launch.py",
            f"scenario:={scenario}",
            f"algorithm:={clip.algorithm}",
            f"controller:={clip.controller}",
            f"speed:={speed}",
            f"headless:={'true' if headless else 'false'}",
            "auto_tasks:=true",
        ]
    return [
        "ros2", "launch", "robot_workshop", "multi_delivery.launch.py",
        f"scenario:={scenario}",
        f"algorithm:={clip.algorithm}",
        f"controller:={clip.controller}",
        f"allocator:={clip.allocator}",
        f"speed:={speed}",
        f"headless:={'true' if headless else 'false'}",
        "rviz:=false",
    ]


def _run_offline_clip(clip: VideoClip, scenario: str, speed: float) -> dict[str, Any]:
    import run_multi_scenarios as rms

    # Register an inline 3-task scenario matching scenarios.SCENARIO_TASKS[static|dynamic].
    agent_ids = [1, 2, 3] if scenario == "dynamic" else []
    spec_key = f"_video_{scenario}_3tasks"
    rms.MULTI_SCENARIOS[spec_key] = {
        "description": f"Video comparison ({scenario}): 3 shared delivery tasks",
        "agent_ids": agent_ids,
        "tasks": [(0.0, dict(t)) for t in SAME_THREE_TASKS],
    }

    res = rms.run_fleet_scenario(
        spec_key,
        num_robots=clip.num_robots,
        algorithm=clip.algorithm,
        speed=speed,
        t_max=300.0,
        seed=42,
        controller=clip.controller,
    )
    contacts_s = round(
        float(res["static_contact_s"]) + float(res["person_contact_s"]) + float(res["peer_contact_s"]),
        2,
    )
    passed = res["completed"] == len(SAME_THREE_TASKS) and res["failed"] == 0
    return {
        "clip": clip.key,
        "label": clip.label,
        "mode": clip.mode,
        "scenario": scenario,
        "planner": clip.algorithm,
        "controller": clip.controller,
        "allocator": clip.allocator,
        "status": "PASS" if passed else "FAIL",
        "completed": f"{res['completed']}/{len(SAME_THREE_TASKS)}",
        "sim_s": res["makespan_s"],
        "wall_s": res["wall_s"],
        "distance_m": "n/a",
        "contacts_s": contacts_s,
        "restricted_s": res["restricted_zone_s"],
        "config_note": clip.config_note,
    }


def _fullscreen_gazebo_bg(stop_event: Any) -> None:
    """Best-effort X11/WSLg fullscreen nudge once Gazebo's window appears."""
    import shutil
    import subprocess

    wmctrl = shutil.which("wmctrl")
    xdotool = shutil.which("xdotool")
    if not wmctrl and not xdotool:
        return
    deadline = time.time() + 45.0
    while not stop_event.is_set() and time.time() < deadline:
        if wmctrl:
            r = subprocess.run(
                [wmctrl, "-r", "Gazebo", "-b", "add,fullscreen"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            if r.returncode == 0:
                return
        elif xdotool:
            r = subprocess.run(
                [xdotool, "search", "--name", "Gazebo", "windowactivate", "--sync", "key", "F11"],
                stdout=subprocess.DEVNULL,
                stderr=subprocess.DEVNULL,
            )
            if r.returncode == 0:
                return
        stop_event.wait(1.5)


def _run_live_clip(
    clip: VideoClip,
    scenario: str,
    speed: float,
    timeout_s: float,
    headless: bool,
) -> dict[str, Any]:
    import threading
    import gazebo_benchmark as gb

    stop_fs = threading.Event()
    fs_thread = None
    if not headless:
        fs_thread = threading.Thread(target=_fullscreen_gazebo_bg, args=(stop_fs,), daemon=True)
        fs_thread.start()
    try:
        if clip.mode == "single":
            row = gb._run_single(
                scenario=scenario,
                algorithm=clip.algorithm,
                controller=clip.controller,
                speed=speed,
                timeout_s=timeout_s,
                headless=headless,
            )
        else:
            row = gb._run_multi(
                scenario=scenario,
                algorithm=clip.algorithm,
                controller=clip.controller,
                allocator=clip.allocator,
                speed=speed,
                timeout_s=timeout_s,
                headless=headless,
            )
    finally:
        stop_fs.set()
        if fs_thread is not None:
            fs_thread.join(timeout=1.0)

    return {
        "clip": clip.key,
        "label": clip.label,
        "mode": clip.mode,
        "scenario": scenario,
        "planner": clip.algorithm,
        "controller": clip.controller,
        "allocator": clip.allocator,
        "status": row["status"],
        "completed": row["completed"],
        "sim_s": row["sim_s"],
        "wall_s": row["wall_s"],
        "distance_m": row["distance_m"] if row["distance_m"] is not None else "n/a",
        "contacts_s": "n/a",
        "restricted_s": "n/a",
        "config_note": clip.config_note,
    }


def _write_outputs(rows: list[dict[str, Any]], scenario: str, is_offline: bool) -> tuple[Path, Path, Path | None]:
    OUT_DIR.mkdir(parents=True, exist_ok=True)
    csv_path = OUT_DIR / "video_comparison.csv"
    md_path = OUT_DIR / "VIDEO_COMPARISON.md"
    png_path = OUT_DIR / "video_comparison.png"

    fieldnames = [
        "clip", "label", "mode", "scenario", "planner", "controller",
        "allocator", "status", "completed", "sim_s", "wall_s",
        "distance_m", "contacts_s", "restricted_s", "config_note",
    ]
    with open(csv_path, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)

    mode_tag = "Offline Python Simulator" if is_offline else "Live Gazebo Harmonic"
    lines = [
        f"# Video Comparison Results ({mode_tag} — `{scenario}` scenario, 3 identical tasks)",
        "",
        "Shared 3 tasks across all 5 runs:",
        "1. **Task 1 (priority 2):** Pharmacy -> Ward",
        "2. **Task 2 (priority 1):** Laboratory -> Reception",
        "3. **Task 3 (priority 1):** Pharmacy -> Emergency",
        "",
        "| Scenario | Clip | Config | Planner | Controller | Allocator | Status | Completed | Sim Time (s) | Wall Time (s) | Distance (m) | Contacts (s) |",
        "|---|---|---|---|---|---|---|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        lines.append(
            f"| `{r['scenario']}` | `{r['clip']}` | {r['label']} | `{r['planner']}` | `{r['controller']}` | "
            f"`{r['allocator']}` | **{r['status']}** | {r['completed']} | {r['sim_s']} | "
            f"{r['wall_s']} | {r['distance_m']} | {r['contacts_s']} |"
        )

    # Compute headline speedups for video narration using PASS runs only.
    by_key = {r["clip"]: r for r in rows}
    multi_row = by_key.get("multi", {})
    multi_sim = _to_float(multi_row.get("sim_s")) if multi_row.get("status") == "PASS" else None
    single_sims = [
        (r["label"], _to_float(r["sim_s"]))
        for r in rows
        if r["mode"] == "single" and r.get("status") == "PASS" and _to_float(r["sim_s"]) is not None
    ]
    if single_sims:
        fastest_single = min(single_sims, key=lambda x: x[1])
        slowest_single = max(single_sims, key=lambda x: x[1])
        lines += [
            "",
            "## Video Talking Points",
            f"- **Fastest single robot:** {fastest_single[0]} at **{fastest_single[1]:.1f} s** sim time (vs {slowest_single[0]} at **{slowest_single[1]:.1f} s**).",
        ]
        if multi_sim is not None and multi_sim > 0:
            lines.append(
                f"- **3-robot swarm speedup:** {multi_row['label']} finished in **{multi_sim:.1f} s** — "
                f"**{fastest_single[1] / multi_sim:.2f}x** faster than the fastest single robot and "
                f"**{slowest_single[1] / multi_sim:.2f}x** faster than {slowest_single[0]}."
            )
        elif multi_row:
            lines.append(
                f"- **3-robot swarm note:** {multi_row['label']} did not pass in this run ({multi_row.get('status')}, {multi_row.get('completed')}); run live Gazebo mode for the verified 3-robot recording."
            )

    md_path.write_text("\n".join(lines) + "\n", encoding="utf-8")

    saved_png = _save_chart(rows, png_path, scenario, mode_tag)
    return csv_path, md_path, saved_png


def _to_float(val: Any) -> float | None:
    try:
        return float(val)
    except (TypeError, ValueError):
        return None


def _save_chart(rows: list[dict[str, Any]], png_path: Path, scenario: str, mode_tag: str) -> Path | None:
    try:
        import matplotlib
        matplotlib.use("Agg")
        import matplotlib.pyplot as plt
    except Exception:
        return None

    multi_sc = len({r["scenario"] for r in rows}) > 1
    labels = [f"[{r['scenario']}] {r['label']}" if multi_sc else r["label"] for r in rows]
    sim_vals = [_to_float(r["sim_s"]) or 0.0 for r in rows]
    palette = ["#4C78A8", "#72B7B2", "#54A24B", "#F58518", "#E45756"]
    colors = [palette[i % len(palette)] for i in range(len(rows))]

    fig, ax = plt.subplots(figsize=(10.0, max(4.8, 0.45 * len(rows) + 1.8)), dpi=160)
    bars = ax.barh(labels[::-1], sim_vals[::-1], color=colors[::-1], edgecolor="#222222", linewidth=0.6)
    ax.set_xlabel("Completion Time (Sim Seconds — Lower is Better)")
    ax.set_title(f"BEMO Hospital Delivery Comparison ({scenario}, 3 Identical Tasks — {mode_tag})")
    ax.grid(axis="x", linestyle="--", alpha=0.4)
    ax.set_axisbelow(True)
    max_v = max(sim_vals) if sim_vals else 1.0
    ax.set_xlim(0, max_v * 1.18)
    for bar, val in zip(bars, sim_vals[::-1]):
        ax.text(val + max_v * 0.015, bar.get_y() + bar.get_height() / 2, f"{val:.1f} s", va="center", fontsize=9, fontweight="bold")

    fig.tight_layout()
    fig.savefig(png_path)
    plt.close(fig)
    return png_path


def _print_banner(idx: int, total: int, clip: VideoClip, scenario: str, cmd: list[str]) -> None:
    task_desc = (
        "4 tasks: 3 routine (Pharmacy->Lab, Reception->Ward, Lab->Reception) + urgent ICU U1 at 20 s"
        if scenario == "emergency"
        else "3 identical tasks: Pharmacy->Ward, Lab->Reception, Pharmacy->Emergency"
    )
    print("\n" + "=" * 78)
    print(f"  CLIP {idx}/{total}: {clip.label}  [{clip.key}]")
    print(f"  Config  : {clip.config_note}")
    print(f"  Scenario: {scenario}  ({task_desc})")
    print(f"  Command : {' '.join(cmd)}")
    print("=" * 78, flush=True)


def main() -> int:
    ap = argparse.ArgumentParser(description="Prepare and run the 5-clip BEMO comparison video on the same 3 tasks.")
    ap.add_argument("--scenario", choices=["static", "dynamic", "emergency", "all"], default="dynamic",
                    help="Scenario to run across all 5 configs, or 'all' for static + dynamic + emergency (default: dynamic)")
    ap.add_argument("--multi-controller", choices=["ppo", "pid", "pursuit", "ddqn"], default="ppo",
                    help="Controller for the 3-robot swarm clip (default: ppo)")
    ap.add_argument("--only", default="",
                    help="Comma-separated subset of clips to run: astar_pid,dijkstra_pursuit,ppo,ddqn,multi")
    ap.add_argument("--speed", type=float, default=0.35, help="Nominal robot speed in m/s (default: 0.35)")
    ap.add_argument("--timeout", type=float, default=420.0, help="Per-clip live Gazebo timeout in seconds (default: 420)")
    ap.add_argument("--offline", action="store_true",
                    help="Run all 5 clips in the fast offline Python simulator and generate table + chart")
    ap.add_argument("--headless", action="store_true", help="Run live Gazebo without GUI (for fast timed numbers)")
    ap.add_argument("--no-pause", action="store_true", help="Do not wait for Enter between live Gazebo clips")
    ap.add_argument("--dry-run", action="store_true", help="Print the 5 clip commands and exit without running")
    args = ap.parse_args()

    all_clips = build_clips(multi_controller=args.multi_controller)
    clips = list(all_clips)
    if args.only.strip():
        wanted = {k.strip() for k in args.only.split(",") if k.strip()}
        valid = {c.key for c in all_clips}
        unknown = wanted - valid
        if unknown:
            ap.error(f"Unknown clip key(s): {sorted(unknown)}. Valid: {sorted(valid)}")
        clips = [c for c in all_clips if c.key in wanted]

    scenarios = ["static", "dynamic", "emergency"] if args.scenario == "all" else [args.scenario]

    if args.dry_run:
        print(f"Video Prep Dry Run — scenarios={scenarios}, speed={args.speed} m/s, {len(clips) * len(scenarios)} clip(s)")
        for sc in scenarios:
            for i, c in enumerate(clips, 1):
                cmd = _live_launch_cmd(c, sc, args.speed, args.headless)
                _print_banner(i, len(clips), c, sc, cmd)
        return 0

    all_rows: list[dict[str, Any]] = []
    for sc in scenarios:
        rows: list[dict[str, Any]] = []
        for i, clip in enumerate(clips, 1):
            cmd = _live_launch_cmd(clip, sc, args.speed, args.headless)
            _print_banner(i, len(clips), clip, sc, cmd)

            if not args.offline and not args.no_pause and sys.stdin.isatty():
                input("  >>> Start your screen recorder if ready, then press Enter to launch this clip... ")

            if args.offline:
                row = _run_offline_clip(clip, sc, args.speed)
            else:
                row = _run_live_clip(clip, sc, args.speed, args.timeout, args.headless)
            rows.append(row)
            print(
                f"  [RESULT] [{sc}] {row['label']}: {row['status']} | {row['completed']} | "
                f"sim={row['sim_s']}s | wall={row['wall_s']}s",
                flush=True,
            )

        # Preserve previously recorded clips when re-running a subset via --only.
        existing_csv = OUT_DIR / "video_comparison.csv"
        if args.only.strip() and existing_csv.is_file() and len(scenarios) == 1:
            with open(existing_csv, newline="", encoding="utf-8") as f:
                prev = {r["clip"]: r for r in csv.DictReader(f) if r.get("scenario") == sc}
            for r in rows:
                prev[r["clip"]] = r
            order = [c.key for c in all_clips]
            rows = [prev[k] for k in order if k in prev]
        all_rows.extend(rows)

    label_sc = "all (static, dynamic, emergency)" if len(scenarios) > 1 else scenarios[0]
    csv_path, md_path, png_path = _write_outputs(all_rows, label_sc, is_offline=args.offline)
    print("\n" + md_path.read_text(encoding="utf-8"))
    print(f"Saved CSV  : {csv_path}")
    print(f"Saved MD   : {md_path}")
    if png_path is not None:
        print(f"Saved Chart: {png_path}")
    return 0


if __name__ == "__main__":
    raise SystemExit(main())
