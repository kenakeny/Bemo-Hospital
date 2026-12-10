# Live OG SLAM (`slam_toolbox`) Runtime Performance Metrics

Sampled at 1 Hz from `/proc` during live Gazebo Harmonic + RViz2 mapping (`364` samples over `383.1 s`).

| Metric | Mean | Peak (Max) | Min |
|---|---:|---:|---:|
| `slam_toolbox` CPU (%) | **46.10%** | 11000.00% | 1.00% |
| `slam_toolbox` RAM (RSS, MB) | **55.6 MB** | 66.1 MB | 35.1 MB |
| Total System CPU (%) | 44.2% | 52.8% | 30.0% |

Raw time series: `results/og_slam_live_metrics.csv` (map coverage/trajectory logs in `slam_results/`).
