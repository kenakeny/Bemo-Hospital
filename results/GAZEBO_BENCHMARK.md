# Live Gazebo Harmonic Timed Benchmark (single, multi_3x: static, dynamic, emergency)

| Mode | Scenario | Planner | Controller | Allocator | Status | Completed | Wall Time (s) | Sim Time (s) | Distance (m) |
|---|---|---|---|---|---|---:|---:|---:|---:|
| `single` | `static` | `astar` | `pursuit` | `n/a` | **PASS** | 3/3 | 262.5 | 220.3 | 53.0 |
| `single` | `static` | `astar` | `pid` | `n/a` | **PASS** | 3/3 | 216.3 | 176.4 | 50.5 |
| `single` | `static` | `astar` | `ddqn` | `n/a` | **PASS** | 3/3 | 224.8 | 183.4 | 50.6 |
| `single` | `static` | `astar` | `ppo` | `n/a` | **PASS** | 3/3 | 260.5 | 217.8 | 66.0 |
| `single` | `dynamic` | `astar` | `pursuit` | `n/a` | **PASS** | 3/3 | 271.2 | 223.8 | 55.0 |
| `single` | `dynamic` | `astar` | `pid` | `n/a` | **PASS** | 3/3 | 246.3 | 202.0 | 56.2 |
| `single` | `dynamic` | `astar` | `ddqn` | `n/a` | **FAIL** | 2/3 | 266.0 | 271.6 | 48.1 |
| `single` | `dynamic` | `astar` | `ppo` | `n/a` | **PASS** | 3/3 | 202.3 | 206.9 | 57.6 |
| `single` | `emergency` | `astar` | `pursuit` | `n/a` | **PASS** | 3/3 (X1:ACCESS_DENIED) | 296.5 | 301.2 | 74.3 |
| `single` | `emergency` | `astar` | `pid` | `n/a` | **PASS** | 3/3 (X1:ACCESS_DENIED) | 257.0 | 259.8 | 72.3 |
| `single` | `emergency` | `astar` | `ddqn` | `n/a` | **PASS** | 3/3 (X1:ACCESS_DENIED) | 320.2 | 323.1 | 78.1 |
| `single` | `emergency` | `astar` | `ppo` | `n/a` | **TIMEOUT** | 1/3 (X1:ACCESS_DENIED) | 422.0 | 283.8 | 2666.0 |
| `multi_3x` | `static` | `astar` | `pursuit` | `pso` | **TIMEOUT** | 0/4 | 641.1 | 408.1 | 18.6 |
| `multi_3x` | `static` | `astar` | `pid` | `pso` | **FAIL** | 3/4 | 476.5 | 330.0 | 78.0 |
| `multi_3x` | `static` | `astar` | `ddqn` | `pso` | **TIMEOUT** | 0/4 | 636.6 | 0.0 | 0.0 |
| `multi_3x` | `static` | `astar` | `ppo` | `pso` | **PASS** | 4/4 | 184.6 | 203.5 | 107.0 |
| `multi_3x` | `dynamic` | `astar` | `pursuit` | `pso` | **PASS** | 4/4 | 614.3 | 337.5 | 84.5 |
