<div align="center">

# 🤖 BEMO

### Autonomous Hospital Delivery Robot

**ROS 2 Jazzy · Gazebo Harmonic · Python · SLAM · A* · Dijkstra**

*A simulated hospital robot that maps its environment, navigates between departments, avoids obstacles, and prioritizes urgent deliveries.*

[Features](#-features) · [Getting Started](#-getting-started) · [Control Panel](#-web-control-panel) · [Scenarios](#-scenarios) · [Evaluation](#-testing--evaluation)

</div>

---

## 📖 Overview

Hospitals regularly transport medicine, samples, and equipment between departments. **BEMO** explores how an autonomous mobile robot could support those deliveries in a simulated hospital environment.

The project combines **SLAM-based mapping**, **occupancy-grid path planning**, **local motion control**, **dynamic obstacle detection**, and **priority-based delivery scheduling**. All robot motion takes place in **Gazebo**. A browser-based control panel sends commands to ROS 2 but does not simulate navigation itself.

> **Scope:** Educational simulation, not a real-world hospital deployment or a certified collision-avoidance system.

## ✨ Features

| Component | Implementation |
|---|---|
| **Environment** | 24 × 14 m simulated hospital with departments, furniture, corridors, and docking point |
| **Robot** | Differential-drive mobile robot with 2D LiDAR and wheel odometry |
| **Mapping** | SLAM Toolbox, saved 5 cm occupancy grid |
| **Localization** | AMCL with a saved map |
| **Global planning** | Custom **A*** and **Dijkstra**, with four- and eight-directional options |
| **Local control** | **Pure Pursuit** and **PID** controllers |
| **Obstacle handling** | Live LiDAR detections, waiting, replanning, and recovery behaviour |
| **Deliveries** | Priority queue, emergency preemption, and task resumption |
| **Restricted access** | Authorization levels for ICU and Operating Theatre |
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
│   ├── bemo_control/          # Robot URDF/Xacro, Gazebo world, saved maps
│   ├── robot_workshop/        # Planning, controllers, delivery manager, scenarios
│   └── hospital_obstacles/    # Simulated people and movement configurations
├── tools/
│   ├── control_panel.py      # Browser control panel backend
│   ├── panel/index.html      # Browser UI
│   ├── offline_nav_check.py  # Route-planning benchmark
│   └── run_scenarios.py      # Offline scenario tests
└── RUNBOOK.md                # Detailed operational instructions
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

### Launch Gazebo

Start the **static** scenario with **A* + Pure Pursuit** and automatic demo tasks:

```bash
ros2 launch robot_workshop delivery_scenario.launch.py \
  scenario:=static algorithm:=astar controller:=pursuit auto_tasks:=true
```

Change the algorithm to `dijkstra`, the controller to `pid`, or the scenario to `dynamic` or `emergency` as needed.

## 🖥️ Web Control Panel

The easiest way to operate BEMO is through the local control panel.

```bash
source /opt/ros/jazzy/setup.bash
source ~/arc_ws/install/setup.bash
cd /mnt/c/Users/user/ros/student_ws
source install/local_setup.bash
python3 tools/control_panel.py
```

Open **http://localhost:8765** in your browser.

The panel lets you select the scenario, planner, controller, speed, number and seed of random static obstacles, and submit deliveries. It also displays the active task, task queue, metrics, and recent events.

> **Important:** The panel launches Gazebo with `auto_tasks:=false`. Click **Demonstrate Scenario** or submit your own order to start the robot moving. Use a fixed obstacle seed when comparing planners.

## 🧭 Navigation

BEMO builds an occupancy grid using **SLAM Toolbox** and can later navigate using a saved map and **AMCL**. The planner inflates occupied cells to account for robot clearance and restricts access to protected departments.

Both **A*** and **Dijkstra** use the same map and traversability constraints. A* uses a heuristic to guide search; Dijkstra searches by accumulated cost alone. Optional wall-proximity penalties can encourage paths with more clearance from doorframes. The path is then followed using **Pure Pursuit** or **PID**.

The saved map is stored at:

```text
src/bemo_control/maps/hospital_map.yaml
src/bemo_control/maps/hospital_map.pgm
```

To run mapping instead of saved-map navigation:

```bash
ros2 launch robot_workshop hospital_mapping.launch.py \
  obstacle_scenario:=static metrics_dir:=$PWD/slam_results
```

Refer to [`RUNBOOK.md`](RUNBOOK.md) for the mapping and map-saving workflow.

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
|---|---|
| **Static** | Baseline navigation without moving people |
| **Dynamic** | Detect and react to scripted moving people |
| **High traffic** | Evaluate navigation with more frequent obstructions |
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

Quick checks without Gazebo:

```bash
python3 tools/offline_nav_check.py
python3 tools/run_scenarios.py --algorithm astar
python3 tools/run_scenarios.py --algorithm dijkstra
```

### Logs

| Location | Contents |
|---|---|
| `task_history.md` | Delivery status and event history |
| `task_metrics.csv` | Per-task performance metrics |
| `~/.ros/log/` | ROS 2 launch and node output |
| `slam_results/` | Mapping evaluation files |


## ⚠️ Known Limitations

- Human agents follow scripted routes and may walk into a stationary BEMO rather than yielding.
- A planned collision-free route does not guarantee collision-free execution, especially near doorways.
- Full Gazebo runs may differ because of localization, control timing, and physics, even when the search algorithm is deterministic.
- Doesn't use RL, isa next phase.

## 🛠️ Troubleshooting

| Problem | What to check |
|---|---|
| `arc_gazebo` not found | Source `~/arc_ws/install/setup.bash` **before** the student workspace |
| Gazebo opens, robot stays still | Map/AMCL status, delivery order, `/cmd_vel`, `/delivery_status` |
| Manager exits after emergency | CSV metric field mismatch in `write_metrics()` |
| `Velocity command timed out` | Check whether `delivery_manager` stopped or crashed |

## 📝 Project Notes

This repository is a **university robotics coursework project**. The human pickup/drop-off operation is simulated in software; BEMO does not physically manipulate medical supplies. The local development copy may include recent changes not present in the original v15 archive, especially wall-clearance penalties and CSV logging fixes.

For more detailed setup and operation, see [`RUNBOOK.md`](RUNBOOK.md).
