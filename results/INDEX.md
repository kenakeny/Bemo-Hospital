# BEMO Results Index

All experimental results, benchmarks, tuning logs, and raw run evidence organized by subsystem.

---

## 1. Live Gazebo Harmonic (`gazebo/`)
- [`gazebo/GAZEBO_BENCHMARK.md`](gazebo/GAZEBO_BENCHMARK.md) + [`gazebo/gazebo_benchmark.csv`](gazebo/gazebo_benchmark.csv) *(2026-12-10)* — Full live Gazebo Harmonic timed benchmark across `static`, `dynamic`, and `emergency` for single-robot (`astar8`, `astar`, `dijkstra` × `pursuit`, `pid`, `ddqn`, `ppo`) and 3-robot PSO swarm.
- [`gazebo/video_comparison/VIDEO_COMPARISON.md`](gazebo/video_comparison/VIDEO_COMPARISON.md) + [`video_comparison.csv`](gazebo/video_comparison/video_comparison.csv) + [`video_comparison.png`](gazebo/video_comparison/video_comparison.png) *(2026-12-08)* — Side-by-side 5-config video benchmark (`astar_pid`, `dijkstra_pursuit`, `ppo`, `ddqn`, `multi`) on shared tasks.
- [`gazebo/runs/`](gazebo/runs/) — Raw per-run Gazebo logs, task event histories (`*_history.md`), and per-task metric CSVs backing the tables above.

## 2. Mapping & SLAM (`slam/`)
- [`slam/CPP_SLAM_BENCHMARK.md`](slam/CPP_SLAM_BENCHMARK.md) + [`cpp_slam_benchmark.csv`](slam/cpp_slam_benchmark.csv) + [`cpp_slam_comparison.png`](slam/cpp_slam_comparison.png) *(2026-12-02)* — Pure C++17 vs. Python (`PySlam`) offline parity benchmark (`234.4×` speedup, `100.00%` cell agreement, `55.1%` RMSE reduction).
- [`slam/CPP_SLAM_LIVE_METRICS.md`](slam/CPP_SLAM_LIVE_METRICS.md) + [`cpp_slam_live_metrics.csv`](slam/cpp_slam_live_metrics.csv) *(2026-12-10)* — Live Gazebo + RViz2 1 Hz CPU % & RSS RAM profiling for `bemo_slam_node` during `auto_map_tour.py`.
- [`slam/OG_SLAM_LIVE_METRICS.md`](slam/OG_SLAM_LIVE_METRICS.md) + [`og_slam_live_metrics.csv`](slam/og_slam_live_metrics.csv) *(2026-12-10)* — Live Gazebo + RViz2 1 Hz CPU % & RSS RAM profiling for baseline `slam_toolbox` on the exact same tour.

## 3. Reinforcement Learning (`rl/`)
- [`rl/RL_COMPARISON.md`](rl/RL_COMPARISON.md) + [`rl_training_curves_035.png`](rl/rl_training_curves_035.png) *(2026-12-02)* — 4-way controller comparison (`Pure Pursuit`, `PID`, `DDQN`, `PPO`) and final 0.35 m/s training curves.
- [`rl/RL_ABLATION.md`](rl/RL_ABLATION.md) + [`rl_ablation.csv`](rl/rl_ablation.csv) *(2026-12-02)* — Lab 7–9 ablations (timeout bootstrapping, safety shield, hybrid takeover).
- [`rl/RL_24SECTOR.md`](rl/RL_24SECTOR.md) *(2026-12-02)* — 24-sector DDQN upgrade and evaluation.
- [`rl/tuning/`](rl/tuning/) *(2026-12-01 – 2026-12-02)* — Master summary ([`HYPERPARAMETER_TUNING_RESULTS.md`](rl/tuning/HYPERPARAMETER_TUNING_RESULTS.md)), Optuna sweeps ([`OPTUNA_RL_TUNING.md`](rl/tuning/OPTUNA_RL_TUNING.md), [`OPTUNA_DDQN_TUNING.md`](rl/tuning/OPTUNA_DDQN_TUNING.md)), grid tuning ([`RL_TUNING.md`](rl/tuning/RL_TUNING.md)), trial CSVs, and plots.
- [`rl/experiments/retrain_035/`](rl/experiments/retrain_035/) — Reproducible training & plotting scripts (`train_shipped.py`, `train_all.py`, `plot_curves.py`) for the two shipped models in `src/bemo_control/models/`.

## 4. Multi-Robot Swarm & PSO (`swarm/`)
- [`swarm/SWARM_RL_COMPARISON.md`](swarm/SWARM_RL_COMPARISON.md) + [`swarm_rl_comparison.csv`](swarm/swarm_rl_comparison.csv) *(2026-12-01)* — 3-robot swarm evaluation across classical and RL controllers.
- [`swarm/PSO_TUNING.md`](swarm/PSO_TUNING.md) + [`pso_tuning.csv`](swarm/pso_tuning.csv) *(2026-12-01)* — Discrete PSO hyperparameter sweep (`swarm_size`, `max_iter`, inertia/cognitive/social weights).
- [`swarm/MULTI_RESULTS.md`](swarm/MULTI_RESULTS.md) *(2026-11-30)* — Offline 1-robot vs. 3-robot concurrent hospital delivery benchmark.

## 5. Offline Baselines (`baselines/`)
- [`baselines/RESULTS.md`](baselines/RESULTS.md) + [`summary.csv`](baselines/summary.csv), [`tasks.csv`](baselines/tasks.csv), [`planner_benchmark.csv`](baselines/planner_benchmark.csv), [`nav_before_after_offline.csv`](baselines/nav_before_after_offline.csv), [`events.log`](baselines/events.log) *(2026-11-30)* — Core single-robot offline baseline results and before/after navigation metrics.
