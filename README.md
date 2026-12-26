# 🤖 BEMO

**Autonomous Hospital Delivery Robot (and Its Slightly Chaotic Three-Robot Fleet)**

ROS 2 Jazzy · Gazebo Harmonic · Python · C++17 SLAM · A\* · Dijkstra · DDQN · PPO · Discrete PSO

BEMO has one job. Get the medication from **Pharmacy** to **Ward**.

Then the ICU calls. Someone walks into the robot. And now there are three BEMOs trying to get through the same door.

Welcome to our 24 × 14 m simulated hospital.

[Demos](#-demos) · [Features](#-features) · [Diagrams](#-architecture) · [Setup](#-getting-started) · [Control panels](#-web-control-panels) · [Terminal commands](#-run-from-the-terminal) · [Scenarios](#-scenarios) · [Evaluation](#-testing-and-evaluation) · [Troubleshooting](#-troubleshooting)

## 🎬 Demos

| 3× BEMO Fleet with Discrete PSO + PPO (Dynamic, 8× speed) | Single BEMO with 8-Connected A\* + PPO (Dynamic, 8× speed) |
| :---: | :---: |
| ![3-robot fleet running Discrete PSO and PPO in dynamic hospital](docs/media/fleet_pso_ppo_dynamic.gif) | ![Single BEMO running 8-connected A* and PPO in dynamic hospital](docs/media/ppo_dynamic.gif) |

### Give BEMO a shift

[Build the workspace](#build), open the [single-robot panel](#-web-control-panels), and send BEMO on that Pharmacy-to-Ward run at priority 2. Halfway there, give it a priority-5 delivery to **ICU** with level-2 authorization. BEMO handles the emergency, then picks up the interrupted job. Leave off the clearance and you'll discover just how little the ICU cares about your priority number.

Once you've tried that, keep the hospital layout fixed and swap A\* for Dijkstra, or see how Pure Pursuit, PID, Double DQN, PPO, and the hybrid controllers handle the same doorway. Add two more robots and you get a second question to play with. Who should take the next job? Compare discrete particle swarm optimization (PSO) with the priority-and-distance baseline to see how each splits the workload.

## ✨ Features

| Component | Implementation |
|---|---|
| **Environment** | 24 × 14 m simulated hospital with departments, furniture, corridors, and docking point |
| **Robot** | Differential-drive mobile robot with 2D LiDAR and wheel odometry |
| **Mapping** | SLAM Toolbox (saved 5 cm occupancy grid) + standalone C++17 correlative scan-matching SLAM (`bemo_slam_node`) |
| **Localization** | AMCL against the saved hospital map |
| **Global planning** | Custom **8-connected A\* (`astar8`, default)**, 4-connected **astar**, and **Dijkstra** |
| **Local control** | **Pure Pursuit**, **PID**, trained **Double DQN** / **PPO** RL policies, and `hybrid_ddqn` / `hybrid_ppo` (pursuit cruises, RL gets you unstuck) |
| **Obstacle handling** | Live LiDAR detections, waiting, replanning, and recovery behaviour |
| **Deliveries** | Priority queue, emergency preemption, and automatic task resumption |
| **Restricted access** | Authorization levels for ICU (level 2) and Operating Theatre (level 3) |
| **Multi-robot swarm** | 3× BEMO fleet with **Discrete PSO** allocation, `/fleet/*` comms, doorway reservations, and prioritized path-penalty planning |
| **Voice & NL orders** | Speak into your browser mic (Web Speech API) or type plain English on `:8765` / `:8766` → auto-parsed task preview → one-click dispatch (Gemini, local Ollama, or offline regex parser) |
| **Evaluation** | Live Gazebo Harmonic scenarios, event history, and CSV metrics |

## 🧱 Architecture

### Single-robot data flow

![Orders, map data, localization and laser scans feed planning and control](docs/diagrams/png/runtime.png)

The [delivery manager](src/robot_workshop/robot_workshop/delivery_manager.py) receives orders on `/delivery_tasks`. It looks up the robot pose in the map frame and passes the current goal and sensor readings to the [navigator](src/robot_workshop/robot_workshop/hospital_nav_core.py). If an order is accepted but the robot stays still, check the map and pose first, then inspect the scans and `/cmd_vel`.

### Fleet coordination

**Three robots, one doorway. Who blinks first?**

![Task allocation, per-robot planning and motion coordination for the fleet](docs/diagrams/png/fleet.png)

The [fleet node](src/robot_workshop/robot_workshop/fleet_node.py) runs [SwarmFleet](src/robot_workshop/robot_workshop/swarm_core.py) centrally. The allocator decides who takes each task. During navigation, higher-priority routes add cost to the planner, and doorway reservations can make a robot yield even after it has a route.

Inspect `/fleet/assignments` to see which robot received an order. For a robot waiting at a doorway, compare `/fleet/state` with `/fleet/reservations`. The node publishes drive commands on `/<robot_id>/diff_drive_controller/cmd_vel`.

### Diagram sources

Open [delivery_flows.drawio](docs/diagrams/delivery_flows.drawio) in draw.io to edit the two diagrams above. The [system workbook](docs/diagrams/bemo_complete_system.drawio) has five more pages.

| Page | Preview |
| --- | --- |
| 1 | [Navigation and safety](docs/diagrams/png/01_navigation_safety_pipeline.png) |
| 2 | [RL architecture](docs/diagrams/png/02_rl_architecture.png) |
| 3 | [C++17 SLAM pipeline](docs/diagrams/png/03_cpp17_slam_pipeline.png) |
| 4 | [Mission states and preemption](docs/diagrams/png/04_mission_state_machine.png) |
| 5 | [Hospital floor plan](docs/diagrams/png/05_hospital_floorplan.png) |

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

- **Ubuntu 24.04** (on Windows, use WSL2 with WSLg for Gazebo)
- **ROS 2 Jazzy** with `ros_gz_sim`, `ros_gz_bridge`, `gz_ros2_control`, `diff_drive_controller`, `joint_state_broadcaster`, `slam_toolbox`, and Nav2 (`nav2_map_server`, `nav2_amcl`, `nav2_lifecycle_manager`)
- **Gazebo Harmonic**
- Python 3, `colcon`, and the project Python dependencies (including NumPy and SciPy)

### Build

Run in an Ubuntu/WSL terminal (adjust the workspace path if yours differs):

```bash
source /opt/ros/jazzy/setup.bash
cd ~/student_ws

colcon build --symlink-install
source install/local_setup.bash
```

Check that ROS 2 can locate all three workspace packages. Each command should print an installation path.

```bash
ros2 pkg prefix bemo_control
ros2 pkg prefix robot_workshop
ros2 pkg prefix hospital_obstacles
```

## 💻 Web Control Panels

Pick your shift. One BEMO if you want to watch it think, three if you want to find out why we implemented doorway reservations.

From the workspace root in the terminal you used for the build, start one panel and open its URL.

| Run | Command | Open in your browser |
| --- | --- | --- |
| Single BEMO | `python3 tools/control_panel.py` | [localhost:8765](http://localhost:8765) |
| Three BEMOs | `python3 tools/multi_control_panel.py` | [localhost:8766](http://localhost:8766) |

1. Pick a scenario, planner, and controller. On the fleet panel, also pick **Discrete PSO** or **Priority + Dist**.
2. Click **Launch Gazebo** for one robot or **Launch Gazebo Fleet** for three.
3. Submit a delivery with **Send BEMO**, dictate/type one in plain English, or hit **Queue the scenario's demo deliveries** (single-robot panel) / **Queue 6-Task Concurrent Batch** (fleet panel). Both panels start with an empty delivery queue.

To compare planners on the same furniture and staff layout, enable **Same layout** and keep **Layout #** fixed in the single-robot panel.

### Voice & Natural-Language Orders

Both panels take orders in plain English. Yes, you can talk to the robot. Try *“Urgent medication from Pharmacy to ICU, level 2.”*

1. Type the order and click **Parse**, or click the microphone and speak. Dictation opens a preview when you finish speaking.
2. Review the pickup, destination, priority, and authorization for each task. If you edit the text, click **Parse** again to review the changes.
3. Check any priority-5 orders carefully before clicking **Send**. Confirm the emergency if prompted.

Dictation requires a browser with Web Speech API support, microphone permission, and either localhost or HTTPS. Your browser may send audio to its speech service. You can always type instead.

Three parser backends are supported, selected automatically in priority order:

| Backend | Used when |
| --- | --- |
| **Gemini** | `GEMINI_API_KEY` is set (set `GEMINI_MODEL` to pick the model) |
| **Ollama** | A local Ollama server responds at `OLLAMA_URL` (`OLLAMA_MODEL` to pick the model) |
| **Offline regex parser** | Works offline without an API key or a local LLM |

**Simulation access rules** apply to every order. The dispatcher checks room names and required clearance. The caller supplies the authorization level through the order text (for example, “level 3”) or the CLI (`--authorization 3`). This simulates clearance without verifying identity.

![Web control panel driving BEMO in Gazebo during an emergency reroute (6x speed)](docs/media/web_control_panel.gif)

*Live Gazebo simulation controlled from the single-robot browser panel (`:8765`), 6× speed.*

## ⌨ Run from the terminal

Run one launch command at a time from the [sourced workspace](#build). Each launch starts Gazebo.

### Single robot

Start the **static** scenario with **8-connected A\* + Pure Pursuit** and automatic demo tasks:

```bash
ros2 launch robot_workshop delivery_scenario.launch.py \
  scenario:=static algorithm:=astar8 controller:=pursuit auto_tasks:=true
```

> Swap `algorithm` to `astar` (4-connected) or `dijkstra`, `controller` to `pid`, `ddqn`, `ppo`, `hybrid_ddqn`, or `hybrid_ppo`, or `scenario` to `dynamic` or `emergency` as needed.

Set `auto_tasks:=false` if you want a quiet hospital waiting for your own orders.

### Three-robot fleet

```bash
ros2 launch robot_workshop multi_delivery.launch.py \
  scenario:=dynamic algorithm:=astar8 controller:=ppo allocator:=pso
```

All three BEMOs start out doing absolutely nothing. That's your cue to [send an order](#send-an-order). Pass `allocator:=priority_distance` to run the priority-and-distance baseline instead of Discrete PSO.

### Send an order

Both modes listen on `/delivery_tasks`. In a second terminal, source ROS 2 and the workspace, then submit an order with a unique ID.

```bash
cd ~/student_ws
source /opt/ros/jazzy/setup.bash
source install/local_setup.bash

ros2 run robot_workshop submit_task \
  --id routine-1 --pickup Pharmacy --destination Ward \
  --payload medication --priority 2 --authorization 1
```

To monitor updates, run `ros2 topic echo /delivery_status` for one robot or `ros2 topic echo /fleet/assignments` for the fleet. Start the monitor before submitting the order in another sourced terminal to catch the first event.

Press `Ctrl+C` in the launch terminal before starting another simulation.

### Spawn BEMO in Gazebo

Just want to inspect the hospital world and make sure BEMO spawns cleanly without the delivery stack?

```bash
ros2 launch bemo_control spawn.launch.py obstacle_scenario:=static
```

## 🧭 Navigation

BEMO maps the hospital with **SLAM Toolbox** (or our C++17 SLAM node below) and navigates saved maps using **AMCL**. Before any path is planned, occupied cells are inflated for robot clearance and restricted departments are hard-blocked unless the order carries the right badge.

Both **A\*** and **Dijkstra** run on that same inflated grid. `astar8` (8-connected A\*, `path_tools.search8`) is the default because diagonal moves cut out the awkward staircase zig-zags through doorways and trim route lengths across the 24×14 m floorplan (see [`results/gazebo/GAZEBO_BENCHMARK.md`](results/gazebo/GAZEBO_BENCHMARK.md)).

In 3-robot fleet mode, the fleet coordinator adds a distance-dependent cost around higher-priority routes and publishes doorway reservations on `/fleet/reservations`. Once a route exists, **Pure Pursuit**, **PID**, **Double DQN**, **PPO**, or the hybrid controllers take the wheel.

The YAML file describes the saved map; the PGM file holds the grid itself:

```text
src/bemo_control/maps/hospital_map.yaml
src/bemo_control/maps/hospital_map.pgm
```

To map from scratch instead of loading the saved map:

```bash
ros2 launch robot_workshop hospital_mapping.launch.py \
  obstacle_scenario:=static metrics_dir:=$PWD/slam_results
```

## 🧠 Reinforcement Learning Controller

You can hand the steering wheel to a trained **Double DQN** (`controller:=ddqn`) or **PPO** (`controller:=ppo`) policy. The global planner hands BEMO a path; the RL policy reads live LiDAR plus a lookahead target on that path and decides how fast to go and how hard to turn.

| Part | File |
| --- | --- |
| Training environment `HospitalRLEnv` (saved map, walking staff, pre-planned 4-connected astar routes; the policies validate equally well on the default `astar8` routes) | [`tools/rl_env.py`](tools/rl_env.py) |
| Observation builder, action menus, NumPy inference `RLPolicyController` (reads `obs_dim` from `w0`) | [`rl_policy.py`](src/robot_workshop/robot_workshop/rl_policy.py) |
| RL branch of `Navigator.step` (lookahead, 10 Hz query, stall fallback) | [`hospital_nav_core.py`](src/robot_workshop/robot_workshop/hospital_nav_core.py) |
| Trainers / shipped weights | `tools/train_24sector.py`, `tools/train_rl.py` / `src/bemo_control/models/bemo_{ddqn,ppo}.npz` |

**Observation** (`build_observation`): N front-LiDAR sector minimums over ±2.0 rad and 2 rear sector minimums over ±1.5 rad (each divided by 4 m), distance to the lookahead target (capped at 2 m, normalised), sin and cos of the heading error to it, and the previous linear command divided by the max speed. The shipped DDQN uses N = 24 (30 values), the shipped PPO N = 12 (18 values).

**Actions**: DDQN picks one of 8 discrete actions (`DDQN_ACTIONS`): straight, gentle left/right (0.85·v, ±0.5 rad/s), sharp left/right (0.35·v, ±1.3 rad/s), pivot left/right (±1.2 rad/s), and a −0.25 m/s reverse that is only executed when the rear 0.5 m is clear. PPO outputs two continuous values squashed by `ppo_action_to_vw`: tanh mapped onto v ∈ [−0.25, v_max] (no reverse if the rear is blocked) and w = 1.5·tanh.

**Reward** per 0.1 s step (`HospitalRLEnv.step`): `3.0 × progress along the route − 0.01 − 0.005·|w|`, minus `0.40 × (0.48 − clearance)` when clearance < 0.48 m, minus 10 inside a restricted zone. A collision (clearance < 0.31 m footprint radius) gives −60 and terminates; reaching within 0.18 m of the route end gives +60 and terminates; after 450 steps the episode is *truncated* (timeout, not terminal, so PPO bootstraps the value).

**Training**: DDQN is Double DQN (online net selects the next action, target net scores it) with Huber loss and soft target updates (τ = 0.005), 2×128 ReLU, 1000 episodes, ε 1.0 → 0.05. PPO uses the clipped surrogate with GAE, 2×64 tanh, 400 000 steps. Every episode randomises the scenario (static 20 % / dynamic 45 % / high-traffic 35 %), the route between 5 rooms, the start point, the yaw (full ±π on half of the resets), and the LiDAR noise (σ ∈ [0.005, 0.04] m). `train_24sector.py` validates every 100 episodes (PPO: every 15 updates) on the 30 fixed `VAL_OPT_SEEDS` from `tools/optuna_tune_rl.py`, keeps the best checkpoint, and reports it on the unseen `VAL_HOLD_SEEDS`. `tools/train_rl.py` trains the 12-sector variants and keeps the best rolling training score instead. Both shipped models were trained at the test speed (0.35 m/s) by one script, which runs 2 DDQN seeds (24 sectors) and 3 PPO seeds (12 sectors, Optuna-tuned 2×64) in parallel; the shipped ones (DDQN seed 7, PPO seed 42) were picked on validation:

```bash
python3 results/rl/experiments/retrain_035/train_shipped.py    # retrains only the two shipped models and checks them against src/bemo_control/models/
python3 results/rl/experiments/retrain_035/train_all.py        # the full seed sweep, ~15 min on CPU -> results/rl/experiments/retrain_035/<algo>_s<seed>/
python3 results/rl/experiments/retrain_035/plot_curves.py      # training curves from the per-episode logs
```

Training is deterministic. `train_shipped.py` reruns DDQN seed 7 and PPO seed 42 with the exact settings the shipped models used and prints `MATCH` if the md5 matches `bemo_ddqn.npz` / `bemo_ppo.npz` (it does, for both). It writes to `retrain_035/shipped_repro/` and never overwrites the shipped weights. Each run logs every episode (`*_episodes.csv`: step, return, outcome) and every validation check (`*_val.csv`):

![RL training curves](results/rl/rl_training_curves_035.png)

The validation dots in the plot use the training LiDAR noise; the success / collision figures quoted below are on noise-free LiDAR.

**Training-to-Gazebo alignment:** the training env and live `delivery_manager` / `fleet_node` share the same RL lookahead (`RL_LOOKAHEAD = 0.60 m`), 10 Hz policy rate (the 20 Hz `Navigator` holds each RL action for 2 ticks), cruise speed (`RL_MAX_SPEED = 0.35 m/s`), and slew-rate limiter (`motion.slew`: 0.7 m/s² accel, 2.0 m/s² braking, 3.5 rad/s² turn).

**Safety layer (around the policy, not inside it):** The learned policies can still collide with obstacles. On 30 held-out validation episodes in the training env, shipped DDQN reaches the goal 77% to 80% of the time (13% to 17% collisions) and shipped PPO hits 80% / 13%. In Gazebo, a deterministic safety shield wraps every RL command: `Navigator.step` halts forward motion below `stop_distance` and eases down below `slow_distance`, `wall_guard` blocks forward arcs that would clip a mapped wall, rear LiDAR gates reverse (`> 0.50 m`), and if path progress stalls for `4 s`, Pure Pursuit takes over for `3 s` to unstick it. Setting `BEMO_RL_SHIELD=0` disables the wall guard and stall fallback for ablations. Live Gazebo outcomes, sim times, and distances are in [`results/gazebo/GAZEBO_BENCHMARK.md`](results/gazebo/GAZEBO_BENCHMARK.md).

**Hybrid option (`hybrid_ddqn` / `hybrid_ppo`)**: Pure Pursuit handles the open corridors, and the RL policy steps in for 3 s when BEMO has moved less than 0.12 m in 2 s *and* something is under 0.55 m in front (capped at 12 takeovers per route).

```bash
ros2 launch robot_workshop delivery_scenario.launch.py scenario:=static algorithm:=astar8 controller:=ddqn auto_tasks:=true
ros2 launch robot_workshop delivery_scenario.launch.py scenario:=dynamic algorithm:=astar8 controller:=ppo auto_tasks:=true
```

Live Gazebo results: [`results/gazebo/GAZEBO_BENCHMARK.md`](results/gazebo/GAZEBO_BENCHMARK.md) and [`results/gazebo/video_comparison/VIDEO_COMPARISON.md`](results/gazebo/video_comparison/VIDEO_COMPARISON.md) (see [`results/INDEX.md`](results/INDEX.md) for all subsystem benchmarks).

## 🚑 Delivery Management

Here’s what “take the medication to Ward” looks like on `/delivery_tasks` when you include the pickup and clearance.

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

Higher priority numbers mean more urgency. A priority-5 emergency preempts an active routine delivery on the fly, and the interrupted job goes right back in the queue to resume once the emergency is done. Access control is strict: **ICU requires authorization level 2** and **Operating Theatre requires level 3**. Even a priority-5 siren won't override a missing clearance badge.

## 🧪 Scenarios

| Scenario | Purpose |
| --- | --- |
| **Static** | Baseline navigation without moving people |
| **Dynamic** | Live detection and avoidance around scripted walking staff |
| **Emergency** | Dynamic traffic + mid-route urgent ICU order: preempt, reroute to ICU, then resume the routine job (`corridor_blocker:=true` optional) |
| **Emergency reroute** | Control-panel demo of mid-drive interruption |

Run any scenario straight from the terminal:

```bash
# Static
ros2 launch robot_workshop delivery_scenario.launch.py scenario:=static algorithm:=astar8 controller:=pursuit auto_tasks:=true

# Dynamic
ros2 launch robot_workshop delivery_scenario.launch.py scenario:=dynamic algorithm:=astar8 controller:=pursuit auto_tasks:=true

# Emergency
ros2 launch robot_workshop delivery_scenario.launch.py scenario:=emergency algorithm:=astar8 controller:=pursuit auto_tasks:=true
```

Stop one scenario with `Ctrl+C` before launching another.

## 📊 Testing and Evaluation

### PSO fitness function

When three BEMOs are staring at a pile of pending deliveries, Discrete PSO searches candidate task-to-robot assignments, estimates when each job will finish, and keeps the split with the lowest cost:

```text
fitness = max(robot_finish_times)
        + 0.15 × sum(robot_finish_times)
        + 2.5 × sum(urgent_task_finish_times)
```

- `robot_finish_times` are the estimated seconds from now until each robot clears its assigned queue (starting from any remaining active work plus travel and pickup/drop-off time). Each robot's tasks are scored in descending priority, with ties kept in input order.
- `urgent_task_finish_times` are the estimated completion times for tasks with priority 5 or higher.

The first term pushes down the makespan (when the last robot finishes). The second trims total fleet work. The third heavily penalizes a late emergency even if the overall makespan looks fine. These are allocator estimates; actual Gazebo run times are logged separately in the metrics.

See [`_evaluate_assignment`](src/robot_workshop/robot_workshop/swarm_core.py#L257) for the exact implementation.

### C++17 SLAM (`bemo_slam_node`)

BEMO's own mapper is a standalone C++17 correlative scan-matching + log-odds Bresenham mapper (`src/bemo_control/cpp_slam/`) alongside a 1-to-1 Python reference (`py_slam.py`) to verify numerical parity and measure the real C++ vs Python gap.

```bash
python3 tools/record_cpp_slam.py --slam cpp        # live Gazebo + RViz tour with bemo_slam_node
python3 tools/record_cpp_slam.py --slam og         # same tour with slam_toolbox for comparison
```

- **Live Gazebo ([`CPP_SLAM_LIVE_METRICS.md`](results/slam/CPP_SLAM_LIVE_METRICS.md) vs [`OG_SLAM_LIVE_METRICS.md`](results/slam/OG_SLAM_LIVE_METRICS.md)):** On the same `auto_map_tour.py` run, `bemo_slam_node` held a flat `33.2 MB` RSS (`10.98%` median CPU) compared to `slam_toolbox` at `55.6 MB` mean / `66.1 MB` peak RSS (`11.98%` median CPU). We report median CPU because WSL2 `/proc` jiffy counters logged a few single-tick clock-jump spikes in both runs; those numbers are from one tour per backend, not a multi-seed average.

![Live C++17 SLAM mapping in Gazebo and RViz (20x speed)](docs/media/slam_live_mapping.gif)

*Autonomous `auto_map_tour.py` run building the 5 cm occupancy grid live in Gazebo + RViz (20× speed).*

### Unit tests

```bash
cd src/robot_workshop
python3 -m pytest test -q --ignore=test/test_flake8.py --ignore=test/test_pep257.py --ignore=test/test_copyright.py
```

The three ignored files are the ament linters (they need a full colcon environment). The command covers planning, task queues, scenarios, RL, hybrid switching, order parsing, and fleet coordination.

### Logs

| Location | Contents |
| --- | --- |
| `task_metrics.csv` | Per-task performance metrics |
| `~/.ros/log/` | ROS 2 launch and node output |
| `slam_results/` | Mapping evaluation files |

## ⚠ Known Limitations

- BEMO can stop for a pedestrian. The pedestrian may keep walking straight into BEMO. Our simulated staff follow scripted paths.
- A collision-free planned path does not guarantee collision-free execution, especially through tight doorways.
- Full Gazebo runs can vary between executions due to localization, control timing, and physics jitter, even when the search algorithm itself is deterministic.
- The RL controllers (`controller:=ddqn|ppo`) are not collision-free on their own; the safety layer described in [Reinforcement Learning Controller](#-reinforcement-learning-controller) handles emergency stops, wall guards, and stall recovery. Both shipped models were trained at 0.35 m/s by `results/rl/experiments/retrain_035/train_all.py` (which uses `tools/train_24sector.py`); `train_shipped.py` reproduces just those two.
- Training episodes cap at 450 steps of 0.1 s, so at 0.35 m/s a policy can travel at most 15.75 m. Once you factor in turning, legs longer than ~13 m basically can't finish in training, so the policies saw fewer long corridor sprints than the full hospital actually has.

## 🛠 Troubleshooting

| Problem | What to check |
| --- | --- |
| `bemo_control` or `robot_workshop` not found | Source `/opt/ros/jazzy/setup.bash` and `install/local_setup.bash` |
| Gazebo opens, robot refuses to move | Map/AMCL status, queued delivery order, `/cmd_vel`, `/delivery_status` |
| Manager exits after emergency | Check the launch traceback and the last entry in `task_metrics.csv` for errors during task completion |
| `Velocity command timed out` | Check whether `delivery_manager` stopped or crashed |
