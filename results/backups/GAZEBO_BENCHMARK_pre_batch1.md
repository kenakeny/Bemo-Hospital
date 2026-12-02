# Live Gazebo Harmonic Timed Benchmark (single: static, dynamic)

| Mode | Scenario | Planner | Controller | Allocator | Status | Completed | Wall Time (s) | Sim Time (s) | Distance (m) |
|---|---|---|---|---|---|---:|---:|---:|---:|
| `single` | `static` | `astar` | `pursuit` | `n/a` | **PASS** | 3/3 | 262.5 | 220.3 | 53.0 |
| `single` | `static` | `astar` | `pid` | `n/a` | **PASS** | 3/3 | 216.3 | 176.4 | 50.5 |
| `single` | `static` | `astar` | `ddqn` | `n/a` | **PASS** | 3/3 | 224.8 | 183.4 | 50.6 |
| `single` | `static` | `astar` | `ppo` | `n/a` | **PASS** | 3/3 | 260.5 | 217.8 | 66.0 |
| `single` | `dynamic` | `astar` | `pursuit` | `n/a` | **PASS** | 3/3 | 271.2 | 223.8 | 55.0 |
| `single` | `dynamic` | `astar` | `pid` | `n/a` | **PASS** | 3/3 | 246.3 | 202.0 | 56.2 |
| `single` | `dynamic` | `astar` | `ddqn` | `n/a` | **TIMEOUT** | 0/3 | 1240.4 | — | 0.0 |
| `single` | `dynamic` | `astar` | `ppo` | `n/a` | **TIMEOUT** | 1/3 | 1240.4 | 26.6 | 12.1 |
