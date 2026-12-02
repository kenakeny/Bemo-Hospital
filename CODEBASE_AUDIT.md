# BEMO coursework audit

**8.5/10 for the required RL project.** Both learned policies now have successful single-robot Gazebo runs with the same planner and scenarios as the classical baselines. The main remaining RL issue is emergency PPO reliability and the quality of its distance measurement. The optional mapping work deserves a separate assessment because its language and measurement requirements are explicit.

## The good

- The current Gazebo report records 3/3 static and 3/3 dynamic deliveries for both DDQN and PPO. DDQN also completed all three authorized emergency orders and denied X1. This is stronger evidence than the earlier offline-only comparison. [Live results](results/GAZEBO_BENCHMARK.md)
- The single-robot benchmark now checks terminal outcomes by task ID. A queue containing three rows can no longer pass merely because one delivery finished. Experimental training also requires an explicit promotion flag to write active weights. [Benchmark](tools/gazebo_benchmark.py) · [Trainer](tools/train_rl.py)
- The bonus mapper has a real log-odds grid, Bresenham updates, and correlative scan matching. Its benchmark feeds both implementations the same synthetic trace. On this trace the saved report gives the same grid and pose RMSE for both, with pose RMSE dropping from 1.302 m for raw odometry to 0.584 m after matching. [Engine](src/bemo_control/cpp_slam/bemo_slam.cpp) · [Mapping results](results/CPP_SLAM_BENCHMARK.md)

## The bad

- **The bonus benchmark lacks CPU utilization and peak RAM.** It records runtime, latency, throughput, accuracy, and speedup. For the two missing rubric metrics, run each implementation in its own process on the same saved trace and measure process CPU time versus elapsed time and peak resident memory. [Benchmark driver](tools/benchmark_c_slam.py) · [Published table](results/CPP_SLAM_BENCHMARK.md)
- **Map agreement and map quality answer different questions.** Python and C++ agree on this trace, but obstacle F1 against the reference is 0.2897. The reported 87.87% cell accuracy scores only cells marked known by the mapper. Present explored area and obstacle F1 alongside accuracy when discussing how well obstacles were recovered. [Accuracy calculation](tools/benchmark_c_slam.py#L187)
- **One offline CLI hides the required controllers.** The underlying scenario runner supports RL and the benchmark uses it, but the public controller argument in the scenario script accepts only pursuit and PID. Add DDQN and PPO there for a consistent interface. [CLI](tools/run_scenarios.py#L353)

## The ugly

1. **The mapping core is C++17; the supplied rubric says pure C.** The build selects CXX, the library source is C++, and the engine itself uses C++ classes, exceptions and standard-library containers. A C-compatible interface allows Python to call it but does not change the implementation language. If the instructor accepts C++, the implementation can stand. If the rubric is literal, move the grid, ray-caster and matcher into a C library; the ROS wrapper can still call it. Resolve this before spending time on further optimization. [Build definition](src/bemo_control/CMakeLists.txt) · [Core implementation](src/bemo_control/cpp_slam/bemo_slam.cpp)
2. **Emergency PPO has a live timeout and an implausible distance.** The saved row shows 1/3 deliveries and 2,666 m. The mission controller accumulates displacement between successive input poses. A localization jump would count as travel, although the row alone cannot establish why it happened. Compare odometry and localization around the first large displacement before using this number or changing PPO. The reported simulation duration for an incomplete run is also based on the latest task end time, so it can omit the remaining wait. [Mission distance](src/robot_workshop/robot_workshop/scenario_core.py#L740) · [Gazebo metric reader](tools/gazebo_benchmark.py) · [Run results](results/GAZEBO_BENCHMARK.md)

**Scope.** Source and saved-results audit of the current working tree, emphasizing changed RL benchmarking and mapping since the previous review. Live benchmark files had local edits. No training, Gazebo run, or benchmark was repeated for this audit. The score excludes optional fleet performance and the C bonus.
