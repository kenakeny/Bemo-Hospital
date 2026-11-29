# hospital_obstacles — moving people for the 24 x 14 m hospital world

AI-ASSISTED (Claude): generated with AI help for Coursework 1; cite this in the
report and be ready to explain every file.

## What it does
Spawns the walking people of one scenario into the running Gazebo world and moves
them along fixed routes (same motion rule as hospital_world_3d.html: start at the
first waypoint, advanced `phase` seconds, constant speed, ping-pong).

| scenario  | people                                  |
|-----------|-----------------------------------------|
| static    | none                                    |
| dynamic   | staff_1, patient_2, visitor_3           |
| high_traffic | all four (staff 1,4; patient 2; visitor 3) |

Fixed routes + fixed start time = the two navigation methods meet identical obstacles.

## Files
- `config/agents_24x14.yaml`   the four people, their routes, which scenario uses whom
- `hospital_obstacles/agent_model.py`   motion maths, no ROS (unit-tested)
- `hospital_obstacles/obstacle_mover.py`   ROS 2 node: publishes velocity to each person
- `launch/dynamic_obstacles.launch.py`   spawns people + bridge + mover
- `models/person_*.sdf`   Gazebo bodies (cylinder + head, VelocityControl plugin)
- `test/test_agent_model.py`   offline tests

## Build (Ubuntu 24.04, ROS 2 Jazzy, Gazebo Harmonic)
    cp -r hospital_obstacles ~/student_ws/src/
    cd ~/student_ws && colcon build --packages-select hospital_obstacles
    source install/setup.bash

## Run
1. Terminal A: start the team's hospital world in Gazebo (their launch file).
2. Terminal B (after `source`):
       ros2 launch hospital_obstacles dynamic_obstacles.launch.py scenario:=dynamic
   People appear and start walking 10 s later. To start them with your robot instead:
       ros2 launch hospital_obstacles dynamic_obstacles.launch.py scenario:=dynamic autostart_delay_s:=-1.0
       ros2 service call /obstacle_mover/start std_srvs/srv/Trigger
3. Other options: `scenario:=high_traffic`, `fix_agent4:=false`, `offset_x:=.. offset_y:=..`.

`high_traffic` only controls the number of moving people. An emergency is a
higher-priority delivery task handled by the robot's task scheduler, not an
obstacle scenario.

## Check it works
    ros2 topic list | grep cmd_vel          # /model/staff_1/cmd_vel ...
    gz topic -l | grep cmd_vel
    gz model -m staff_1 -p                  # position should change over time

## Offline tests (no ROS needed)
    python3 -m unittest discover -s test -t . -v

## Known limits
- Not yet run against the team's actual Gazebo world: if people appear shifted,
  set offset_x / offset_y (the world origin may not be the hospital's corner).
- People slide without turning to face their direction of travel.
- People are kinematic, LiDAR-visible actors without contact forces. This keeps
  every comparison on the configured repeatable route instead of allowing a
  wall or robot impact to deflect an actor.
- Agent 4 (patient) walks through the Reception desk in the original data;
  `fix_agent4:=true` (default) keeps the same route in the compact world (already clear of the desk). Tell the teammate.
