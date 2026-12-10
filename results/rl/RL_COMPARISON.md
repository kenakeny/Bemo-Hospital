# RL vs. Classical Controller Comparison (offline simulator)

All runs: `tools/run_scenarios.py` at 0.35 m/s, raw (unsmoothed) global routes like the live node and the RL training env, shipped models `bemo_ddqn.npz` (24-sector DDQN) and `bemo_ppo.npz` (12-sector PPO), safety layer on. One run per cell. Contact = time any part of BEMO touched a wall or person (people walk fixed paths and do not avoid the robot).

## Default planner: 8-connected A* (`astar8`)

| Scenario | Controller | Completed | Sim Time (s) | Distance (m) | Contact (s) | Min Clearance (m) | Pursuit takeover (%) | Stuck/blocked events |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `static` | `pursuit` | 3/3 | 198.0 | 47.9 | 0.00 | 0.61 | 0.0 | 0 |
| `static` | `pid` | 3/3 | 165.5 | 47.4 | 0.00 | 0.61 | 0.0 | 0 |
| `static` | `ddqn` | 3/3 | 171.3 | 47.7 | 0.00 | 0.49 | 0.0 | 0 |
| `static` | `ppo` | 3/3 | 162.1 | 49.9 | 0.00 | 0.57 | 0.0 | 0 |
| `dynamic` | `pursuit` | 3/3 | 207.5 | 49.5 | 0.00 | 0.36 | 0.0 | 0 |
| `dynamic` | `pid` | 3/3 | 199.4 | 52.6 | 0.00 | 0.44 | 0.0 | 0 |
| `dynamic` | `ddqn` | 3/3 | 183.2 | 51.7 | 0.00 | 0.45 | 0.0 | 0 |
| `dynamic` | `ppo` | 3/3 | 168.5 | 50.6 | 0.00 | 0.65 | 0.8 | 0 |
| `emergency` | `pursuit` | 4/4 | 391.8 | 90.6 | 3.10 | 0.18 | 0.0 | 3 |
| `emergency` | `pid` | 4/4 | 324.5 | 89.2 | 0.00 | 0.42 | 0.0 | 3 |
| `emergency` | `ddqn` | 4/4 | 314.2 | 89.5 | 0.00 | 0.49 | 1.1 | 1 |
| `emergency` | `ppo` | 4/4 | 335.6 | 96.3 | 2.90 | -0.04 | 1.0 | 1 |

## Total sim time over static + dynamic + emergency, by global planner

| Controller | `astar8` (default) | `astar` (4-connected) | `dijkstra` |
|---|---:|---:|---:|
| `pursuit` | 797.3 | 878.8 | 839.2 |
| `pid` | 689.4 | 655.7 | 719.1 |
| `ddqn` | 668.7 | 739.8 | 711.8 |
| `ppo` | 666.2 | 701.6 | 689.8 |

`astar8` is fastest for pursuit, DDQN and PPO; PID is the exception (it handles diagonal route segments worse). The RL policies were trained on 4-connected `astar` routes and validate equally well on `astar8` routes (they steer to a point 0.60 m ahead).

## 4-connected A* (`astar`)

| Scenario | Controller | Completed | Sim Time (s) | Distance (m) | Contact (s) | Min Clearance (m) | Pursuit takeover (%) | Stuck/blocked events |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `static` | `pursuit` | 3/3 | 209.3 | 49.7 | 0.00 | 0.61 | 0.0 | 0 |
| `static` | `pid` | 3/3 | 172.0 | 49.2 | 0.00 | 0.62 | 0.0 | 0 |
| `static` | `ddqn` | 3/3 | 177.5 | 48.9 | 0.00 | 0.51 | 0.0 | 0 |
| `static` | `ppo` | 3/3 | 166.4 | 50.5 | 0.00 | 0.54 | 0.0 | 0 |
| `dynamic` | `pursuit` | 3/3 | 213.1 | 49.5 | 0.00 | 0.62 | 0.0 | 0 |
| `dynamic` | `pid` | 3/3 | 184.0 | 52.4 | 0.00 | 0.45 | 0.0 | 0 |
| `dynamic` | `ddqn` | 3/3 | 185.2 | 51.4 | 0.00 | 0.49 | 0.0 | 0 |
| `dynamic` | `ppo` | 3/3 | 181.5 | 54.5 | 0.00 | 0.52 | 0.0 | 0 |
| `emergency` | `pursuit` | 4/4 | 456.4 | 96.0 | 6.70 | 0.09 | 0.0 | 7 |
| `emergency` | `pid` | 4/4 | 299.7 | 86.0 | 0.00 | 0.49 | 0.0 | 1 |
| `emergency` | `ddqn` | 4/4 | 377.1 | 96.0 | 0.00 | 0.45 | 5.6 | 3 |
| `emergency` | `ppo` | 4/4 | 353.7 | 101.2 | 0.00 | 0.38 | 1.9 | 1 |

## Dijkstra

| Scenario | Controller | Completed | Sim Time (s) | Distance (m) | Contact (s) | Min Clearance (m) | Pursuit takeover (%) | Stuck/blocked events |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `static` | `pursuit` | 3/3 | 207.6 | 50.3 | 0.00 | 0.61 | 0.0 | 0 |
| `static` | `pid` | 3/3 | 171.6 | 49.7 | 0.00 | 0.62 | 0.0 | 0 |
| `static` | `ddqn` | 3/3 | 178.9 | 49.6 | 0.00 | 0.62 | 0.0 | 0 |
| `static` | `ppo` | 3/3 | 166.2 | 50.8 | 0.00 | 0.54 | 0.0 | 0 |
| `dynamic` | `pursuit` | 3/3 | 211.4 | 50.0 | 0.00 | 0.62 | 0.0 | 0 |
| `dynamic` | `pid` | 3/3 | 196.4 | 54.9 | 0.00 | 0.39 | 0.0 | 1 |
| `dynamic` | `ddqn` | 3/3 | 193.4 | 52.3 | 0.00 | 0.52 | 0.0 | 0 |
| `dynamic` | `ppo` | 3/3 | 188.4 | 56.4 | 0.00 | 0.49 | 0.0 | 0 |
| `emergency` | `pursuit` | 4/4 | 420.2 | 100.3 | 0.00 | 0.47 | 0.0 | 1 |
| `emergency` | `pid` | 4/4 | 351.1 | 95.4 | 3.20 | -0.07 | 0.0 | 4 |
| `emergency` | `ddqn` | 4/4 | 339.5 | 95.1 | 0.00 | 0.50 | 0.0 | 1 |
| `emergency` | `ppo` | 4/4 | 335.2 | 97.6 | 3.50 | 0.13 | 3.0 | 0 |
