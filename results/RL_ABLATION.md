# RL Algorithm & Safety-Shield Ablation (Tabular Q, Lab7 DDQN, Safety DDQN, Hybrid Shielded DDQN, PPO)

Fixes applied to all `v3` trainers: (1) restored safe reverse as action 7 in `DDQN_ACTIONS` (backwards-compatible with 7-action `baseline/bemo_ddqn.npz`), (2) Lab 7 `terminated` vs `truncated` timeout bootstrapping, (3) live `rear_ok` gating during training, (4) 72-ray front LiDAR in `HospitalRLEnv`.

## 1. Fresh Val-Holdout (30 Unseen Episodes, Raw Policy Without Shield)

| Model | Val-Holdout Success % | Val-Holdout Collision % | Mean Return | Val Score |
|---|---:|---:|---:|---:|
| `ddqn_baseline (7-act)` | 73.3% | 26.7% | 48.45 | **64.85** |
| `ppo_baseline (128)` | 76.7% | 23.3% | 52.76 | **70.28** |
| `ppo_optuna_v2 (64)` | 83.3% | 16.7% | 61.58 | **81.16** |
| `tabular_q` | 66.7% | 16.7% | 44.69 | **62.80** |
| `ddqn_v3_lab7` | 83.3% | 16.7% | 60.69 | **81.07** |
| `ddqn_v3_safe` | 70.0% | 23.3% | 46.24 | **62.96** |
| `ppo_v3_optuna` | 76.7% | 23.3% | 53.03 | **70.30** |

## 2. Offline Kinematic Simulator Ablation (`tools/run_scenarios.py`, 180-Ray LiDAR; not live Gazebo)

| Variant | Runtime Shield | Scenario | Completed | Sim Time (s) | Distance (m) | Collision (s) | Pursuit Takeover (%) |
|---|---|---|---:|---:|---:|---:|---:|
| `1. Lab7 DDQN (8-act)` | OFF | `static` | 2/3 | 1012.5 | 85.0 | 0.00 | 0.0 |
| `1. Lab7 DDQN (8-act)` | OFF | `dynamic` | 2/3 | 1038.7 | 96.8 | 0.00 | 0.0 |
| `1. Lab7 DDQN (8-act)` | OFF | `high_traffic` | 4/4 | 663.7 | 109.7 | 4.10 | 0.0 |
| `1b. Lab7 DDQN + Shield` | ON | `static` | 2/3 | 1011.9 | 85.1 | 0.00 | 0.8 |
| `1b. Lab7 DDQN + Shield` | ON | `dynamic` | 3/3 | 195.8 | 50.5 | 0.00 | 3.4 |
| `1b. Lab7 DDQN + Shield` | ON | `high_traffic` | 4/4 | 407.4 | 81.1 | 0.00 | 12.1 |
| `2. Safety DDQN (8-act)` | OFF | `static` | 2/3 | 1002.1 | 83.0 | 0.00 | 0.0 |
| `2. Safety DDQN (8-act)` | OFF | `dynamic` | 3/3 | 188.0 | 48.9 | 0.00 | 0.0 |
| `2. Safety DDQN (8-act)` | OFF | `high_traffic` | 4/4 | 659.6 | 97.4 | 0.00 | 0.0 |
| `3. Hybrid Shielded DDQN` | ON | `static` | 3/3 | 184.5 | 47.9 | 0.00 | 1.8 |
| `3. Hybrid Shielded DDQN` | ON | `dynamic` | 3/3 | 190.0 | 49.0 | 0.00 | 1.7 |
| `3. Hybrid Shielded DDQN` | ON | `high_traffic` | 4/4 | 538.4 | 95.6 | 3.80 | 11.6 |
| `Baseline DDQN Raw` | OFF | `static` | 2/3 | 985.3 | 71.1 | 0.00 | 0.0 |
| `Baseline DDQN Raw` | OFF | `dynamic` | 2/3 | 986.0 | 71.0 | 0.00 | 0.0 |
| `Baseline DDQN Raw` | OFF | `high_traffic` | 4/4 | 493.7 | 100.4 | 0.00 | 0.0 |
| `Baseline DDQN + Shield` | ON | `static` | 3/3 | 175.5 | 48.2 | 0.00 | 1.9 |
| `Baseline DDQN + Shield` | ON | `dynamic` | 3/3 | 180.7 | 49.6 | 0.00 | 1.8 |
| `Baseline DDQN + Shield` | ON | `high_traffic` | 4/4 | 350.4 | 81.7 | 0.00 | 9.8 |
| `PPO Optuna v2 Raw` | OFF | `static` | 3/3 | 151.1 | 47.2 | 0.00 | 0.0 |
| `PPO Optuna v2 Raw` | OFF | `dynamic` | 3/3 | 176.6 | 51.6 | 0.00 | 0.0 |
| `PPO Optuna v2 Raw` | OFF | `high_traffic` | 4/4 | 307.2 | 76.4 | 0.00 | 0.0 |
| `PPO Optuna v2 + Shield` | ON | `static` | 3/3 | 151.1 | 47.2 | 0.00 | 0.0 |
| `PPO Optuna v2 + Shield` | ON | `dynamic` | 3/3 | 178.2 | 51.8 | 0.00 | 1.9 |
| `PPO Optuna v2 + Shield` | ON | `high_traffic` | 4/4 | 309.6 | 78.8 | 0.00 | 5.5 |
| `PPO v3 Fixed Raw` | OFF | `static` | 3/3 | 154.2 | 47.3 | 0.00 | 0.0 |
| `PPO v3 Fixed Raw` | OFF | `dynamic` | 3/3 | 175.5 | 49.9 | 0.00 | 0.0 |
| `PPO v3 Fixed Raw` | OFF | `high_traffic` | 4/4 | 423.7 | 100.7 | 0.00 | 0.0 |
| `PPO v3 Fixed + Shield` | ON | `static` | 3/3 | 154.2 | 47.3 | 0.00 | 0.0 |
| `PPO v3 Fixed + Shield` | ON | `dynamic` | 3/3 | 175.5 | 49.9 | 0.00 | 1.9 |
| `PPO v3 Fixed + Shield` | ON | `high_traffic` | 4/4 | 311.5 | 80.3 | 0.00 | 6.2 |

Total wall-clock time: `915.3s`. Raw CSV: `results/rl_ablation.csv`.
