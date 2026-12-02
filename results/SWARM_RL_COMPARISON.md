# 3-Robot Swarm RL Benchmark (`3× BEMO` + PSO + Doorway Reservations)

Evaluated across the 3 real concurrent hospital scenarios (`concurrent_static`, `concurrent_dynamic`, `concurrent_emergency`) using active promoted models (`bemo_ppo.npz` = Optuna 12-sector `2×64`, `bemo_ddqn.npz` = 24-sector 8-act `2×128`) at `0.35 m/s`.

| Scenario | Controller (3× BEMO) | Completed / Failed / Rej | Makespan (s) | Throughput (/min) | Min Peer Clear (m) | Peer Col (s) | Wall/Person Col (s) | Zone Viol (s) | Yields |
|---|---|---:|---:|---:|---:|---:|---:|---:|---:|
| `concurrent_static` | `pursuit` | 6 / 0 / 0 | **265.5** | 1.36 | 0.26 | 0.00 | 0.00 | 0.00 | 353 |
| `concurrent_static` | `pid` | 6 / 0 / 0 | **164.9** | 2.18 | 0.16 | 0.00 | 0.00 | 0.00 | 435 |
| `concurrent_static` | `ddqn` | 6 / 0 / 0 | **1045.6** | 0.34 | 0.1 | 0.00 | 0.00 | 0.00 | 416 |
| `concurrent_static` | `ppo` | 6 / 0 / 0 | **1035.8** | 0.35 | 0.1 | 0.00 | 0.00 | 0.00 | 394 |
| `concurrent_dynamic` | `pursuit` | 6 / 0 / 0 | **1010.6** | 0.36 | 0.1 | 0.00 | 0.00 | 0.00 | 1149 |
| `concurrent_dynamic` | `pid` | 6 / 0 / 0 | **186.4** | 1.93 | 0.31 | 0.00 | 0.00 | 0.00 | 701 |
| `concurrent_dynamic` | `ddqn` | 6 / 0 / 0 | **245.5** | 1.47 | 0.1 | 0.00 | 10.00 | 0.00 | 1577 |
| `concurrent_dynamic` | `ppo` | 6 / 0 / 0 | **187.1** | 1.92 | 0.46 | 0.00 | 0.00 | 0.00 | 608 |
| `concurrent_emergency` | `pursuit` | 7 / 0 / 1 | **267.6** | 1.57 | 0.27 | 0.00 | 0.00 | 0.00 | 623 |
| `concurrent_emergency` | `pid` | 7 / 0 / 1 | **124.3** | 3.38 | 0.22 | 0.00 | 0.00 | 0.00 | 369 |
| `concurrent_emergency` | `ddqn` | 7 / 0 / 1 | **132.7** | 3.17 | 0.22 | 0.00 | 0.00 | 0.00 | 398 |
| `concurrent_emergency` | `ppo` | 6 / 1 / 1 | **1074.3** | 0.34 | 0.1 | 0.00 | 0.00 | 0.00 | 158 |

Total wall-clock time: `384.5s`. Raw CSV: `results/swarm_rl_comparison.csv`.
