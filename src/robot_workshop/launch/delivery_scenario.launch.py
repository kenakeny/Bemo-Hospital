"""One command: simulator + saved map + delivery manager + the tasks of a test scenario.

    ros2 launch robot_workshop delivery_scenario.launch.py scenario:=static|dynamic|high_traffic|emergency \
        algorithm:=astar|dijkstra|astar8 controller:=pursuit|pid|ddqn|ppo

"emergency" = people walking + three routine tasks; at 20 s an urgent ICU task arrives while R1 is
under way: BEMO reroutes to it, then resumes R1 (pass corridor_blocker:=true to also spawn the optional blocker box).
BEMO obeys ORDERS ONLY: no task is submitted unless you send one (control panel, submit_task, or
auto_tasks:=true for the scripted tasks of the scenario).  static_obstacles:=N spawns N random fixed boxes
(obstacle_seed:=S repeats a layout; -1 = new random layout each run).
Results: task_history.md (event log) and task_metrics.csv (per task) in the current folder.
"""

import os
import random

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import (DeclareLaunchArgument, ExecuteProcess, IncludeLaunchDescription,
                            LogInfo, OpaqueFunction, TimerAction)
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare

from robot_workshop import random_obstacles
from robot_workshop.scenarios import BLOCKER_WORLD, OBSTACLE_SCENARIO

BLOCKER_SDF = """<sdf version='1.9'><model name='corridor_blocker'><static>true</static>
<link name='l'><collision name='c'><geometry><box><size>{sx} {sy} 1.0</size></box></geometry></collision>
<visual name='v'><geometry><box><size>{sx} {sy} 1.0</size></box></geometry>
<material><ambient>0.8 0.1 0.1 1</ambient><diffuse>0.8 0.1 0.1 1</diffuse></material></visual>
</link></model></sdf>"""


def setup(context, *args, **kwargs):
    scenario = LaunchConfiguration("scenario").perform(context)
    if scenario not in OBSTACLE_SCENARIO:
        raise RuntimeError("scenario must be one of %s" % sorted(OBSTACLE_SCENARIO))
    share = FindPackageShare("robot_workshop")
    sim = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(PathJoinSubstitution([share, "launch", "saved_map.launch.py"])),
        launch_arguments={"headless": LaunchConfiguration("headless"),
                          "obstacle_scenario": OBSTACLE_SCENARIO[scenario]}.items())
    manager = Node(
        package="robot_workshop", executable="delivery_manager", output="screen",
        parameters=[{"use_sim_time": True,
                     "algorithm": LaunchConfiguration("algorithm"),
                     "controller": LaunchConfiguration("controller"),
                     "speed": ParameterValue(LaunchConfiguration("speed"), value_type=float),
                     "history_file": LaunchConfiguration("history_file"),
                     "metrics_file": LaunchConfiguration("metrics_file")}])
    runner = Node(
        package="robot_workshop", executable="scenario_runner", output="screen",
        parameters=[{"use_sim_time": True, "scenario": scenario,
                     "start_delay_s": ParameterValue(LaunchConfiguration("start_delay_s"), value_type=float),
                     "emergency_at_s": ParameterValue(LaunchConfiguration("emergency_at_s"), value_type=float)}])
    auto = LaunchConfiguration("auto_tasks").perform(context).lower() in ("true", "1", "yes")
    actions = [sim, TimerAction(period=25.0, actions=[manager, runner] if auto else [manager])]
    actions += random_boxes(context, OBSTACLE_SCENARIO[scenario])
    spawn_blocker = LaunchConfiguration("corridor_blocker").perform(context).lower() in ("true", "1", "yes")
    if scenario == "emergency" and spawn_blocker:
        cx, cy, sx, sy = BLOCKER_WORLD
        actions.append(TimerAction(period=20.0, actions=[ExecuteProcess(
            cmd=["ros2", "run", "ros_gz_sim", "create", "-string",
                 BLOCKER_SDF.format(sx=sx, sy=sy), "-name", "corridor_blocker",
                 "-x", str(cx), "-y", str(cy), "-z", "0.5"], output="screen")]))
    return actions


def random_boxes(context, people_scenario):
    """Spawn N random fixed boxes (see robot_workshop/random_obstacles.py) once Gazebo is up."""
    count = int(LaunchConfiguration("static_obstacles").perform(context))
    if count <= 0:
        return []
    seed = int(LaunchConfiguration("obstacle_seed").perform(context))
    if seed < 0:
        seed = random.randrange(1, 10**6)
    grid, info = random_obstacles.read_map_yaml(os.path.join(
        get_package_share_directory("bemo_control"), "maps", "hospital_map.yaml"))
    paths = []
    if people_scenario != "static":                       # keep boxes off the people's walking routes
        from hospital_obstacles import agent_model
        cfg = agent_model.load_config(os.path.join(
            get_package_share_directory("hospital_obstacles"), "config", "agents_24x14.yaml"))
        off = random_obstacles.WORLD_OFFSET
        paths = [[(x - off[0], y - off[1]) for x, y in a.wp]
                 for a in agent_model.build_agents(cfg, people_scenario, True)]
    boxes = random_obstacles.generate(grid, info, count, seed, avoid_paths=paths)
    layout = ", ".join("(%.1f, %.1f)" % (b["x"], b["y"]) for b in boxes)
    spawns = []
    for i, box in enumerate(boxes):
        x, y = random_obstacles.to_world(box)
        sdf = random_obstacles.sdf_for(i, box, random.Random(seed * 100 + i))
        spawns.append(ExecuteProcess(
            cmd=["ros2", "run", "ros_gz_sim", "create", "-string", sdf, "-name", "static_obs_%d" % i,
                 "-x", "%.3f" % x, "-y", "%.3f" % y, "-z", "%.2f" % (random_obstacles.BOX_HEIGHT / 2 + 0.01)],
            output="log"))
    return [LogInfo(msg="static obstacles: seed %d, %d boxes (map frame) %s" % (seed, len(boxes), layout)),
            TimerAction(period=20.0, actions=spawns)]


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("scenario", default_value="static",
                              choices=["static", "dynamic", "high_traffic", "emergency", "emergency_reroute"]),
        DeclareLaunchArgument("algorithm", default_value="astar8",
                              choices=["astar", "dijkstra", "astar8", "dijkstra8"]),
        DeclareLaunchArgument("controller", default_value="pursuit", choices=["pursuit", "pid", "ddqn", "ppo", "hybrid_ddqn", "hybrid_ppo"]),
        DeclareLaunchArgument("headless", default_value="false"),
        DeclareLaunchArgument("start_delay_s", default_value="10.0"),
        DeclareLaunchArgument("emergency_at_s", default_value="-1.0",
                              description="emergency_reroute: seconds after start to inject the emergency (-1 = use the panel)"),
        DeclareLaunchArgument("speed", default_value="0.35"),
        DeclareLaunchArgument("static_obstacles", default_value="0",
                              description="number of random fixed boxes (0 = none)"),
        DeclareLaunchArgument("obstacle_seed", default_value="-1",
                              description="layout seed; -1 = a new random layout"),
        DeclareLaunchArgument("auto_tasks", default_value="false",
                              description="true = also submit the scenario's scripted tasks; false = orders only"),
        DeclareLaunchArgument("corridor_blocker", default_value="false",
                              description="emergency: true = also spawn the optional red corridor roadblock at 20 s"),
        DeclareLaunchArgument("history_file", default_value="task_history.md"),
        DeclareLaunchArgument("metrics_file", default_value="task_metrics.csv"),
        OpaqueFunction(function=setup),
    ])
