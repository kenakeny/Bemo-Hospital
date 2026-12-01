# RL Hyperparameter Tuning (Held-Out Validation Split)

Evaluated on **30 fixed held-out episodes** (10 `static`, 10 `dynamic`, 10 `high_traffic`; seeds `1000..1029`), never seen during training and separate from the `benchmark_rl.py` test scenarios.

Selection score: `val_score = val_succ_pct - 0.5 * val_col_pct + 0.1 * val_mean_ret`.

## Double DQN

| Model | Hyperparameters | Device | Train (s) | Val Success % | Val Collision % | Val Mean Return | Val Mean Steps | Val Score |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `ddqn_baseline` | `baseline (lr=3e-4, tau=0.005, bs=128, tf=4, 1000ep)` | saved | 0.0 | 80.0% | 20.0% | 57.47 | 190.0 | **75.75** |
| `ddqn_lr1e4` | `lr=0.0001, tau=0.005, hard=0, bs=128, tf=4` | cpu | 411.4 | 76.7% | 23.3% | 52.54 | 181.0 | **70.25** |
| `ddqn_batch64_tf2` | `lr=0.0003, tau=0.005, hard=0, bs=64, tf=2` | cpu | 595.3 | 76.7% | 23.3% | 52.50 | 181.7 | **70.25** |
| `ddqn_hard500` | `lr=0.0003, tau=0.0, hard=500, bs=128, tf=4` | cpu | 398.5 | 76.7% | 23.3% | 51.89 | 173.2 | **70.19** |
| `ddqn_lr5e4_tau01` | `lr=0.0005, tau=0.01, hard=0, bs=128, tf=4` | cpu | 395.4 | 73.3% | 23.3% | 50.64 | 199.4 | **66.73** |

## PPO

| Model | Hyperparameters | Device | Train (s) | Val Success % | Val Collision % | Val Mean Return | Val Mean Steps | Val Score |
|---|---|---|---:|---:|---:|---:|---:|---:|
| `ppo_baseline` | `baseline (lr=3e-4, ent=0.005, clip=0.20, ep=10, 350k)` | saved | 0.0 | 80.0% | 20.0% | 58.23 | 194.9 | **75.82** |
| `ppo_lr1e4` | `lr=0.0001, ent=0.005, clip=0.2, ep=10` | cpu | 551.2 | 80.0% | 20.0% | 57.00 | 184.3 | **75.70** |
| `ppo_lr5e4_ep8` | `lr=0.0005, ent=0.003, clip=0.2, ep=8` | cpu | 520.0 | 70.0% | 26.7% | 46.48 | 199.4 | **61.31** |
| `ppo_clip015_ep6` | `lr=0.0003, ent=0.005, clip=0.15, ep=6` | cpu | 513.7 | 70.0% | 26.7% | 45.23 | 198.2 | **61.19** |
| `ppo_ent001` | `lr=0.0003, ent=0.001, clip=0.2, ep=10` | cpu | 549.4 | 66.7% | 26.7% | 42.29 | 193.5 | **57.56** |

## Test-Set Sanity Check (Baseline vs. Best Tuned Runner-Up)

Model selection was committed to the held-out validation split above **before** running the test scenarios. Because neither tuned grid candidate beat its baseline on `val_score`, the active deployed models remain the baselines (`src/bemo_control/models/baseline/`), while all 8 tuned checkpoints are preserved in `src/bemo_control/models/tuned/`.

For completeness, the table below compares each baseline against its top validation runner-up (`ddqn_lr1e4`, `ppo_lr1e4`) on the full `run_scenarios.py` test benchmark (180-ray LiDAR + `wall_guard` + 4 s Pure Pursuit fallback):

| Model | Scenario | Completed | Sim Time (s) | Distance (m) | Collision (s) | Pursuit Takeover (%) |
|---|---|---:|---:|---:|---:|---:|
| `ddqn_baseline` | `static` | 3/3 | 175.5 | 48.2 | 0.00 | 1.9 |
| `ddqn_lr1e4` | `static` | 3/3 | 156.3 | 46.1 | 0.00 | 0.0 |
| `ddqn_baseline` | `dynamic` | 3/3 | 180.7 | 49.6 | 0.00 | 1.8 |
| `ddqn_lr1e4` | `dynamic` | 3/3 | 192.9 | 52.4 | 0.00 | 5.3 |
| `ddqn_baseline` | `high_traffic` | 4/4 | 350.4 | 81.7 | 0.00 | 9.8 |
| `ddqn_lr1e4` | `high_traffic` | 4/4 | 339.5 | 74.3 | 0.00 | 6.5 |
| `ppo_baseline` | `static` | 3/3 | 157.0 | 47.5 | 0.00 | 0.0 |
| `ppo_lr1e4` | `static` | 3/3 | 156.6 | 45.9 | 0.00 | 0.0 |
| `ppo_baseline` | `dynamic` | 3/3 | 181.0 | 53.2 | 0.00 | 0.0 |
| `ppo_lr1e4` | `dynamic` | 3/3 | 185.1 | 51.0 | 0.00 | 1.8 |
| `ppo_baseline` | `high_traffic` | 4/4 | 369.0 | 87.0 | 0.00 | 6.0 |
| `ppo_lr1e4` | `high_traffic` | 4/4 | 366.0 | 86.5 | 0.00 | 3.3 |

**Takeaway:** Both baselines already sit near the best achievable performance for this architecture and reward shaping. Lowering learning rate to `1e-4` was the strongest alternative in both families (`ddqn_lr1e4` cut `static` and `high_traffic` sim time by `19.2 s` and `10.9 s` respectively, at the cost of `+12.2 s` in `dynamic`; `ppo_lr1e4` matched `ppo_baseline` within `1–4 s` while halving `high_traffic` takeover from `6.0%` to `3.3%`). Higher learning rates (`5e-4`), tighter PPO clipping (`0.15`), and low PPO entropy (`0.001`) all degraded validation performance (`-4` to `-18` points).

## Limitations

- Tuned candidates were trained for a shorter budget (700 DDQN episodes / 250k PPO steps) than the baseline (1,000 DDQN episodes / 350k PPO steps) to keep the grid under 15 minutes wall-clock; a single seed (`42`) was used per config.
- Validation uses `HospitalRLEnv` (36-ray sector LiDAR, single route per episode), whereas final test evaluation uses `benchmark_rl.py` (180-ray LiDAR, multi-stop missions, wall_guard + Pure Pursuit fallback).
