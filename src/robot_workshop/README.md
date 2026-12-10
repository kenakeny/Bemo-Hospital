# BEMO delivery task manager

## Record SLAM and save the hospital map

From the workspace directory, launch the visible simulation, SLAM Toolbox, and
the automatic measurement recorder together:

```bash
ros2 launch robot_workshop hospital_mapping.launch.py \
  obstacle_scenario:=static \
  metrics_dir:=$PWD/slam_results
```

Drive BEMO around the complete hospital while recording the SLAM video. Before
stopping the launch, save the current occupancy map from another sourced
terminal:

```bash
ros2 run teleop_twist_keyboard teleop_twist_keyboard \
  --ros-args -p use_sim_time:=true
```

Keep that terminal focused while driving. Then save the map while SLAM is still
running:

```bash
ros2 run nav2_map_server map_saver_cli -f \
  /mnt/c/Users/user/ros/student_ws/src/bemo_control/maps/hospital_map \
  --ros-args -p use_sim_time:=true
```

The launch opens the course `slam.rviz` configuration. Confirm the fixed frame
is `map`, drive slowly with obstacles in view, and return to the starting area
to give SLAM Toolbox an opportunity to close the loop. The Lab 3 checks remain:

```bash
ros2 topic info /map --verbose
ros2 run tf2_ros tf2_echo map base_footprint
ros2 param get /slam_toolbox use_sim_time
```

Then stop the mapping launch with `Ctrl+C`. Its timestamped results directory
contains `slam_metrics.csv` and `SLAM_METRICS.md`. The summary reports duration,
distance driven, explored area, map dimensions, map updates, and occupancy-cell
counts.

Rebuild once after saving so the map is installed, then start later runs using
the saved map and AMCL instead of SLAM:

```bash
colcon build --symlink-install --packages-select bemo_control robot_workshop
source install/setup.bash
ros2 launch robot_workshop saved_map.launch.py obstacle_scenario:=static
```

The default saved-map location is
`src/bemo_control/maps/hospital_map.yaml`. Override it with `map:=/absolute/map.yaml`
when needed.

The delivery manager accepts hospital jobs on `/delivery_tasks`. Larger priority
numbers are more urgent. A strictly higher-priority task pauses the active task,
routes BEMO to the urgent pickup/destination, then lets the interrupted task
resume from its existing stage.

Authorization is independent of priority. Level `1` is ordinary access, level
`2` permits ICU access, and level `3` also permits Operating Theatre access.
Authorization `0` is the explicit unrestricted override. For each task, A*
overlays unauthorized rooms as blocked cells without changing the SLAM map.

One launch starts Gazebo, the saved map and the task manager. From the
`student_ws` directory:

```bash
ros2 launch robot_workshop delivery_scenario.launch.py \
  scenario:=dynamic auto_tasks:=false history_file:=$PWD/task_history.md
```

`auto_tasks:=false` means BEMO waits for you, so the two orders below are the
only work it gets.

Submit a routine medication delivery:

```bash
ros2 run robot_workshop submit_task -- \
  --id routine-001 --priority 2 --authorization 1 --pickup Pharmacy \
  --destination Ward --payload medication
```

Submit an emergency sample while the routine task is active:

```bash
ros2 run robot_workshop submit_task -- \
  --id emergency-001 --priority 10 --authorization 2 --pickup Laboratory \
  --destination ICU --payload blood-sample
```

An ICU task with authorization `1`, or an Operating Theatre task below level
`3`, is rejected with `ACCESS_DENIED` and written to the history file. High
priority does not grant access by itself.

Inspect current state or completed work:

```bash
ros2 topic echo /delivery_status --once
cat task_history.md
```

Tasks without `--pickup` start directly in the delivery stage, representing an
item that is already loaded on BEMO. Unknown departments and duplicate task IDs
are rejected. Named locations come from `hospital_nav_core.PLACES`.
