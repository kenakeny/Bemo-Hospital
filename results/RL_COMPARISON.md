# Phase 3 RL Controller Comparison (A* Global + Local Controllers)

| Scenario | Controller | Completed | Sim Time (s) | Distance (m) | Collision (s) | Min Clearance (m) | Replans |
|---|---|---:|---:|---:|---:|---:|---:|
| `static` | `pursuit` | 3/3 | 229.2 | 46.4 | 0.00 | 0.54 | 0 |
| `static` | `pid` | 3/3 | 158.5 | 46.1 | 0.00 | 0.54 | 0 |
| `static` | `ddqn` | 2/3 | 1020.2 | 91.4 | 0.00 | 0.55 | 107 |
| `static` | `ppo` | 3/3 | 188.0 | 47.8 | 0.00 | 0.53 | 0 |
| `dynamic` | `pursuit` | 3/3 | 226.5 | 46.2 | 0.00 | 0.54 | 4 |
| `dynamic` | `pid` | 3/3 | 180.0 | 47.5 | 0.00 | 0.54 | 4 |
| `dynamic` | `ddqn` | 3/3 | 354.8 | 65.8 | 5.20 | -0.05 | 23 |
| `dynamic` | `ppo` | 3/3 | 512.9 | 59.2 | 49.00 | 0.06 | 38 |
| `high_traffic` | `pursuit` | 4/4 | 459.9 | 72.7 | 0.00 | 0.47 | 34 |
| `high_traffic` | `pid` | 4/4 | 368.1 | 83.5 | 0.00 | 0.46 | 24 |
| `high_traffic` | `ddqn` | 3/4 | 1388.4 | 315.0 | 13.80 | -0.01 | 154 |
| `high_traffic` | `ppo` | 4/4 | 527.6 | 111.5 | 0.00 | 0.49 | 30 |
