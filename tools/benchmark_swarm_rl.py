#!/usr/bin/env python3
"""3-Robot Swarm RL Benchmark: 3x BEMO running Pursuit vs PID vs DDQN vs PPO.

Evaluates all 4 controllers inside SwarmFleet (PSO allocation + doorway reservations +
PeerSafetyGuard) across the 3 real concurrent hospital scenarios:
  1. concurrent_static
  2. concurrent_dynamic
  3. concurrent_emergency

Writes results/SWARM_RL_COMPARISON.md and results/swarm_rl_comparison.csv.
"""

from __future__ import annotations

import csv
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for p in (str(ROOT / "src" / "robot_workshop"), str(ROOT / "src" / "hospital_obstacles"), str(HERE)):
    if p not in sys.path:
        sys.path.insert(0, p)

import run_multi_scenarios as rms  # noqa: E402

SCENARIOS = ("concurrent_static", "concurrent_dynamic", "concurrent_emergency")
CONTROLLERS = ("pursuit", "pid", "ddqn", "ppo")
RESULTS_DIR = ROOT / "results"


def _run_one(job: tuple[str, str]) -> dict:
    sc, ctl = job
    res = rms.run_fleet_scenario(sc, num_robots=3, algorithm="astar8", speed=0.35, t_max=1500.0, seed=42, controller=ctl)
    total_col = round(res["peer_contact_s"] + res["static_contact_s"] + res["person_contact_s"], 2)
    tput = round(60.0 * res["completed"] / max(res["makespan_s"], 1e-6), 2)
    row = dict(
        scenario=sc,
        controller=ctl,
        completed=res["completed"],
        failed=res["failed"],
        rejected=res["rejected"],
        makespan_s=res["makespan_s"],
        throughput_per_min=tput,
        min_peer_clearance_m=res["min_peer_clearance_m"],
        peer_contact_s=res["peer_contact_s"],
        static_contact_s=res["static_contact_s"],
        person_contact_s=res["person_contact_s"],
        total_col_s=total_col,
        zone_s=res["restricted_zone_s"],
        deadlocks=res["deadlock_breaks"],
        yields=res["yield_count"],
        wall_s=res["wall_s"],
    )
    print(
        f"  [{sc:20s} | 3x {ctl:7s}] done={row['completed']} fail={row['failed']} rej={row['rejected']} | "
        f"makespan={row['makespan_s']:5.1f}s | tput={tput:.2f}/min | "
        f"col={total_col:.2f}s (peer={row['peer_contact_s']:.2f}) | zone={row['zone_s']:.2f}s | wall={row['wall_s']:.1f}s",
        flush=True,
    )
    return row


def main() -> None:
    t0 = time.time()
    jobs = [(sc, ctl) for sc in SCENARIOS for ctl in CONTROLLERS]
    print(f"Running {len(jobs)} 3-robot swarm jobs across 4 parallel workers...", flush=True)
    with ProcessPoolExecutor(max_workers=4) as pool:
        rows = list(pool.map(_run_one, jobs))

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(RESULTS_DIR / "swarm_rl_comparison.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)

    md = [
        "# 3-Robot Swarm RL Benchmark (`3× BEMO` + PSO + Doorway Reservations)",
        "",
        "Evaluated across the 3 real concurrent hospital scenarios (`concurrent_static`, `concurrent_dynamic`, `concurrent_emergency`) using active promoted models (`bemo_ppo.npz` = Optuna 12-sector `2×64`, `bemo_ddqn.npz` = 24-sector 8-act `2×128`) at `0.35 m/s`.",
        "",
        "| Scenario | Controller (3× BEMO) | Completed / Failed / Rej | Makespan (s) | Throughput (/min) | Min Peer Clear (m) | Peer Col (s) | Wall/Person Col (s) | Zone Viol (s) | Yields |",
        "|---|---|---:|---:|---:|---:|---:|---:|---:|---:|",
    ]
    for r in rows:
        wp_col = round(r["static_contact_s"] + r["person_contact_s"], 2)
        md.append(
            f"| `{r['scenario']}` | `{r['controller']}` | {r['completed']} / {r['failed']} / {r['rejected']} | "
            f"**{r['makespan_s']:.1f}** | {r['throughput_per_min']:.2f} | {r['min_peer_clearance_m']} | "
            f"{r['peer_contact_s']:.2f} | {wp_col:.2f} | {r['zone_s']:.2f} | {r['yields']} |"
        )
    md.append("")
    md.append(f"Total wall-clock time: `{time.time() - t0:.1f}s`. Raw CSV: `results/swarm_rl_comparison.csv`.")
    (RESULTS_DIR / "SWARM_RL_COMPARISON.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Done in {time.time() - t0:.1f}s -> results/SWARM_RL_COMPARISON.md", flush=True)


if __name__ == "__main__":
    main()
