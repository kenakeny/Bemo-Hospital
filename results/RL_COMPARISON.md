# Phase 3 RL Controller Comparison (A* Global + Local Controllers)

| Scenario | Controller | Completed | Sim Time (s) | Distance (m) | Collision (s) | Min Clearance (m) | Replans |
|---|---|---:|---:|---:|---:|---:|---:|
| `static` | `pursuit` | 3/3 | 229.2 | 46.4 | 0.00 | 0.54 | 0 |
| `static` | `pid` | 3/3 | 158.5 | 46.1 | 0.00 | 0.54 | 0 |
| `static` | `ddqn` | 2/3 | 985.3 | 71.1 | 0.00 | 0.67 | 112 |
| `static` | `ppo` | 3/3 | 157.0 | 47.5 | 0.00 | 0.49 | 0 |
| `dynamic` | `pursuit` | 3/3 | 226.5 | 46.2 | 0.00 | 0.54 | 4 |
| `dynamic` | `pid` | 3/3 | 180.0 | 47.5 | 0.00 | 0.54 | 4 |
| `dynamic` | `ddqn` | 2/3 | 986.0 | 71.0 | 0.00 | 0.65 | 114 |
| `dynamic` | `ppo` | 3/3 | 181.0 | 53.2 | 0.00 | 0.52 | 3 |
| `high_traffic` | `pursuit` | 4/4 | 459.9 | 72.7 | 0.00 | 0.47 | 34 |
| `high_traffic` | `pid` | 4/4 | 368.1 | 83.5 | 0.00 | 0.46 | 24 |
| `high_traffic` | `ddqn` | 4/4 | 493.7 | 100.4 | 0.00 | 0.48 | 43 |
| `high_traffic` | `ppo` | 4/4 | 369.0 | 86.2 | 3.40 | -0.10 | 21 |
