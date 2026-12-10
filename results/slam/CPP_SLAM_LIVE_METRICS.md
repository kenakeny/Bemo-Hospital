# Live C++17 SLAM (`bemo_slam_node`) Runtime Performance Metrics

Sampled at 1 Hz from `/proc` during live Gazebo Harmonic + RViz2 mapping (`355` samples over `372.4 s`).

| Metric | Mean | Peak (Max) | Min |
|---|---:|---:|---:|
| `bemo_slam_node` CPU (%) | **116.22%** | 12000.00% | 0.00% |
| `bemo_slam_node` RAM (RSS, MB) | **33.2 MB** | 33.2 MB | 31.8 MB |
| Total System CPU (%) | 44.4% | 52.7% | 31.1% |

Raw time series: `results/cpp_slam_live_metrics.csv` (map coverage/trajectory logs in `slam_results/`).
