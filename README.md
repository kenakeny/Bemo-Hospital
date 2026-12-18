<div align="center">

# 🤖 BEMO

### Autonomous Hospital Delivery Robot

**ROS 2 Jazzy · Gazebo Harmonic · Python · SLAM · astar · Dijkstra**

*A simulated hospital robot that maps its environment, navigates between departments, avoids obstacles, and prioritizes urgent deliveries.*

[Demos](#-demos) · [Features](#-features) · [Getting Started](#-getting-started) · [Control Panels](#-web-control-panels) · [Terminal Commands](#run-from-the-terminal) · [Scenarios](#-scenarios) · [Fitness Function](#pso-fitness-function) · [Evaluation](#-testing--evaluation)

</div>

---

## 📖 Overview

We give BEMO a pickup, a destination and a priority. For example, it can collect medication at Pharmacy and take it to Ward. If an urgent ICU order comes in along the way, we can check which delivery it handles first and whether it resumes the interrupted one.

The main comparison is how the robot drives the same route with **Pure Pursuit**, **PID**, **Double DQN** and **PPO** (plus a Lab 9 style **hybrid** of pursuit and RL as an extra option). In the fleet version, we also decide which of three robots should take each order.

The [focused BEMO viva guide](docs/viva/FOCUSED_GUIDE.md) covers PPO, Double DQN, the safety shield, fleet coordination, cooperative A*, and C++17 SLAM. The [full study notes](docs/viva/README.md) include the demo commands and broader ROS and navigation concepts.

## 🎬 Demos

| 3× BEMO Fleet — Discrete PSO + PPO (Dynamic, 8× speed) | Single BEMO — 8-Connected A\* + PPO (Dynamic, 8× speed) |
| :---: | :---: |
| ![3-robot fleet running Discrete PSO and PPO in dynamic hospital](docs/media/fleet_pso_ppo_dynamic.gif) | ![Single BEMO running 8-connected A* and PPO in dynamic hospital](docs/media/ppo_dynamic.gif) |

## ✨ Features

| Component | Implementation |
|---|---|
| **Environment** | 24 × 14 m simulated hospital with departments, furniture, corridors, and docking point |
| **Robot** | Differential-drive mobile robot with 2D LiDAR and wheel odometry |
| **Mapping** | SLAM Toolbox, saved 5 cm occupancy grid |
| **Localization** | AMCL with a saved map |
| **Global planning** | Custom **8-connected A\* (`astar8`, default)**, 4-connected **astar** and **Dijkstra** |
| **Local control** | **Pure Pursuit**, **PID**, trained **Double DQN** / **PPO** RL policies, and `hybrid_ddqn` / `hybrid_ppo` (pursuit drives, RL gets you unstuck) |
| **Obstacle handling** | Live LiDAR detections, waiting, replanning, and recovery behaviour |
| **Deliveries** | Priority queue, emergency preemption, and task resumption |
| **Restricted access** | Authorization levels for ICU and Operating Theatre |
| **Multi-robot swarm** | 3× BEMO fleet with **Discrete PSO** allocation, `/fleet/*` comms, doorway reservations, and prioritized path-penalty planning |
| **Evaluation** | Live Gazebo Harmonic scenarios, event history, and CSV metrics |

## 🧱 Architecture

```mermaid
flowchart TD
    G[Gazebo: BEMO + hospital + people] -->|LiDAR / odometry| R[ROS 2]
    R --> S[SLAM Toolbox / Saved map + AMCL]
    U[Web control panel] -->|Tasks / speed / scenario| M[Delivery Manager]
    S --> P[Occupancy grid + access restrictions + inflation]
    M --> P
    P --> A[astar / Dijkstra global planner]
    A --> C[Pure Pursuit / PID / DDQN / PPO controller]
    R --> O[Live obstacle detection + recovery]
    O --> C
    C -->|/cmd_vel| G
    M --> L[Metrics and event logs]
```

### Repository structure

```text
student_ws/
├── src/
│   ├── bemo_control/          # Robot URDF/Xacro, Gazebo world, saved maps, RL models (.npz), C++17 SLAM
│   ├── robot_workshop/        # Planners, controllers, RL inference, delivery & 3-robot fleet nodes
│   └── hospital_obstacles/    # Scripted hospital staff, patients & visitors
├── tools/
│   ├── control_panel.py       # Single-robot browser panel (:8765)
│   ├── multi_control_panel.py # 3-robot fleet browser panel (:8766)
│   ├── panel/index.html       # Single-robot browser UI
│   ├── train_rl.py            # PyTorch trainer for Double DQN & PPO
│   ├── gazebo_benchmark.py    # Timed live Gazebo benchmark suite
│   ├── prepare_video.py       # 5-config Gazebo comparison runner
│   └── record_cpp_slam.py     # Live Gazebo SLAM + CPU/RAM logger
└── results/                   # Live Gazebo, SLAM, RL & swarm benchmarks (see results/INDEX.md)
```

## 🚀 Getting Started

### Prerequisites

- **Ubuntu 24.04** (WSL2 + WSLg also works for a Windows setup)
- **ROS 2 Jazzy**
- **Gazebo Harmonic** and ROS/Gazebo bridge packages
- Python 3, `colcon`, project Python dependencies (including NumPy and SciPy)
- The separate **ARC workspace**, including `arc_gazebo`, built at `~/arc_ws`

### Build

Run in an Ubuntu/WSL terminal. Change the project path if yours differs.

```bash
source /opt/ros/jazzy/setup.bash
source ~/arc_ws/install/setup.bash
cd ~/student_ws

colcon build --symlink-install
source install/local_setup.bash
```

Check that both workspaces are available:

```bash
ros2 pkg prefix arc_gazebo
ros2 pkg prefix robot_workshop
```

## 🖥️ Web Control Panels

Use the same sourced Ubuntu/WSL terminal from the build step. Pick the panel for the run you want.

| Run | Command | Open in your browser |
| --- | --- | --- |
| Single BEMO | `python3 tools/control_panel.py` | [localhost:8765](http://localhost:8765) |
| Three BEMOs | `python3 tools/multi_control_panel.py` | [localhost:8766](http://localhost:8766) |

1. Pick a scenario, planner and controller. On the fleet panel, also pick **Discrete PSO** or **Priority + Dist**.
2. Click **Launch Gazebo** for one robot or **Launch Gazebo Fleet** for three.
3. Submit a delivery with **Send BEMO**, or use **Queue the scenario's demo deliveries** on the single-robot panel and **Queue 6-Task Concurrent Batch** on the fleet panel. Both panels start with an empty delivery queue.

To compare planners on the same layout, use **Same layout** and keep the **Layout #** fixed on the single-robot panel.

![Web control panel driving BEMO in Gazebo during an emergency reroute (6x speed)](docs/media/web_control_panel.gif)

*Live Gazebo simulation controlled from the single-robot browser panel (`:8765`), 6× speed.*

## Run from the terminal

Run these commands from the workspace with the same setup as in [Build](#build). The ROS 2 launch files start Gazebo and the nodes for each run.

### Single robot

Start the **static** scenario with **8-connected A\* + Pure Pursuit** and automatic demo tasks:

```bash
ros2 launch robot_workshop delivery_scenario.launch.py \
  scenario:=static algorithm:=astar8 controller:=pursuit auto_tasks:=true
```

> Change the algorithm to `astar` (4-connected) or `dijkstra`, the controller to `pid`, `ddqn`, `ppo`, `hybrid_ddqn` or `hybrid_ppo`, or the scenario to `dynamic` or `emergency` as needed.

Set `auto_tasks:=false` if you want to send your own orders.

### Three-robot fleet

```bash
ros2 launch robot_workshop multi_delivery.launch.py \
  scenario:=dynamic algorithm:=astar8 controller:=ppo allocator:=pso
```
The fleet waits for orders. Use `allocator:=priority_distance` to run the priority and distance baseline.

### Send an order

Open a second Ubuntu/WSL terminal, repeat the sourcing commands from [Build](#build), and send a task. The same command works for the single robot and the fleet.

```bash
ros2 run robot_workshop submit_task \
  --id routine-1 --pickup Pharmacy --destination Ward \
  --payload medication --priority 2 --authorization 1

# Single robot
ros2 topic echo /delivery_status

# Fleet
ros2 topic echo /fleet/assignments
```

Use a new `--id` for each order. Stop the current launch with `Ctrl+C` before starting another.

### Spawn BEMO in Gazebo

For a check of the hospital world and robot spawn without the delivery stack, run

```bash
ros2 launch bemo_control spawn.launch.py obstacle_scenario:=static
```

## 🧭 Navigation

BEMO builds an occupancy grid using **SLAM Toolbox** and can later navigate using a saved map and **AMCL**. The planner inflates occupied cells to account for robot clearance and restricts access to protected departments.

Both **A\*** and **Dijkstra** plan on the same inflated hospital map with restricted rooms hard-blocked. `astar8` (8-connected A\*, `path_tools.search8`) is the default because diagonal steps cut sharp doorway zig-zags and shorten routes across the 24×14 m layout (see [`results/gazebo/GAZEBO_BENCHMARK.md`](results/gazebo/GAZEBO_BENCHMARK.md)). In 3-robot fleet mode, each robot stamps a soft distance-decayed cost along higher-priority peers' remaining paths before planning and reserves shared doorways on `/fleet/reservations`. Routes are tracked by **Pure Pursuit**, **PID**, **Double DQN**, **PPO**, or the hybrid controllers.

The YAML file describes the saved map. The PGM file contains the grid itself.

```text
src/bemo_control/maps/hospital_map.yaml
src/bemo_control/maps/hospital_map.pgm
```

To run mapping instead of saved-map navigation:

```bash
ros2 launch robot_workshop hospital_mapping.launch.py \
  obstacle_scenario:=static metrics_dir:=$PWD/slam_results
```

## 🧠 Reinforcement Learning Controller

The local controller can be a trained **Double DQN** (`controller:=ddqn`) or **PPO** (`controller:=ppo`) policy. The planner gives BEMO a route. The policy uses LiDAR and a point ahead on that route to choose how fast to move and which way to turn.

| Part | File |
| --- | --- |
| Training environment `HospitalRLEnv` (saved map, walking staff, pre-planned 4-connected astar routes; the policies validate equally well on the default `astar8` routes) | [`tools/rl_env.py`](tools/rl_env.py) |
| Observation builder, action menus, NumPy inference `RLPolicyController` (reads `obs_dim` from `w0`) | [`rl_policy.py`](src/robot_workshop/robot_workshop/rl_policy.py) |
| RL branch of `Navigator.step` (lookahead, 10 Hz query, stall fallback) | [`hospital_nav_core.py`](src/robot_workshop/robot_workshop/hospital_nav_core.py) |
| Trainers / shipped weights | `tools/train_24sector.py`, `tools/train_rl.py` / `src/bemo_control/models/bemo_{ddqn,ppo}.npz` |

**Observation** (`build_observation`): N front-LiDAR sector minimums over ±2.0 rad and 2 rear sector minimums over ±1.5 rad (each divided by 4 m), distance to the lookahead target (capped at 2 m, normalised), sin and cos of the heading error to it, and the previous linear command divided by the max speed. The shipped DDQN uses N = 24 (30 values), the shipped PPO N = 12 (18 values).

**Actions**: DDQN picks one of 8 discrete actions (`DDQN_ACTIONS`): straight, gentle left/right (0.85·v, ±0.5 rad/s), sharp left/right (0.35·v, ±1.3 rad/s), pivot left/right (±1.2 rad/s) and a −0.25 m/s reverse that is only executed when the rear 0.5 m is clear. PPO outputs two continuous values squashed by `ppo_action_to_vw`: tanh mapped onto v ∈ [−0.25, v_max] (no reverse if the rear is blocked) and w = 1.5·tanh.

**Reward** per 0.1 s step (`HospitalRLEnv.step`): `3.0 × progress along the route − 0.01 − 0.005·|w|`, minus `0.40 × (0.48 − clearance)` when clearance < 0.48 m, minus 10 inside a restricted zone. A collision (clearance < 0.31 m footprint radius) gives −60 and terminates; reaching within 0.18 m of the route end gives +60 and terminates; after 450 steps the episode is *truncated* (timeout, not terminal, so PPO bootstraps the value).

**Training**: DDQN is Double DQN (online net selects the next action, target net scores it) with Huber loss and soft target updates (τ = 0.005), 2×128 ReLU, 1000 episodes, ε 1.0 → 0.05. PPO uses the clipped surrogate with GAE, 2×64 tanh, 400 000 steps. Every episode randomises the scenario (static 20 % / dynamic 45 % / high-traffic 35 %), the route between 5 rooms, the start point, the yaw (full ±π on half of the resets) and the LiDAR noise (σ ∈ [0.005, 0.04] m). `train_24sector.py` validates every 100 episodes (PPO: every 15 updates) on the 30 fixed `VAL_OPT_SEEDS` from `tools/optuna_tune_rl.py`, keeps the best checkpoint and reports it on the unseen `VAL_HOLD_SEEDS`. `tools/train_rl.py` trains the 12-sector variants and keeps the best rolling training score instead. Both shipped models were trained at the test speed (0.35 m/s) by one script, which runs 2 DDQN seeds (24 sectors) and 3 PPO seeds (12 sectors, Optuna-tuned 2×64) in parallel; the shipped ones (DDQN seed 7, PPO seed 42) were picked on validation:

```bash
python results/rl/experiments/retrain_035/train_shipped.py    # retrains only the two shipped models and checks them against src/bemo_control/models/
python results/rl/experiments/retrain_035/train_all.py        # the full seed sweep, ~15 min on CPU -> results/rl/experiments/retrain_035/<algo>_s<seed>/
python results/rl/experiments/retrain_035/plot_curves.py      # training curves from the per-episode logs
```

Training is deterministic. `train_shipped.py` reruns DDQN seed 7 and PPO seed 42 with the exact settings the shipped models used and prints MATCH if the md5 is the same as `bemo_ddqn.npz` / `bemo_ppo.npz` (it is, for both). It writes to `retrain_035/shipped_repro/` and never touches the shipped files. Each run logs every episode (`*_episodes.csv`: step, return, outcome) and every validation check (`*_val.csv`):

![RL training curves](results/rl/rl_training_curves_035.png)

The validation dots in the plot use the training LiDAR noise; the success / collision figures quoted below are on noise-free LiDAR.

**Training-to-Gazebo alignment:** the training env and live `delivery_manager` / `fleet_node` share the same RL lookahead (`RL_LOOKAHEAD = 0.60 m`), 10 Hz policy rate (the 20 Hz `Navigator` holds each RL action for 2 ticks), cruise speed (`RL_MAX_SPEED = 0.35 m/s`), and slew-rate limiter (`motion.slew`: 0.7 m/s² accel, 2.0 m/s² braking, 3.5 rad/s² turn).

**Safety layer (outside the policy, not inside it):** raw RL policies aren't collision-free on their own—on 30 held-out validation episodes in the training env, shipped DDQN reaches the goal 77–80% of the time (13–17% collisions) and shipped PPO 80% / 13%. In Gazebo, a deterministic shield wraps every RL command: `Navigator.step` stops forward motion below `stop_distance` and slows below `slow_distance`, `wall_guard` blocks forward arcs that would clip a mapped wall, rear LiDAR gates reverse (`> 0.50 m`), and if path progress stalls for `4 s`, Pure Pursuit takes over for `3 s`. Setting `BEMO_RL_SHIELD=0` disables the wall guard and stall fallback for ablations. Live Gazebo outcomes, sim times, and distances are in [`results/gazebo/GAZEBO_BENCHMARK.md`](results/gazebo/GAZEBO_BENCHMARK.md).

**Hybrid option (`hybrid_ddqn` / `hybrid_ppo`)**: Pure pursuit drives open corridors, and the RL policy takes over for 3 s when BEMO moved less than 0.12 m in 2 s *and* something is under 0.55 m in front (max 12 takeovers per route).

```bash
ros2 launch robot_workshop delivery_scenario.launch.py scenario:=static algorithm:=astar8 controller:=ddqn auto_tasks:=true
ros2 launch robot_workshop delivery_scenario.launch.py scenario:=dynamic algorithm:=astar8 controller:=ppo auto_tasks:=true
```

Live Gazebo results: [`results/gazebo/GAZEBO_BENCHMARK.md`](results/gazebo/GAZEBO_BENCHMARK.md) and [`results/gazebo/video_comparison/VIDEO_COMPARISON.md`](results/gazebo/video_comparison/VIDEO_COMPARISON.md) (see [`results/INDEX.md`](results/INDEX.md) for all subsystem benchmarks).

## 🚑 Delivery Management

Tasks are sent as JSON to `/delivery_tasks`, for example:

```json
{
  "id": "routine-1",
  "pickup": "Pharmacy",
  "destination": "Ward",
  "payload": "medication",
  "priority": 2,
  "authorization": 1
}
```

Higher priority numbers represent more urgent deliveries. A priority-5 emergency can interrupt an active routine delivery; the interrupted task is queued to resume after the emergency. The **ICU requires authorization level 2** and the **Operating Theatre requires level 3**. Higher priority does not override access restrictions.

## 🧪 Scenarios

| Scenario | Purpose |
| --- | --- |
| **Static** | Baseline navigation without moving people |
| **Dynamic** | Detect and react to scripted moving people |
| **Emergency** | Dynamic people + urgent ICU order mid-route: preempt and reroute to ICU, then resume the routine task (`corridor_blocker:=true` optional) |
| **Emergency reroute** | Control-panel demonstration of interruption while driving |

Run a scenario from the terminal:

```bash
# Static
ros2 launch robot_workshop delivery_scenario.launch.py scenario:=static algorithm:=astar8 controller:=pursuit auto_tasks:=true

# Dynamic
ros2 launch robot_workshop delivery_scenario.launch.py scenario:=dynamic algorithm:=astar8 controller:=pursuit auto_tasks:=true

# Emergency
ros2 launch robot_workshop delivery_scenario.launch.py scenario:=emergency algorithm:=astar8 controller:=pursuit auto_tasks:=true
```

Stop one scenario before launching another (`Ctrl+C`).

## 📊 Testing & Evaluation

### PSO fitness function

Discrete PSO tries different ways to split the pending deliveries between the three robots. It estimates when each delivery will finish and keeps the assignment with the lowest score.

```text
fitness = max(robot_finish_times)
        + 0.15 × sum(robot_finish_times)
        + 2.5 × sum(urgent_task_finish_times)
```

- `robot_finish_times` are the estimated seconds from now until each robot finishes its assigned work. The estimate starts with any remaining work and adds travel and pickup/drop-off time. Each robot's assigned tasks are scored in descending priority, with ties kept in input order.
- `urgent_task_finish_times` are the estimated completion times for tasks with priority 5 or higher.

The first term measures when the last robot finishes. The second accounts for the total across the fleet. The last term makes an emergency that finishes late cost more, even if the last robot finishes at the same time. These times are estimates from the allocator. Gazebo run times are recorded separately in the metrics.

See [`_evaluate_assignment`](src/robot_workshop/robot_workshop/swarm_core.py#L257) for the implementation.

### C++17 SLAM bonus (`bemo_slam_node`)

Instead of relying only on `slam_toolbox`, we also wrote a standalone C++17 correlative scan-matching + log-odds Bresenham mapper (`src/bemo_control/cpp_slam/`) with a 1-to-1 Python reference (`py_slam.py`) so we could verify numerical parity and measure the real C++ vs Python gap.

```bash
python3 tools/record_cpp_slam.py --slam cpp        # live Gazebo + RViz tour with bemo_slam_node
python3 tools/record_cpp_slam.py --slam og         # same tour with slam_toolbox for comparison
```

- **Live Gazebo ([`CPP_SLAM_LIVE_METRICS.md`](results/slam/CPP_SLAM_LIVE_METRICS.md) vs [`OG_SLAM_LIVE_METRICS.md`](results/slam/OG_SLAM_LIVE_METRICS.md)):** On the same `auto_map_tour.py` run, `bemo_slam_node` held a flat `33.2 MB` RSS (`10.98%` median CPU) compared to `slam_toolbox` at `55.6 MB` mean / `66.1 MB` peak RSS (`11.98%` median CPU). We report median CPU here because WSL2 `/proc` jiffy counters logged a few single-tick clock-jump spikes in both runs; those numbers are from one tour per backend, not a multi-seed average.

![Live C++17 SLAM mapping in Gazebo and RViz (20x speed)](docs/media/slam_live_mapping.gif)

*Autonomous `auto_map_tour.py` run building the 5 cm occupancy grid live in Gazebo + RViz (20× speed).*

### Unit tests

```bash
cd src/robot_workshop
python3 -m pytest test -q --ignore=test/test_flake8.py --ignore=test/test_pep257.py --ignore=test/test_copyright.py
```

The three ignored files are the ament linters, they need a full colcon setup. The rest (planner, task queue, scenarios, RL, hybrid switching, swarm) run in a few seconds.

### Logs

| Location | Contents |
| --- | --- |
| `task_metrics.csv` | Per-task performance metrics |
| `~/.ros/log/` | ROS 2 launch and node output |
| `slam_results/` | Mapping evaluation files |

## ⚠️ Known Limitations

- Human agents follow scripted routes and may walk into a stationary BEMO rather than yielding.
- A planned collision-free route does not guarantee collision-free execution, especially near doorways.
- Full Gazebo runs may differ because of localization, control timing, and physics, even when the search algorithm is deterministic.
- The RL controllers (`controller:=ddqn|ppo`) are not collision-free on their own; the safety layer described in [Reinforcement Learning Controller](#-reinforcement-learning-controller) helps the robot stop, replan or recover. Both shipped models were trained at 0.35 m/s by `results/rl/experiments/retrain_035/train_all.py` (which uses `tools/train_24sector.py`); `train_shipped.py` reproduces just those two.
- A training episode is capped at 450 steps of 0.1 s, so at 0.35 m/s the policy can cover about 15.75 m at most. Legs longer than ~13 m (once you count turning) basically can't be finished in training, so the policies saw fewer long corridor runs than the hospital actually has.

## 🛠️ Troubleshooting

| Problem | What to check |
| --- | --- |
| `arc_gazebo` not found | Source `~/arc_ws/install/setup.bash` **before** the student workspace |
| Gazebo opens, robot stays still | Map/AMCL status, delivery order, `/cmd_vel`, `/delivery_status` |
| Manager exits after emergency | CSV metric field mismatch in `write_metrics()` |
| `Velocity command timed out` | Check whether `delivery_manager` stopped or crashed |

## 📝 Project Notes

This repository is a **university robotics coursework project**. Pickup and drop-off are simulated. When BEMO reaches the pickup point, the delivery manager records the pickup and changes the target to the destination.
