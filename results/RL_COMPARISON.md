# Phase 3 RL Controller Comparison (A* Global + Local Controllers)

| Scenario | Controller | Completed | Sim Time (s) | Distance (m) | Collision (s) | Min Clearance (m) | Replans | Pursuit takeover (%) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `static` | `pursuit` | 3/3 | 181.7 | 46.5 | 0.00 | 0.54 | 0 | 0.0 |
| `static` | `pid` | 3/3 | 158.5 | 46.1 | 0.00 | 0.54 | 0 | 0.0 |
| `static` | `ddqn` | 3/3 | 175.5 | 48.2 | 0.00 | 0.58 | 2 | 1.9 |
| `static` | `ppo` | 3/3 | 157.0 | 47.5 | 0.00 | 0.49 | 0 | 0.0 |
| `dynamic` | `pursuit` | 3/3 | 188.3 | 47.9 | 0.00 | 0.52 | 0 | 0.0 |
| `dynamic` | `pid` | 3/3 | 180.0 | 47.5 | 0.00 | 0.54 | 4 | 0.0 |
| `dynamic` | `ddqn` | 3/3 | 180.7 | 49.6 | 0.00 | 0.60 | 2 | 1.8 |
| `dynamic` | `ppo` | 3/3 | 181.0 | 53.2 | 0.00 | 0.52 | 3 | 0.0 |
| `high_traffic` | `pursuit` | 4/4 | 431.2 | 82.8 | 0.00 | 0.51 | 39 | 0.0 |
| `high_traffic` | `pid` | 4/4 | 368.1 | 83.5 | 0.00 | 0.46 | 24 | 0.0 |
| `high_traffic` | `ddqn` | 4/4 | 350.4 | 81.7 | 0.00 | 0.45 | 24 | 9.8 |
| `high_traffic` | `ppo` | 4/4 | 369.0 | 87.0 | 0.00 | 0.48 | 30 | 6.0 |
