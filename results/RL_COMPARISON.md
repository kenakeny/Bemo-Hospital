# Phase 3 RL Controller Comparison — Offline Kinematic Simulator (`tools/run_scenarios.py`)

> **Environment:** Offline single-robot kinematic simulator (`tools/run_scenarios.py`, A* global planner, single scripted run per cell; not live Gazebo). In `emergency`, `3/4` reflects 3 completed deliveries plus 1 intentional `ACCESS_DENIED` on unauthorized `X1` (`Operating_Theatre`).

| Scenario | Controller | Completed | Sim Time (s) | Distance (m) | Collision (s) | Min Clearance (m) | Replans | Pursuit takeover (%) |
|---|---|---:|---:|---:|---:|---:|---:|---:|
| `static` | `pursuit` | 3/3 | 181.7 | 46.5 | 0.00 | 0.54 | 0 | 0.0 |
| `static` | `pid` | 3/3 | 158.5 | 46.1 | 0.00 | 0.54 | 0 | 0.0 |
| `static` | `ddqn` | 3/3 | 160.3 | 46.1 | 0.00 | 0.43 | 0 | 0.0 |
| `static` | `ppo` | 3/3 | 151.1 | 47.2 | 0.00 | 0.50 | 0 | 0.0 |
| `dynamic` | `pursuit` | 3/3 | 188.3 | 47.9 | 0.00 | 0.52 | 0 | 0.0 |
| `dynamic` | `pid` | 3/3 | 180.0 | 47.5 | 0.00 | 0.54 | 4 | 0.0 |
| `dynamic` | `ddqn` | 3/3 | 180.9 | 48.8 | 0.00 | 0.43 | 3 | 1.8 |
| `dynamic` | `ppo` | 3/3 | 178.2 | 51.8 | 0.00 | 0.50 | 8 | 1.9 |
| `emergency` | `pursuit` | 3/4 | 288.7 | 70.2 | 0.00 | 0.51 | 13 | 0.0 |
| `emergency` | `pid` | 3/4 | 272.9 | 72.6 | 0.00 | 0.52 | 10 | 0.0 |
| `emergency` | `ddqn` | 3/4 | 240.8 | 71.4 | 0.00 | 0.45 | 7 | 0.0 |
| `emergency` | `ppo` | 3/4 | 239.3 | 73.3 | 0.00 | 0.43 | 5 | 0.0 |
