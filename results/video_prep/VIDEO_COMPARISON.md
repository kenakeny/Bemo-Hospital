# Video Comparison Results (Live Gazebo Harmonic — `all (static, dynamic, emergency)` scenario, 3 identical tasks)

Shared 3 tasks across all 5 runs:
1. **Task 1 (priority 2):** Pharmacy -> Ward
2. **Task 2 (priority 1):** Laboratory -> Reception
3. **Task 3 (priority 1):** Pharmacy -> Emergency

| Scenario | Clip | Config | Planner | Controller | Allocator | Status | Completed | Sim Time (s) | Wall Time (s) | Distance (m) | Contacts (s) |
|---|---|---|---|---|---|---|---:|---:|---:|---:|---:|
| `static` | `astar_pid` | 1x A* + PID | `astar8` | `pid` | `n/a` | **PASS** | 3/3 | 179.6 | 190.5 | 51.2 | n/a |
| `static` | `dijkstra_pursuit` | 1x Dijkstra + Pure Pursuit | `dijkstra` | `pursuit` | `n/a` | **PASS** | 3/3 | 205.9 | 216.7 | 51.6 | n/a |
| `static` | `ppo` | 1x Best PPO (Optuna) | `astar8` | `ppo` | `n/a` | **PASS** | 3/3 | 182.5 | 190.2 | 55.1 | n/a |
| `static` | `ddqn` | 1x Best DDQN (24-sector) | `astar8` | `ddqn` | `n/a` | **PASS** | 3/3 | 234.6 | 245.0 | 66.3 | n/a |
| `static` | `multi` | 3x Fleet (PSO + PPO) | `astar8` | `ppo` | `pso` | **PASS** | 3/3 | 91.0 | 78.7 | 41.8 | n/a |
| `dynamic` | `astar_pid` | 1x A* + PID | `astar8` | `pid` | `n/a` | **PASS** | 3/3 | 183.7 | 195.6 | 50.1 | n/a |
| `dynamic` | `dijkstra_pursuit` | 1x Dijkstra + Pure Pursuit | `dijkstra` | `pursuit` | `n/a` | **PASS** | 3/3 | 230.4 | 246.2 | 56.7 | n/a |
| `dynamic` | `ppo` | 1x Best PPO (Optuna) | `astar8` | `ppo` | `n/a` | **PASS** | 3/3 | 170.3 | 182.0 | 51.7 | n/a |
| `dynamic` | `ddqn` | 1x Best DDQN (24-sector) | `astar8` | `ddqn` | `n/a` | **PASS** | 3/3 | 278.2 | 295.0 | 74.0 | n/a |
| `dynamic` | `multi` | 3x Fleet (PSO + PPO) | `astar8` | `ppo` | `pso` | **PASS** | 3/3 | 142.5 | 151.2 | 53.7 | n/a |
| `emergency` | `astar_pid` | 1x A* + PID | `astar8` | `pid` | `n/a` | **PASS** | 4/4 | 242.4 | 257.4 | 69.2 | n/a |
| `emergency` | `dijkstra_pursuit` | 1x Dijkstra + Pure Pursuit | `dijkstra` | `pursuit` | `n/a` | **PASS** | 4/4 | 291.9 | 309.8 | 74.0 | n/a |
| `emergency` | `ppo` | 1x Best PPO (Optuna) | `astar8` | `ppo` | `n/a` | **PASS** | 4/4 | 224.8 | 238.6 | 66.8 | n/a |
| `emergency` | `ddqn` | 1x Best DDQN (24-sector) | `astar8` | `ddqn` | `n/a` | **PASS** | 4/4 | 306.9 | 326.7 | 78.9 | n/a |
| `emergency` | `multi` | 3x Fleet (PSO + PPO) | `astar8` | `ppo` | `pso` | **PASS** | 4/4 | 87.5 | 87.5 | 57.3 | n/a |

## Video Talking Points
- **Fastest single robot:** 1x Best PPO (Optuna) at **170.3 s** sim time (vs 1x Best DDQN (24-sector) at **306.9 s**).
- **3-robot swarm speedup:** 3x Fleet (PSO + PPO) finished in **87.5 s** — **1.95x** faster than the fastest single robot and **3.51x** faster than 1x Best DDQN (24-sector).
