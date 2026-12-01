# Focused DDQN Optuna Tuning (Loss, N-Step, LR Decay, Depth)

- **Search:** 12 Optuna `TPESampler` + `MedianPruner` trials (650 eps/trial, 4 parallel workers).
- **Space:** `loss_fn ∈ {huber_1.0, huber_0.5, mse}`, `n_step ∈ {1, 3}`, `lr ∈ [5e-5, 5e-4]`, `lr_decay ∈ {False, True}`, `tau ∈ [0.002, 0.010]`, `gamma ∈ {0.97, 0.985, 0.99, 0.995}`, `hidden ∈ {128, 256}`, `n_layers ∈ {2, 3}`, `batch_size ∈ {64, 128}`.

## Offline Validation (Val-Opt & Fresh Val-Holdout)

| Model | Val-Opt Succ / Col | Val-Opt Score | Val-Holdout Succ / Col | Val-Holdout Score | Hyperparameters |
|---|---:|---:|---:|---:|---|
| `ddqn_baseline` | 80.0% / 20.0% | 75.75 | 73.3% / 26.7% | **64.85** | `huber_1.0, n_step=1, 2x128, lr=3e-4, tau=0.005` |
| `ddqn_optuna_v2_top1` | 76.7% / 10.0% | 77.88 | 70.0% / 23.3% | **63.06** | `{'loss_fn': 'huber_0.5', 'n_step': 3, 'lr': 8.975689986676068e-05, 'lr_decay': False, 'tau': 0.004271413337963742, 'gamma': 0.985, 'hidden': 128, 'n_layers': 3, 'batch_size': 64}` |
| `ddqn_optuna_v2_top2` | 76.7% / 16.7% | 74.08 | 76.7% / 20.0% | **72.11** | `{'loss_fn': 'huber_0.5', 'n_step': 3, 'lr': 9.806290766187675e-05, 'lr_decay': True, 'tau': 0.006658208478614464, 'gamma': 0.97, 'hidden': 256, 'n_layers': 3, 'batch_size': 64}` |

## Full-Simulator Test Verification (`run_scenarios.py`, 180-Ray LiDAR + `wall_guard`)

| Model | Scenario | Completed | Sim Time (s) | Distance (m) | Collision (s) | Pursuit Takeover (%) |
|---|---|---:|---:|---:|---:|---:|
| `ddqn_baseline` | `static` | 3/3 | 175.5 | 48.2 | 0.00 | 1.9 |
| `ddqn_baseline` | `dynamic` | 3/3 | 180.7 | 49.6 | 0.00 | 1.8 |
| `ddqn_baseline` | `high_traffic` | 4/4 | 350.4 | 81.7 | 0.00 | 9.8 |
| `ddqn_optuna_v2_top1` | `static` | 3/3 | 186.5 | 49.5 | 0.00 | 1.8 |
| `ddqn_optuna_v2_top1` | `dynamic` | 3/3 | 331.2 | 53.9 | 22.40 | 13.6 |
| `ddqn_optuna_v2_top1` | `high_traffic` | 4/4 | 382.7 | 79.6 | 7.20 | 7.3 |
| `ddqn_optuna_v2_top2` | `static` | 3/3 | 199.2 | 50.6 | 0.00 | 3.4 |
| `ddqn_optuna_v2_top2` | `dynamic` | 3/3 | 180.7 | 49.6 | 0.00 | 1.8 |
| `ddqn_optuna_v2_top2` | `high_traffic` | 4/4 | 539.2 | 88.8 | 5.30 | 10.3 |

Total wall-clock time: `1270.1s`. Trial log: `results/optuna_ddqn_trials.csv`.
