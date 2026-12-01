<div align="center">

# 🤖 BEMO

### Autonomous Hospital Delivery Robot

**ROS 2 Jazzy · Gazebo Harmonic · Python · SLAM · A* · Dijkstra**

*A simulated hospital robot that maps its environment, navigates between departments, avoids obstacles, and prioritizes urgent deliveries.*

[Features](#-features) · [Getting Started](#-getting-started) · [Control Panels](#-web-control-panels) · [Terminal Commands](#run-from-the-terminal) · [Scenarios](#-scenarios) · [Fitness Function](#pso-fitness-function) · [Evaluation](#-testing--evaluation)

</div>

---

## 📖 Overview

Hospitals regularly transport medicine, samples, and equipment between departments. **BEMO** explores how an autonomous mobile robot could support those deliveries in a simulated hospital environment.

The project combines **SLAM-based mapping**, **occupancy-grid path planning**, **local motion control**, **dynamic obstacle detection**, and **priority-based delivery scheduling**.

## ✨ Features

| Component | Implementation |
|---|---|

| **Environment** | 24 × 14 m simulated hospital with departments, furniture, corridors, and docking point |
| **Robot** | Differential-drive mobile robot with 2D LiDAR and wheel odometry |
| **Mapping** | SLAM Toolbox, saved 5 cm occupancy grid |
| **Localization** | AMCL with a saved map |
| **Global planning** | Custom **A*** and **Dijkstra**, with four- and eight-directional options |
| **Local control** | **Pure Pursuit**, **PID**, and trained **Double DQN** / **PPO** RL policies |
| **Obstacle handling** | Live LiDAR detections, waiting, replanning, and recovery behaviour |
| **Deliveries** | Priority queue, emergency preemption, and task resumption |
| **Restricted access** | Authorization levels for ICU and Operating Theatre |
| **Multi-robot swarm** | 3× BEMO fleet with **Discrete PSO** allocation, `/fleet/*` comms, doorway reservations, and prioritized path-penalty planning |
| **Evaluation** | Offline benchmarks, Gazebo scenarios, event history, and CSV metrics |

## 🧱 Architecture

```mermaid
flowchart TD
    G[Gazebo: BEMO + hospital + people] -->|LiDAR / odometry| R[ROS 2]
    R --> S[SLAM Toolbox / Saved map + AMCL]
    U[Web control panel] -->|Tasks / speed / scenario| M[Delivery Manager]
    S --> P[Occupancy grid + access restrictions + inflation]
    M --> P
    P --> A[A* / Dijkstra global planner]
    A --> C[Pure Pursuit / PID controller]
    R --> O[Live obstacle detection + recovery]
    O --> C
    C -->|/cmd_vel| G
    M --> L[Metrics and event logs]
```

### Repository structure

```text
student_ws/
├── src/
│   ├── bemo_control/          # Robot URDF/Xacro, Gazebo world, saved maps, RL models (.npz/.pt)
│   ├── robot_workshop/        # Planning, controllers, RL policy, delivery & fleet nodes
│   └── hospital_obstacles/    # Simulated people and movement configurations
├── tools/
│   ├── control_panel.py       # Single-robot browser control panel (:8765)
│   ├── multi_control_panel.py # 3-robot fleet browser control panel (:8766)
│   ├── panel/index.html       # Single-robot browser UI
│   ├── train_rl.py            # Offline PyTorch trainer for Double DQN & PPO
│   ├── benchmark_rl.py        # 4-way controller benchmark (Pursuit vs PID vs DDQN vs PPO)
│   ├── offline_nav_check.py   # Route-planning benchmark
│   └── run_scenarios.py       # Offline scenario tests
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

## Run from the terminal

Run these commands from the workspace with the same setup as in [Build](#build). The ROS 2 launch files start Gazebo and the nodes for each run.

### Single robot

Start the **static** scenario with **A* + Pure Pursuit** and automatic demo tasks:

```bash
ros2 launch robot_workshop delivery_scenario.launch.py \
  scenario:=static algorithm:=astar controller:=pursuit auto_tasks:=true
```

> Change the algorithm to `dijkstra`, the controller to `pid`, `ddqn`, or `ppo`, or the scenario to `dynamic` or `emergency` as needed.

Set `auto_tasks:=false` if you want to send your own orders.

### Three-robot fleet

```bash
ros2 launch robot_workshop multi_delivery.launch.py \
  scenario:=dynamic algorithm:=astar controller:=ppo allocator:=pso
```
> Change the algorithm to `dijkstra`, the controller to `pid`, `ddqn`, or `ppo`, or the scenario to `dynamic` or `emergency` as needed.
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

Both **A***and **Dijkstra** use the same map and traversability constraints. A* uses a heuristic to guide search; Dijkstra searches by accumulated cost alone. Optional wall-proximity penalties can encourage paths with more clearance from doorframes. The path is then followed using **Pure Pursuit**, **PID**, or trained **Double DQN** / **PPO** RL policies.

The saved python map is stored at:

```text
src/bemo_control/maps/hospital_map.yaml
src/bemo_control/maps/hospital_map.pgm
```

To run mapping instead of saved-map navigation:

```bash
ros2 launch robot_workshop hospital_mapping.launch.py \
  obstacle_scenario:=static metrics_dir:=$PWD/slam_results
```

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
| **Emergency** | Evaluate urgent delivery scheduling and authorization |
| **Emergency reroute** | Control-panel demonstration of interruption while driving |

Run a scenario from the terminal:

```bash
# Static
ros2 launch robot_workshop delivery_scenario.launch.py scenario:=static algorithm:=astar controller:=pursuit auto_tasks:=true

# Dynamic
ros2 launch robot_workshop delivery_scenario.launch.py scenario:=dynamic algorithm:=dijkstra controller:=pursuit auto_tasks:=true

# Emergency
ros2 launch robot_workshop delivery_scenario.launch.py scenario:=emergency algorithm:=astar controller:=pursuit auto_tasks:=true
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

See [`_evaluate_assignment`](src/robot_workshop/robot_workshop/swarm_core.py#L253) for the implementation.

### Offline checks

Quick checks without Gazebo:

```bash
python3 tools/offline_nav_check.py
python3 tools/run_scenarios.py
```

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
- Reinforcement learning local controllers (**Double DQN** and **PPO**) are available via `controller:=ddqn|ppo`, trained offline against moving staff with `tools/train_rl.py`.

## 🛠️ Troubleshooting

| Problem | What to check |
| --- | --- |
| `arc_gazebo` not found | Source `~/arc_ws/install/setup.bash` **before** the student workspace |
| Gazebo opens, robot stays still | Map/AMCL status, delivery order, `/cmd_vel`, `/delivery_status` |
| Manager exits after emergency | CSV metric field mismatch in `write_metrics()` |
| `Velocity command timed out` | Check whether `delivery_manager` stopped or crashed |

## 📝 Project Notes

This repository is a **university robotics coursework project**. The human pickup/drop-off operation is simulated in software; BEMO does not physically manipulate medical supplies. The local development copy may include recent changes not present in the original v15 archive, especially wall-clearance penalties and CSV logging fixes.
