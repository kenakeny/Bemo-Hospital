# PSO Fitness Sensitivity & Hyperparameter Tuning

Evaluated across 3 multi-robot hospital batches (`routine_6_dock`, `emerg_6_dock`, `emerg_6_busy`).

## 1. Fitness Policy Weights Sensitivity (`w_total`, `w_emerg`)

| Weights | Mean Makespan (s) | Mean Total Busy (s) | Mean Emergency Finish Sum (s) | Same Assignment as Default |
|---|---:|---:|---:|---:|
| `w_total=0.00, w_emerg=0.0` | 59.07 | 145.45 | 39.07 | 1/3 |
| `w_total=0.00, w_emerg=1.0` | 59.07 | 145.45 | 39.07 | 1/3 |
| `w_total=0.00, w_emerg=2.5` | 59.07 | 145.45 | 39.07 | 1/3 |
| `w_total=0.00, w_emerg=5.0` | 59.07 | 145.45 | 39.07 | 1/3 |
| `w_total=0.05, w_emerg=0.0` | 57.95 | 122.04 | 42.83 | 2/3 |
| `w_total=0.05, w_emerg=1.0` | 57.95 | 131.37 | 39.07 | 3/3 |
| `w_total=0.05, w_emerg=2.5` | 57.95 | 131.37 | 39.07 | 3/3 |
| `w_total=0.05, w_emerg=5.0` | 57.95 | 131.37 | 39.07 | 3/3 |
| `w_total=0.15, w_emerg=0.0` | 57.95 | 122.04 | 42.83 | 2/3 |
| `w_total=0.15, w_emerg=1.0` | 57.95 | 131.37 | 39.07 | 3/3 |
| `w_total=0.15, w_emerg=2.5` | 57.95 | 131.37 | 39.07 | 3/3 |
| `w_total=0.15, w_emerg=5.0` | 57.95 | 131.37 | 39.07 | 3/3 |
| `w_total=0.30, w_emerg=0.0` | 57.95 | 122.04 | 42.83 | 2/3 |
| `w_total=0.30, w_emerg=1.0` | 57.95 | 131.37 | 39.07 | 3/3 |
| `w_total=0.30, w_emerg=2.5` | 57.95 | 131.37 | 39.07 | 3/3 |
| `w_total=0.30, w_emerg=5.0` | 57.95 | 131.37 | 39.07 | 3/3 |
| `w_total=0.50, w_emerg=0.0` | 60.72 | 122.15 | 42.83 | 1/3 |
| `w_total=0.50, w_emerg=1.0` | 60.72 | 122.15 | 42.83 | 1/3 |
| `w_total=0.50, w_emerg=2.5` | 60.72 | 131.48 | 39.07 | 2/3 |
| `w_total=0.50, w_emerg=5.0` | 60.72 | 131.48 | 39.07 | 2/3 |

## 2. PSO Algorithm Hyperparameters (5 seeds × 3 batches, fixed default weights `0.15 / 2.5`)

| Config | Mean Fitness | Mean Makespan (s) | Mean Emergency Finish Sum (s) | Runtime (ms) |
|---|---:|---:|---:|---:|
| `tiny (12x15, c=1.5/1.5)` | 177.68 | 59.30 | 39.07 | 3.30 |
| `default (24x35, c=1.5/1.5)` | 176.00 | 58.57 | 39.07 | 15.32 |
| `large (48x60, c=1.5/1.5)` | 175.73 | 58.45 | 39.07 | 49.88 |
| `cognitive (24x35, c=2.0/1.0)` | 175.38 | 58.15 | 39.07 | 14.85 |
| `social (24x35, c=1.0/2.0)` | 176.64 | 58.70 | 39.07 | 19.30 |
| `low_inertia (24x35, w=0.7->0.2)` | 176.22 | 58.65 | 39.07 | 46.86 |
