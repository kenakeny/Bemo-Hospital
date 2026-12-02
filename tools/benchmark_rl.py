#!/usr/bin/env python3
"""4-way controller comparison: Pure Pursuit vs. PID vs. Double DQN vs. PPO.

Runs all 4 controllers through the exact same MissionController & hospital scenarios
(static, dynamic, high_traffic) using 8-connected A* (astar8) global planning and writes results/RL_COMPARISON.md.
"""

from __future__ import annotations

import os
import sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for p in (str(ROOT / "src" / "robot_workshop"), str(ROOT / "src" / "hospital_obstacles"), str(HERE)):
    if p not in sys.path:
        sys.path.insert(0, p)

import run_scenarios as rs  # noqa: E402

SCENARIOS = ("static", "dynamic", "emergency")
CONTROLLERS = ("pursuit", "pid", "ddqn", "ppo")
RESULTS_MD = ROOT / "results" / "RL_COMPARISON.md"


def main() -> None:
    rows = []
    for sc in SCENARIOS:
        for ctl in CONTROLLERS:
            summary, _, _ = rs.run(sc, "astar8", speed=0.35, controller=ctl)
            col_s = round(
                summary.get("static_contact_s", 0.0)
                + summary.get("person_front_s", 0.0)
                + summary.get("person_rear_s", 0.0),
                2,
            )
            rows.append((sc, ctl, summary, col_s))
            print(
                f"[{sc:12s} | {ctl:7s}] completed {summary['completed']}/{summary['tasks']} | "
                f"sim {summary['sim_s']:5.1f}s | dist {summary['distance_m']:5.1f}m | "
                f"col {col_s:.2f}s | min_clear {summary.get('min_clearance_m', 0.0):.2f}m | "
                f"replans {summary.get('replans', 0)}",
                flush=True,
            )

    RESULTS_MD.parent.mkdir(parents=True, exist_ok=True)
    lines = [
        "# Phase 3 RL Controller Comparison (A* Global + Local Controllers)",
        "",
        "| Scenario | Controller | Completed | Sim Time (s) | Distance (m) | Collision (s) "
        "| Min Clearance (m) | Replans | Pursuit takeover (%) |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for sc, ctl, s, col_s in rows:
        lines.append(
            f"| `{sc}` | `{ctl}` | {s['completed']}/{s['tasks']} | {s['sim_s']:.1f} | "
            f"{s['distance_m']:.1f} | {col_s:.2f} | "
            f"{s.get('min_clearance_m', 0.0):.2f} | {s.get('replans', 0)} | "
            f"{s.get('takeover_pct', 0.0):.1f} |"
        )
    RESULTS_MD.write_text("\n".join(lines) + "\n", encoding="utf-8")
    print(f"Wrote {RESULTS_MD}")


if __name__ == "__main__":
    main()
