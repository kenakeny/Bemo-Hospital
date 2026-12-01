# Optuna RL Hyperparameter Optimization (TPE + MedianPruner)

- **Optimizer:** Optuna `TPESampler` + `MedianPruner`, 12 trials per algorithm (4 parallel CPU workers).
- **Splits:**
  - **Val-Opt (30 episodes, seeds `1000..1029`):** used by Optuna objective and periodic validation checkpointing.
  - **Val-Holdout (30 fresh episodes, seeds `2000..2029`):** never seen by Optuna; used to verify no overfitting to Val-Opt.
- **Selection Score:** `score = succ_pct - 0.5 * col_pct + 0.1 * mean_ret`.

## Baseline vs. Optuna Full-Budget Winners

| Model | Budget | Val-Opt Succ / Col | Val-Opt Score | Val-Holdout Succ / Col | Val-Holdout Score |
|---|---|---:|---:|---:|---:|
| `ddqn_baseline` | 1000 eps | 80.0% / 20.0% | 75.75 | 73.3% / 26.7% | **64.85** |
| `ddqn_optuna_best` | 1200 eps | 80.0% / 20.0% | 75.64 | 76.7% / 23.3% | **70.31** |
| `ppo_baseline` | 350k steps | 80.0% / 20.0% | 75.82 | 76.7% / 23.3% | **70.32** |
| `ppo_optuna_best` | 400k steps | 83.3% / 16.7% | 81.06 | 83.3% / 16.7% | **81.16** |

## Best Hyperparameters Found

- **DDQN:** `{'lr': 0.00035752691955677783, 'gamma': 0.99, 'tau': 0.012135661713158845, 'batch_size': 128, 'train_freq': 4, 'decay_frac': 0.7045735391149404, 'hidden': 64}`
- **PPO:** `{'lr': 0.00021893287632769907, 'gamma': 0.985, 'gae_lambda': 0.901956298061468, 'clip_eps': 0.2322318620581994, 'ent_coef': 0.01703650675943587, 'epochs': 9, 'minibatch': 128, 'hidden': 64}`

## Test-Set Verification (`run_scenarios.py`, 180-Ray LiDAR + `wall_guard` + 4 s Fallback)

| Model | Scenario | Completed | Sim Time (s) | Distance (m) | Collision (s) | Pursuit Takeover (%) |
|---|---|---:|---:|---:|---:|---:|
| `ddqn_baseline` | `static` | 3/3 | 175.5 | 48.2 | 0.00 | 1.9 |
| `ddqn_optuna_best` | `static` | 2/3 | 1005.3 | 83.3 | 0.00 | 1.3 |
| `ddqn_baseline` | `dynamic` | 3/3 | 180.7 | 49.6 | 0.00 | 1.8 |
| `ddqn_optuna_best` | `dynamic` | 3/3 | 215.9 | 49.5 | 5.30 | 5.0 |
| `ddqn_baseline` | `high_traffic` | 4/4 | 350.4 | 81.7 | 0.00 | 9.8 |
| `ddqn_optuna_best` | `high_traffic` | 4/4 | 447.0 | 89.7 | 3.90 | 10.0 |
| `ppo_baseline` | `static` | 3/3 | 157.0 | 47.5 | 0.00 | 0.0 |
| `ppo_optuna_best` | `static` | 3/3 | **151.1** | 47.2 | 0.00 | 0.0 |
| `ppo_baseline` | `dynamic` | 3/3 | 181.0 | 53.2 | 0.00 | 0.0 |
| `ppo_optuna_best` | `dynamic` | 3/3 | **178.2** | 51.8 | 0.00 | 1.9 |
| `ppo_baseline` | `high_traffic` | 4/4 | 369.0 | 87.0 | 0.00 | 6.0 |
| `ppo_optuna_best` | `high_traffic` | 4/4 | **309.6** | 78.8 | 0.00 | 5.5 |

## Promotion Decision & Limitations

- **PPO promoted (`ppo_optuna_best` -> `src/bemo_control/models/bemo_ppo.{npz,pt}`):** Beat `ppo_baseline` on Val-Opt (`81.06` vs `75.82`), fresh Val-Holdout (`81.16` vs `70.32`, `+6.6%` success / `-6.6%` collisions), and all three full-simulator test scenarios (`static`: `-3.8%`, `dynamic`: `-1.5%`, `high_traffic`: `-16.1%` / `-59.4 s`, all at `100%` completion and `0.00 s` collisions) while shrinking network width from `128` to `64`.
- **DDQN kept on baseline (`ddqn_baseline`):** Although `ddqn_optuna_best` beat `ddqn_baseline` on the fast 36-ray `HospitalRLEnv` Val-Holdout (`70.31` vs `64.85`), it regressed on the full 180-ray multi-stop simulator (`2/3` in `static`, `5.30 s` / `3.90 s` collisions in `dynamic` / `high_traffic`). This sim-to-eval gap shows why offline proxy validation must be paired with full-simulator safety verification before deploying a discrete controller.
- **Unoptimized baselines preserved:** Both original models remain untouched in `src/bemo_control/models/baseline/`.

Total wall-clock time: `1349.5s`. Full trial log: `results/optuna_rl_trials.csv`.
