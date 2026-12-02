# Bonus: Pure C11 vs Python Environment Mapping & SLAM Benchmark

> **Testbed:** Full hospital exploration tour (`Dock → Pharmacy → Ward → Laboratory → Reception → Emergency → Dock`), `180` scans × `180` rays over `478×278` grid (`0.05 m/cell`), with synthetic odometry drift + 1 cm LiDAR noise. Both implementations execute the exact same log-odds Bresenham raycaster, 2-stage coarse-to-fine correlative scan matcher, `int8` OccupancyGrid export, despeckle, and 7-cell obstacle inflation.

## 1. Performance Comparison

| Implementation | Total (ms) | Scan Match (ms) | Raycast Map (ms) | Post-Process (ms) | ms / Scan | Throughput (Hz) | Speedup vs Python |
|---|---:|---:|---:|---:|---:|---:|---:|
| `Python (PySlam)` | 89061.24 | 83111.96 | 5657.47 | 281.55 | 494.785 | 2.0 | **1.0×** |
| `C11 (ctypes)` | 223.40 | 186.22 | 9.54 | 9.08 | 1.241 | 805.7 | **398.7×** |
| `Pure C11 (standalone CLI)` | 140.36 | 128.88 | 6.90 | 4.51 | 0.780 | 1282.4 | **634.5×** |

## 2. Localization & Mapping Accuracy (vs Ground-Truth `hospital_map.yaml`)

| Method | Position RMSE (m) | Heading RMSE (°) | Explored Area (m²) | Cell Accuracy (%) | Obstacle F1 |
|---|---:|---:|---:|---:|---:|
| `Raw Odometry (no SLAM)` | 1.3021 | 16.68 | — | — | — |
| `Python (PySlam)` | 0.5842 | 8.81 | 167.59 | 87.87% | 0.2897 |
| `C11 (bemo_slam)` | 0.5842 | 8.81 | 167.59 | 87.87% | 0.2897 |

## 3. Numerical Parity (C11 vs Python)

- **Exact OccupancyGrid cell agreement:** `100.00%`
- **Max trajectory divergence across all 180 poses:** `0.00 cm` (float32 vs float64 rounding in tie-breaking)
- **Odometry drift reduction:** Position RMSE dropped from `1.302 m` (raw odometry) to `0.584 m` (`55.1%` reduction).

![C11 vs Python Mapping & SLAM Comparison](c_slam_comparison.png)
