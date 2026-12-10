# Bonus: Pure C++17 vs Python Environment Mapping & SLAM Benchmark

> **Testbed:** Full hospital exploration tour (`Dock → Pharmacy → Ward → Laboratory → Reception → Emergency → Dock`), `180` scans × `180` rays over `478×278` grid (`0.05 m/cell`), with synthetic odometry drift + 1 cm LiDAR noise. Both implementations execute the exact same log-odds Bresenham raycaster, 2-stage coarse-to-fine correlative scan matcher, `int8` OccupancyGrid export, despeckle, and 7-cell obstacle inflation.

## 1. Performance Comparison

| Implementation | Total (ms) | Scan Match (ms) | Raycast Map (ms) | Post-Process (ms) | ms / Scan | Throughput (Hz) | Speedup vs Python |
|---|---:|---:|---:|---:|---:|---:|---:|
| `Python (PySlam)` | 44529.43 | 41524.13 | 2832.47 | 167.23 | 247.386 | 4.0 | **1.0×** |
| `C++17 (ctypes)` | 205.45 | 178.08 | 6.32 | 6.03 | 1.141 | 876.1 | **216.7×** |
| `Pure C++17 (standalone CLI)` | 190.00 | 177.23 | 6.11 | 6.55 | 1.056 | 947.4 | **234.4×** |

## 2. Localization & Mapping Accuracy (vs Ground-Truth `hospital_map.yaml`)

| Method | Position RMSE (m) | Heading RMSE (°) | Explored Area (m²) | Cell Accuracy (%) | Obstacle F1 |
|---|---:|---:|---:|---:|---:|
| `Raw Odometry (no SLAM)` | 1.3021 | 16.68 | — | — | — |
| `Python (PySlam)` | 0.5842 | 8.81 | 167.59 | 87.87% | 0.2897 |
| `C++17 (ctypes)` | 0.5842 | 8.81 | 167.59 | 87.87% | 0.2897 |

## 3. Numerical Parity (C++17 vs Python)

- **Exact OccupancyGrid cell agreement:** `100.00%`
- **Max trajectory divergence across all 180 poses:** `0.00 cm` (float32 vs float64 rounding in tie-breaking)
- **Odometry drift reduction:** Position RMSE dropped from `1.302 m` (raw odometry) to `0.584 m` (`55.1%` reduction).

![C++17 vs Python Mapping & SLAM Comparison](cpp_slam_comparison.png)
