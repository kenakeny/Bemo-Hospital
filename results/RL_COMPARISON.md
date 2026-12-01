# Phase 3 RL Controller Comparison (A* Global + Local Controllers)

| Scenario | Controller | Completed | Sim Time (s) | Distance (m) | Collision (s) | Min Clearance (m) | Replans | Pursuit takeover (%) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `static` | `pursuit` | 3/3 | 181.7 | 46.5 | 0.00 | 0.54 | 0 | 0.0 |
| `static` | `pid` | 3/3 | 158.5 | 46.1 | 0.00 | 0.54 | 0 | 0.0 |
| `static` | `ddqn` | 3/3 | 175.5 | 48.2 | 0.00 | 0.58 | 2 | 1.9 |
| `static` | `ppo` | 3/3 | 151.1 | 47.2 | 0.00 | 0.50 | 0 | 0.0 |
| `dynamic` | `pursuit` | 3/3 | 188.3 | 47.9 | 0.00 | 0.52 | 0 | 0.0 |
| `dynamic` | `pid` | 3/3 | 180.0 | 47.5 | 0.00 | 0.54 | 4 | 0.0 |
| `dynamic` | `ddqn` | 3/3 | 180.7 | 49.6 | 0.00 | 0.60 | 2 | 1.8 |
| `dynamic` | `ppo` | 3/3 | 178.2 | 51.8 | 0.00 | 0.50 | 8 | 1.9 |
| `emergency` | `pursuit` | 3/4 | 288.7 | 70.2 | 0.00 | 0.51 | 13 | 0.0 |
| `emergency` | `pid` | 3/4 | 272.9 | 72.6 | 0.00 | 0.52 | 10 | 0.0 |
| `emergency` | `ddqn` | 3/4 | 268.4 | 77.2 | 0.00 | 0.55 | 7 | 3.7 |
| `emergency` | `ppo` | 3/4 | 239.3 | 73.3 | 0.00 | 0.43 | 5 | 0.0 |
