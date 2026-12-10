<div align="center">

# 🤖 BEMO

### Autonomous Hospital Delivery Robot

**ROS 2 Jazzy · Gazebo Harmonic · Python · SLAM · astar · Dijkstra**

*A simulated hospital robot that maps its environment, navigates between departments, avoids obstacles, and prioritizes urgent deliveries.*

[Features](#-features) · [Getting Started](#-getting-started) · [Control Panels](#-web-control-panels) · [Terminal Commands](#run-from-the-terminal) · [Scenarios](#-scenarios) · [Fitness Function](#pso-fitness-function) · [Evaluation](#-testing--evaluation)

</div>

---

## 📖 Overview

We give BEMO a pickup, a destination and a priority. For example, it can collect medication at Pharmacy and take it to Ward. If an urgent ICU order comes in along the way, we can check which delivery it handles first and whether it resumes the interrupted one.

The main comparison is how the robot drives the same route with **Pure Pursuit**, **PID**, **Double DQN** and **PPO** (plus a Lab 9 style **hybrid** of pursuit and RL as an extra option). In the fleet version, we also decide which of three robots should take each order.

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
| **Natural-language orders** | Type an order in plain English on the panel, it becomes delivery tasks (Gemini, Ollama, or an offline regex parser) |
| **Evaluation** | Offline benchmarks, Gazebo scenarios, event history, and CSV metrics |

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

### Natural-language orders


| Backend | Used when |
| --- | --- |
| Gemini | `GEMINI_API_KEY` is set (`GEMINI_MODEL` to pick the model) |
| Ollama | a local Ollama answers at `OLLAMA_URL` (`OLLAMA_MODEL`) |
| Offline regex parser | always there, no network needed |

This is a proof of concept. Whatever comes back is clamped and checked against the same place names and access rules as a typed task, so a made-up room or an ICU order without clearance still gets rejected. The authorization level comes from the order text though, so if the text says "level 3" it gets level 3, same as typing `--authorization 3`.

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

We give **astar** and **Dijkstra** the same map and room restrictions. Dijkstra expands the lowest-cost route so far. astar also estimates how far each candidate is from the goal. Optional wall-proximity penalties can encourage paths with more clearance from doorframes. `astar8` (8-connected A\*, `path_tools.search8`) is the default everywhere: offline it was the fastest planner for Pure Pursuit, DDQN and PPO (PID is the exception), see [`results/rl/RL_COMPARISON.md`](results/rl/RL_COMPARISON.md). In the fleet, each robot adds a soft cost along higher-priority robots' remaining routes before it plans (prioritized planning, in the spirit of Silver's Cooperative A\*, but spatial rather than space-time) and doorways are reserved on `/fleet/reservations`. The path is then followed using **Pure Pursuit**, **PID**, or trained **Double DQN** / **PPO** RL policies.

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

**Sim-to-live alignment**: the training env, the offline simulator and the live `delivery_manager` share the fixed RL lookahead `RL_LOOKAHEAD = 0.60 m`, a 10 Hz policy (the 20 Hz `Navigator` reuses each action for 2 ticks), the speed `RL_MAX_SPEED = 0.35 m/s` (the same speed as training, the offline benchmark and Gazebo) and the command slew limiter `motion.slew` (0.7 m/s² up, 2.0 m/s² down, 3.5 rad/s²).

**Safety layer** (around the policy, not inside it): `Navigator.step` stops forward motion when the front LiDAR minimum is below `stop_distance` and eases down to 25 % speed below `slow_distance`; `wall_guard` in `scenario_core.py` drops forward speed if the next 0.6 s arc would put the body on a mapped wall; if the policy makes no path progress for `RL_STALL_S = 4 s`, pure pursuit drives for `RL_FALLBACK_S = 3 s`. `BEMO_RL_SHIELD=0` turns off the stall fallback and the wall guard (the front stop stays). Without that layer the policies are not collision-free: on the 30 held-out validation episodes of the training env (0.35 m/s) the shipped DDQN reaches the goal in 77–80 % and collides in 13–17 %, the shipped PPO 80 % / 13 %; the offline comparison reports collision time and how often Pure Pursuit took over. The live benchmark reports delivery outcomes, time and distance.

**Hybrid option (`hybrid_ddqn` / `hybrid_ppo`)**: the Lab 9 idea flipped around. Pure pursuit drives, and the RL policy only takes over for 3 s when BEMO moved less than 0.12 m in 2 s *and* something is under 0.55 m in front (max 12 takeovers per route). The numbers come from `starters/lab09/hybrid.py`.

Offline, one run per scenario (astar8, 0.35 m/s, every task completed):

| Controller | Total sim time | Person contact | RL driving (high traffic / emergency) |
| --- | --- | --- | --- |
| pursuit | 1309 s | 3.1 s | n/a |
| ddqn | **1083 s** | 0 s | ~100 % |
| ppo | 1099 s | 2.9 s | ~100 % |
| hybrid_ddqn | 1300 s | 0 s | 8.4 % / 2.3 % |
| hybrid_ppo | 1344 s | 0 s | 9.7 % / 2.6 % |

What this says: in static, dynamic and emergency reroute the hybrid never triggers, so it *is* pursuit. When it does trigger it helps safety (emergency: no contact and ≥ 0.42 m clearance vs pursuit's 3.1 s and 0.18 m) but it's slower in high traffic (451–495 s vs 434 s). RL as the main driver is still ~17 % faster overall, which is why that stays the default RL mode. One run per scenario, offline only, so treat the gaps as a direction not a final verdict.

```bash
python3 tools/run_scenarios.py --scenario static --algorithm astar8 --controller ddqn         # offline
ros2 launch robot_workshop delivery_scenario.launch.py scenario:=static algorithm:=astar8 controller:=ddqn auto_tasks:=true
BEMO_DDQN_MODEL=/path/to/other.npz python3 tools/run_scenarios.py --scenario static --algorithm astar8 --controller ddqn   # BEMO_PPO_MODEL for PPO
```

Results: [`results/rl/RL_COMPARISON.md`](results/rl/RL_COMPARISON.md) and [`results/gazebo/GAZEBO_BENCHMARK.md`](results/gazebo/GAZEBO_BENCHMARK.md) (see [`results/INDEX.md`](results/INDEX.md) for all subsystem benchmarks).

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
python3 tools/benchmark_c_slam.py                  # offline C++17 vs Python parity benchmark
python3 tools/record_cpp_slam.py --slam cpp        # live Gazebo + RViz tour with bemo_slam_node
python3 tools/record_cpp_slam.py --slam og         # same tour with slam_toolbox for comparison
```

- **Offline parity ([`CPP_SLAM_BENCHMARK.md`](results/slam/CPP_SLAM_BENCHMARK.md)):** Standalone C++17 ran the 180-scan hospital tour in `190.0 ms` (`1.06 ms/scan`) vs `44.5 s` in pure Python (`234.4×` faster), with `100.00%` OccupancyGrid cell agreement and a `55.1%` position RMSE drop over raw odometry (`1.302 m` → `0.584 m`).
- **Live Gazebo ([`CPP_SLAM_LIVE_METRICS.md`](results/slam/CPP_SLAM_LIVE_METRICS.md) vs [`OG_SLAM_LIVE_METRICS.md`](results/slam/OG_SLAM_LIVE_METRICS.md)):** On the same `auto_map_tour.py` run, `bemo_slam_node` held a flat `33.2 MB` RSS (`10.98%` median CPU) compared to `slam_toolbox` at `55.6 MB` mean / `66.1 MB` peak RSS (`11.98%` median CPU). We report median CPU here because WSL2 `/proc` jiffy counters logged a few single-tick clock-jump spikes in both runs; those numbers are from one tour per backend, not a multi-seed average.

### Offline checks

Quick checks without Gazebo:

```bash
python3 tools/offline_nav_check.py
python3 tools/run_scenarios.py
```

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
- Plain PPO still touches a person in the emergency scenario offline (2.9 s, min clearance −0.04 m). DDQN and both hybrids don't.

## 🛠️ Troubleshooting

| Problem | What to check |
| --- | --- |
| `arc_gazebo` not found | Source `~/arc_ws/install/setup.bash` **before** the student workspace |
| Gazebo opens, robot stays still | Map/AMCL status, delivery order, `/cmd_vel`, `/delivery_status` |
| Manager exits after emergency | CSV metric field mismatch in `write_metrics()` |
| `Velocity command timed out` | Check whether `delivery_manager` stopped or crashed |

## 📝 Project Notes

This repository is a **university robotics coursework project**. Pickup and drop-off are simulated. When BEMO reaches the pickup point, the delivery manager records the pickup and changes the target to the destination.
