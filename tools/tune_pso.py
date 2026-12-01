#!/usr/bin/env python3
"""Sensitivity & hyperparameter tuning for BEMO's Discrete PSO allocator and fitness weights.

Separates:
  1. Fitness policy weights (w_total, w_emerg) — sensitivity analysis on makespan,
     total busy time, emergency finish time, and assignment stability.
  2. PSO algorithm hyperparameters (swarm_size, max_iter, w_max/w_min, c1/c2) —
     optimality vs. compute latency (ms) under fixed default weights (0.15, 2.5).

Writes results/pso_tuning.csv and results/PSO_TUNING.md.
"""

from __future__ import annotations

import csv
import sys
import time
from pathlib import Path

import numpy as np

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
sys.path.insert(0, str(ROOT / "src" / "robot_workshop"))

from robot_workshop.motion import Pose  # noqa: E402
from robot_workshop.swarm_core import (  # noqa: E402
    DEFAULT_DOCK_POSES,
    DEFAULT_ROBOT_IDS,
    DiscretePSOScheduler,
    _extract_robot_init,
    _greedy_priority_distance,
    decode_assignment,
    encode_assignment,
    estimate_task_duration,
)
from robot_workshop.task_queue import DeliveryTask  # noqa: E402

RESULTS_DIR = ROOT / "results"


def _eval_with_weights(indices, tasks, robot_ids, robot_init, w_total, w_emerg,
                       speed=0.35, dwell_p=2.0, dwell_d=1.0):
    buckets = [[] for _ in range(len(robot_ids))]
    for t_idx, r_idx in enumerate(indices):
        buckets[r_idx].append((t_idx, tasks[t_idx]))
    c_robots = [0.0] * len(robot_ids)
    urgent_sum = 0.0
    for r_idx, assigned in enumerate(buckets):
        assigned.sort(key=lambda pair: (-pair[1].priority, pair[0]))
        pos, clk = robot_init[r_idx]
        for _, task in assigned:
            dur, pos = estimate_task_duration(pos, task, speed, dwell_p, dwell_d)
            clk += dur
            if task.priority >= 5:
                urgent_sum += clk
        c_robots[r_idx] = clk
    makespan = max(c_robots) if c_robots else 0.0
    total_busy = sum(c_robots)
    fit = makespan + w_total * total_busy + w_emerg * urgent_sum
    return float(fit), float(makespan), float(total_busy), float(urgent_sum)


def _run_pso_custom(tasks, robot_states, w_total=0.15, w_emerg=2.5,
                    swarm_size=24, max_iter=35, w_max=0.9, w_min=0.4,
                    c1=1.5, c2=1.5, seed=42):
    robot_ids = sorted(robot_states.keys())
    init = _extract_robot_init(robot_ids, robot_states)
    n_tasks, n_robots = len(tasks), len(robot_ids)
    rng = np.random.default_rng(seed)

    t0 = time.perf_counter()
    pos = rng.uniform(0.0, 1.0, size=(swarm_size, n_tasks))
    pos[0] = encode_assignment(_greedy_priority_distance(tasks, robot_ids, init, 0.35, 2.0, 1.0), n_robots)
    vel = rng.uniform(-0.35, 0.35, size=(swarm_size, n_tasks))
    p_best = pos.copy()
    p_best_fit = np.full(swarm_size, float("inf"))
    g_best = pos[0].copy()
    g_best_idx = [0] * n_tasks
    g_best_fit, g_best_mk, g_best_tot, g_best_urg = float("inf"), 0.0, 0.0, 0.0

    for it in range(max_iter):
        for i in range(swarm_size):
            idx_vec = decode_assignment(pos[i], n_robots)
            fit, mk, tot, urg = _eval_with_weights(idx_vec, tasks, robot_ids, init, w_total, w_emerg)
            if fit < p_best_fit[i]:
                p_best_fit[i] = fit
                p_best[i] = pos[i].copy()
            if fit < g_best_fit:
                g_best_fit, g_best_mk, g_best_tot, g_best_urg = fit, mk, tot, urg
                g_best = pos[i].copy()
                g_best_idx = list(idx_vec)
        w = w_max - (w_max - w_min) * (it / max(1, max_iter - 1))
        r1 = rng.uniform(0.0, 1.0, size=pos.shape)
        r2 = rng.uniform(0.0, 1.0, size=pos.shape)
        vel = np.clip(w * vel + c1 * r1 * (p_best - pos) + c2 * r2 * (g_best - pos), -0.35, 0.35)
        pos = np.clip(pos + vel, 0.0, 1.0 - 1e-6)
    elapsed_ms = (time.perf_counter() - t0) * 1000.0
    return g_best_idx, g_best_fit, g_best_mk, g_best_tot, g_best_urg, elapsed_ms


def build_benchmarks():
    dock_states = {rid: {"pose": DEFAULT_DOCK_POSES[rid], "remaining_s": 0.0} for rid in DEFAULT_ROBOT_IDS}
    busy_states = {
        "bemo_1": {"pose": Pose(16.0, 0.0, 0.0), "remaining_s": 12.0},   # near ICU/Emergency
        "bemo_2": {"pose": Pose(2.0, 2.8, 0.0), "remaining_s": 35.0},    # busy in Ward
        "bemo_3": {"pose": Pose(6.0, -2.5, 0.0), "remaining_s": 0.0},    # idle near Pharmacy/Lab
    }
    routine6 = [
        DeliveryTask("T1", "Ward", pickup="Pharmacy", priority=1, authorization=1),
        DeliveryTask("T2", "Reception", pickup="Laboratory", priority=1, authorization=1),
        DeliveryTask("T3", "Pharmacy", pickup="Emergency", priority=2, authorization=1),
        DeliveryTask("T4", "Laboratory", pickup="Reception", priority=1, authorization=1),
        DeliveryTask("T5", "Emergency", pickup="Ward", priority=2, authorization=1),
        DeliveryTask("T6", "ICU", pickup="Pharmacy", priority=2, authorization=2),
    ]
    emerg_batch = routine6[:4] + [
        DeliveryTask("E1", "ICU", pickup="Emergency", priority=5, authorization=2),
        DeliveryTask("E2", "Ward", pickup="", priority=5, authorization=1),
    ]
    return [
        ("routine_6_dock", routine6, dock_states),
        ("emerg_6_dock", emerg_batch, dock_states),
        ("emerg_6_busy", emerg_batch, busy_states),
    ]


def main():
    benchmarks = build_benchmarks()
    weight_rows = []
    # Reference baseline assignment under (0.15, 2.5)
    ref_assign = {}
    for bname, tasks, states in benchmarks:
        idx, *_ = _run_pso_custom(tasks, states, w_total=0.15, w_emerg=2.5)
        ref_assign[bname] = tuple(idx)

    for w_total in (0.0, 0.05, 0.15, 0.30, 0.50):
        for w_emerg in (0.0, 1.0, 2.5, 5.0):
            mks, tots, urgs, same = [], [], [], 0
            for bname, tasks, states in benchmarks:
                idx, _, mk, tot, urg, _ = _run_pso_custom(tasks, states, w_total=w_total, w_emerg=w_emerg)
                mks.append(mk)
                tots.append(tot)
                urgs.append(urg)
                if tuple(idx) == ref_assign[bname]:
                    same += 1
            weight_rows.append(dict(
                sweep="fitness_weights",
                config=f"w_total={w_total:.2f}, w_emerg={w_emerg:.1f}",
                mean_makespan_s=round(float(np.mean(mks)), 2),
                mean_total_busy_s=round(float(np.mean(tots)), 2),
                mean_emerg_finish_s=round(float(np.mean(urgs)), 2),
                matches_default=f"{same}/{len(benchmarks)}",
                mean_ms=0.0,
            ))

    # PSO algorithm hyperparameter sweep under default weights (0.15, 2.5), averaged over 5 seeds
    algo_configs = [
        ("tiny (12x15, c=1.5/1.5)", 12, 15, 0.9, 0.4, 1.5, 1.5),
        ("default (24x35, c=1.5/1.5)", 24, 35, 0.9, 0.4, 1.5, 1.5),
        ("large (48x60, c=1.5/1.5)", 48, 60, 0.9, 0.4, 1.5, 1.5),
        ("cognitive (24x35, c=2.0/1.0)", 24, 35, 0.9, 0.4, 2.0, 1.0),
        ("social (24x35, c=1.0/2.0)", 24, 35, 0.9, 0.4, 1.0, 2.0),
        ("low_inertia (24x35, w=0.7->0.2)", 24, 35, 0.7, 0.2, 1.5, 1.5),
    ]
    algo_rows = []
    for label, sw, iters, wmax, wmin, c1, c2 in algo_configs:
        fits, mks, urgs, ms_list = [], [], [], []
        for seed in (11, 22, 33, 42, 77):
            for _, tasks, states in benchmarks:
                _, fit, mk, _, urg, ms = _run_pso_custom(
                    tasks, states, w_total=0.15, w_emerg=2.5,
                    swarm_size=sw, max_iter=iters, w_max=wmax, w_min=wmin, c1=c1, c2=c2, seed=seed,
                )
                fits.append(fit)
                mks.append(mk)
                urgs.append(urg)
                ms_list.append(ms)
        algo_rows.append(dict(
            sweep="pso_hyperparams",
            config=label,
            mean_fitness=round(float(np.mean(fits)), 2),
            mean_makespan_s=round(float(np.mean(mks)), 2),
            mean_emerg_finish_s=round(float(np.mean(urgs)), 2),
            mean_ms=round(float(np.mean(ms_list)), 2),
        ))

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(RESULTS_DIR / "pso_tuning.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=["sweep", "config", "mean_fitness", "mean_makespan_s",
                                          "mean_total_busy_s", "mean_emerg_finish_s", "matches_default", "mean_ms"])
        w.writeheader()
        for r in weight_rows + algo_rows:
            w.writerow(r)

    md = [
        "# PSO Fitness Sensitivity & Hyperparameter Tuning",
        "",
        "Evaluated across 3 multi-robot hospital batches (`routine_6_dock`, `emerg_6_dock`, `emerg_6_busy`).",
        "",
        "## 1. Fitness Policy Weights Sensitivity (`w_total`, `w_emerg`)",
        "",
        "| Weights | Mean Makespan (s) | Mean Total Busy (s) | Mean Emergency Finish Sum (s) | Same Assignment as Default |",
        "|---|---:|---:|---:|---:|",
    ]
    for r in weight_rows:
        md.append(f"| `{r['config']}` | {r['mean_makespan_s']:.2f} | {r['mean_total_busy_s']:.2f} | "
                  f"{r['mean_emerg_finish_s']:.2f} | {r['matches_default']} |")
    md += [
        "",
        "## 2. PSO Algorithm Hyperparameters (5 seeds × 3 batches, fixed default weights `0.15 / 2.5`)",
        "",
        "| Config | Mean Fitness | Mean Makespan (s) | Mean Emergency Finish Sum (s) | Runtime (ms) |",
        "|---|---:|---:|---:|---:|",
    ]
    for r in algo_rows:
        md.append(f"| `{r['config']}` | {r['mean_fitness']:.2f} | {r['mean_makespan_s']:.2f} | "
                  f"{r['mean_emerg_finish_s']:.2f} | {r['mean_ms']:.2f} |")
    (RESULTS_DIR / "PSO_TUNING.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print("Wrote results/pso_tuning.csv and results/PSO_TUNING.md")
    for r in algo_rows:
        print(f"  [PSO] {r['config']:32s} | fit {r['mean_fitness']:6.2f} | mk {r['mean_makespan_s']:6.2f}s | emerg {r['mean_emerg_finish_s']:6.2f}s | {r['mean_ms']:5.2f} ms")


if __name__ == "__main__":
    main()
