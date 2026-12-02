# Live Gazebo Harmonic Timed Benchmark (single, multi_3x: static, dynamic, emergency)

| Mode | Scenario | Planner | Controller | Allocator | Status | Completed | Wall Time (s) | Sim Time (s) | Distance (m) |
|---|---|---|---|---|---|---:|---:|---:|---:|
| `single` | `static` | `astar` | `pursuit` | `n/a` | **PASS** | 3/3 | 200.4 | 210.7 | 51.4 |
| `single` | `static` | `astar` | `pid` | `n/a` | **PASS** | 3/3 | 173.5 | 180.8 | 52.1 |
| `single` | `static` | `astar` | `ddqn` | `n/a` | **PASS** | 3/3 | 243.9 | 256.7 | 61.3 |
| `single` | `static` | `astar` | `ppo` | `n/a` | **PASS** | 3/3 | 161.8 | 171.2 | 51.7 |
| `single` | `dynamic` | `astar` | `pursuit` | `n/a` | **PASS** | 3/3 | 250.2 | 242.2 | 55.9 |
| `single` | `dynamic` | `astar` | `pid` | `n/a` | **PASS** | 3/3 | 197.0 | 203.7 | 54.7 |
| `single` | `dynamic` | `astar` | `ddqn` | `n/a` | **PASS** | 3/3 | 310.4 | 327.4 | 82.5 |
| `single` | `dynamic` | `astar` | `ppo` | `n/a` | **PASS** | 3/3 | 206.4 | 215.0 | 58.5 |
| `single` | `emergency` | `astar` | `pursuit` | `n/a` | **PASS** | 4/4 | 394.3 | 412.4 | 97.7 |
| `single` | `emergency` | `astar` | `pid` | `n/a` | **PASS** | 4/4 | 347.4 | 364.6 | 99.2 |
| `single` | `emergency` | `astar` | `ddqn` | `n/a` | **PASS** | 4/4 | 335.6 | 351.6 | 98.1 |
| `single` | `emergency` | `astar` | `ppo` | `n/a` | **PASS** | 4/4 | 339.7 | 359.4 | 104.5 |
| `multi_3x` | `static` | `astar` | `pursuit` | `pso` | **TIMEOUT** | 0/4 | 641.1 | 408.1 | 18.6 |
| `multi_3x` | `static` | `astar` | `pid` | `pso` | **FAIL** | 3/4 | 476.5 | 330.0 | 78.0 |
| `multi_3x` | `static` | `astar` | `ddqn` | `pso` | **TIMEOUT** | 0/4 | 636.6 | 0.0 | 0.0 |
| `multi_3x` | `static` | `astar` | `ppo` | `pso` | **PASS** | 4/4 | 184.6 | 203.5 | 107.0 |
| `multi_3x` | `dynamic` | `astar` | `pursuit` | `pso` | **PASS** | 4/4 | 614.3 | 337.5 | 84.5 |
| `single` | `static` | `dijkstra` | `pursuit` | `n/a` | **PASS** | 3/3 | 230.5 | 239.9 | 53.0 |
| `single` | `static` | `astar8` | `pursuit` | `n/a` | **PASS** | 3/3 | 198.4 | 207.9 | 51.0 |
| `single` | `static` | `astar8` | `pid` | `n/a` | **PASS** | 3/3 | 179.9 | 187.4 | 53.2 |
| `single` | `dynamic` | `astar8` | `pursuit` | `n/a` | **PASS** | 3/3 | 236.5 | 226.4 | 54.6 |
| `single` | `dynamic` | `astar8` | `pid` | `n/a` | **PASS** | 3/3 | 245.4 | 233.4 | 52.0 |
| `single` | `emergency` | `astar8` | `pursuit` | `n/a` | **PASS** | 4/4 | 401.8 | 417.4 | 95.3 |
| `single` | `emergency` | `astar8` | `pid` | `n/a` | **PASS** | 4/4 | 297.3 | 306.9 | 88.7 |
| `single` | `static` | `astar8` | `ddqn` | `n/a` | **PASS** | 3/3 | 187.5 | 196.8 | 52.5 |
| `single` | `static` | `astar8` | `ppo` | `n/a` | **PASS** | 3/3 | 174.7 | 184.2 | 56.5 |
| `single` | `dynamic` | `astar8` | `ddqn` | `n/a` | **PASS** | 3/3 | 288.8 | 299.1 | 70.3 |
| `single` | `dynamic` | `astar8` | `ppo` | `n/a` | **PASS** | 3/3 | 190.3 | 190.8 | 52.9 |
| `single` | `emergency` | `astar8` | `ddqn` | `n/a` | **PASS** | 4/4 | 337.9 | 350.8 | 98.7 |
| `single` | `emergency` | `astar8` | `ppo` | `n/a` | **PASS** | 4/4 | 367.6 | 385.4 | 107.5 |
| `multi_3x` | `static` | `astar8` | `pursuit` | `pso` | **PASS** | 3/3 | 163.7 | 193.0 | 53.0 |
| `multi_3x` | `static` | `astar8` | `pid` | `pso` | **PASS** | 3/3 | 128.7 | 150.5 | 58.6 |
| `multi_3x` | `static` | `astar8` | `ddqn` | `pso` | **PASS** | 3/3 | 121.2 | 143.5 | 50.5 |
| `multi_3x` | `static` | `astar8` | `ppo` | `pso` | **PASS** | 3/3 | 79.1 | 101.0 | 42.5 |
| `multi_3x` | `dynamic` | `astar8` | `pursuit` | `pso` | **PASS** | 3/3 | 158.9 | 173.5 | 51.2 |
| `multi_3x` | `dynamic` | `astar8` | `pid` | `pso` | **PASS** | 3/3 | 92.7 | 100.5 | 44.0 |
| `multi_3x` | `dynamic` | `astar8` | `ddqn` | `pso` | **PASS** | 3/3 | 156.1 | 169.5 | 60.9 |
| `multi_3x` | `dynamic` | `astar8` | `ppo` | `pso` | **PASS** | 3/3 | 106.2 | 120.6 | 47.9 |
| `multi_3x` | `emergency` | `astar8` | `pursuit` | `pso` | **PASS** | 4/4 | 167.4 | 179.0 | 66.3 |
| `multi_3x` | `emergency` | `astar8` | `pid` | `pso` | **PASS** | 4/4 | 98.2 | 111.5 | 59.1 |
| `multi_3x` | `emergency` | `astar8` | `ddqn` | `pso` | **PASS** | 4/4 | 104.5 | 118.0 | 63.9 |
| `multi_3x` | `emergency` | `astar8` | `ppo` | `pso` | **PASS** | 4/4 | 78.6 | 92.0 | 56.8 |
