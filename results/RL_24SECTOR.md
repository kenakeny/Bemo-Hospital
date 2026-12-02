# 12-Sector (18-Dim) vs. 24-Sector (30-Dim) LiDAR Observation Comparison

> **Update (Dec 2):** the shipped models are no longer the ones this file calls "promoted". After the sim-to-live alignment (fixed 0.60 m RL lookahead, 10 Hz policy, shared command slew limiter, 0.35 m/s) both were retrained at 0.35 m/s by `results/rl_experiments/retrain_035/train_all.py` (DDQN 24-sector seed 7, PPO 12-sector seed 42, picked on validation). The models described here are kept in `src/bemo_control/models/previous/` and `tuned/`. Current numbers: [`RL_COMPARISON.md`](RL_COMPARISON.md), [`GAZEBO_BENCHMARK.md`](GAZEBO_BENCHMARK.md).

All 24-sector models trained on 180-ray `HospitalRLEnv(front_sectors=24)` with `RLPolicyController` auto-detecting `obs_dim = w0.shape[1]` so 18-dim `baseline/` models stay 100% compatible.

| Model | Obs Dim | Scenario | Completed | Sim Time (s) | Distance (m) | Collision (s) | Takeover (%) |
|---|---:|---|---:|---:|---:|---:|---:|
| `ddqn_12s_baseline` | 18 | `static` | 3/3 | 175.5 | 48.2 | 0.00 | 1.9 |
| `ddqn_12s_baseline` | 18 | `dynamic` | 3/3 | 180.7 | 49.6 | 0.00 | 1.8 |
| `ddqn_12s_baseline` | 18 | `emergency` | 3/4 | 268.4 | 77.2 | 0.00 | 3.7 |
| `ddqn_12s_lr1e4` | 18 | `static` | 3/3 | 156.3 | 46.1 | 0.00 | 0.0 |
| `ddqn_12s_lr1e4` | 18 | `dynamic` | 3/3 | 192.9 | 52.4 | 0.00 | 5.3 |
| `ddqn_12s_lr1e4` | 18 | `emergency` | 3/4 | 245.3 | 67.1 | 0.00 | 1.7 |
| `ddqn_24sector` | 30 | `static` | 3/3 | 160.3 | 46.1 | 0.00 | 0.0 |
| `ddqn_24sector` | 30 | `dynamic` | 3/3 | 180.9 | 48.8 | 0.00 | 1.8 |
| `ddqn_24sector` | 30 | `emergency` | 3/4 | 240.8 | 71.4 | 0.00 | 0.0 |
| `ppo_12s_baseline` | 18 | `static` | 3/3 | 157.0 | 47.5 | 0.00 | 0.0 |
| `ppo_12s_baseline` | 18 | `dynamic` | 3/3 | 181.0 | 53.2 | 0.00 | 0.0 |
| `ppo_12s_baseline` | 18 | `emergency` | 3/4 | 222.2 | 67.1 | 0.00 | 0.0 |
| `ppo_12s_optuna_v2` | 18 | `static` | 3/3 | 151.1 | 47.2 | 0.00 | 0.0 |
| `ppo_12s_optuna_v2` | 18 | `dynamic` | 3/3 | 178.2 | 51.8 | 0.00 | 1.9 |
| `ppo_12s_optuna_v2` | 18 | `emergency` | 3/4 | 239.3 | 73.3 | 0.00 | 0.0 |
| `ppo_24sector` | 30 | `static` | 3/3 | 157.1 | 46.6 | 0.00 | 0.0 |
| `ppo_24sector` | 30 | `dynamic` | 3/3 | 184.1 | 51.6 | 0.00 | 0.0 |
| `ppo_24sector` | 30 | `emergency` | 3/4 | 252.5 | 71.9 | 0.00 | 2.7 |

Total wall-clock time: `514.4s`.
