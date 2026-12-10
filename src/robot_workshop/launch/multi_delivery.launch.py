"""One-command launch for the multi-robot BEMO hospital delivery stack.

Starts the 3-robot Gazebo simulation (``bemo_control/multi_spawn.launch.py``),
a shared ``nav2_map_server`` on ``/map``, 3 namespaced ``nav2_amcl`` localizers
initialized at the exact map-frame dock poses, the ``fleet_node`` coordinator,
and optionally RViz2 with ``multi_bemo.rviz``.
"""

from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    OpaqueFunction,
    TimerAction,
)
from launch.conditions import IfCondition
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare

from robot_workshop.scenarios import OBSTACLE_SCENARIO

# Exact map-frame dock poses matching multi_spawn.launch.py (map = world - (1.5, 7.0)).
FLEET_DOCKS = (
    ("bemo_1", 0.0, 0.0, 0.0),
    ("bemo_2", 1.3, 0.7, 0.0),
    ("bemo_3", 1.3, -0.7, 0.0),
)


def _setup(context, *args, **kwargs):
    scenario = LaunchConfiguration("scenario").perform(context)
    if scenario not in OBSTACLE_SCENARIO:
        raise RuntimeError(f"scenario must be one of {sorted(OBSTACLE_SCENARIO)}")
    use_sim_time = ParameterValue(LaunchConfiguration("use_sim_time"), value_type=bool)
    bemo_share = FindPackageShare("bemo_control")

    multi_spawn = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution([bemo_share, "launch", "multi_spawn.launch.py"])
        ),
        launch_arguments={
            "headless": LaunchConfiguration("headless"),
            "render_engine": LaunchConfiguration("render_engine"),
            "obstacle_scenario": OBSTACLE_SCENARIO[scenario],
            "obstacle_autostart_delay_s": LaunchConfiguration("obstacle_autostart_delay_s"),
        }.items(),
    )

    map_server = Node(
        package="nav2_map_server",
        executable="map_server",
        name="map_server",
        output="screen",
        parameters=[{
            "use_sim_time": use_sim_time,
            "yaml_filename": LaunchConfiguration("map"),
        }],
    )

    map_lifecycle = Node(
        package="nav2_lifecycle_manager",
        executable="lifecycle_manager",
        name="lifecycle_manager_map",
        output="screen",
        parameters=[{
            "use_sim_time": use_sim_time,
            "autostart": True,
            "node_names": ["map_server"],
        }],
    )

    amcl_nodes = []
    for rid, init_x, init_y, init_yaw in FLEET_DOCKS:
        amcl = Node(
            package="nav2_amcl",
            executable="amcl",
            name="amcl",
            namespace=rid,
            output="screen",
            parameters=[{
                "use_sim_time": use_sim_time,
                "global_frame_id": "map",
                "odom_frame_id": f"{rid}/odom",
                "base_frame_id": f"{rid}/base_footprint",
                "scan_topic": f"/{rid}/scan",
                "map_topic": "/map",
                "set_initial_pose": True,
                "initial_pose.x": float(init_x),
                "initial_pose.y": float(init_y),
                "initial_pose.yaw": float(init_yaw),
            }],
        )
        amcl_lifecycle = Node(
            package="nav2_lifecycle_manager",
            executable="lifecycle_manager",
            name="lifecycle_manager_amcl",
            namespace=rid,
            output="screen",
            parameters=[{
                "use_sim_time": use_sim_time,
                "autostart": True,
                "node_names": ["amcl"],
            }],
        )
        amcl_nodes.extend([amcl, amcl_lifecycle])

    fleet_node = Node(
        package="robot_workshop",
        executable="fleet_node",
        name="fleet_coordinator",
        output="screen",
        parameters=[{
            "use_sim_time": use_sim_time,
            "algorithm": LaunchConfiguration("algorithm"),
            "controller": LaunchConfiguration("controller"),
            "speed": ParameterValue(LaunchConfiguration("speed"), value_type=float),
            "allocator": LaunchConfiguration("allocator"),
            "pso_swarm_size": ParameterValue(LaunchConfiguration("pso_swarm_size"), value_type=int),
            "pso_max_iter": ParameterValue(LaunchConfiguration("pso_max_iter"), value_type=int),
        }],
    )

    rviz = Node(
        package="rviz2",
        executable="rviz2",
        name="rviz2",
        output="screen",
        arguments=["-d", PathJoinSubstitution([bemo_share, "rviz", "multi_bemo.rviz"])],
        parameters=[{"use_sim_time": use_sim_time}],
        condition=IfCondition(LaunchConfiguration("rviz")),
    )

    return [
        multi_spawn,
        map_server,
        map_lifecycle,
        *amcl_nodes,
        TimerAction(period=12.0, actions=[fleet_node]),
        rviz,
    ]


def generate_launch_description() -> LaunchDescription:
    bemo_share = FindPackageShare("bemo_control")
    return LaunchDescription([
        DeclareLaunchArgument("use_sim_time", default_value="true"),
        DeclareLaunchArgument("headless", default_value="false"),
        DeclareLaunchArgument("render_engine", default_value="ogre", choices=["ogre", "ogre2"]),
        DeclareLaunchArgument(
            "scenario",
            default_value="dynamic",
            choices=["static", "dynamic", "high_traffic", "emergency", "emergency_reroute"],
        ),
        DeclareLaunchArgument("obstacle_autostart_delay_s", default_value="5.0"),
        DeclareLaunchArgument(
            "map",
            default_value=PathJoinSubstitution([bemo_share, "maps", "hospital_map.yaml"]),
            description="Absolute path to the saved hospital map YAML file",
        ),
        DeclareLaunchArgument("algorithm", default_value="astar8", choices=["astar", "dijkstra", "astar8", "dijkstra8"]),
        DeclareLaunchArgument("controller", default_value="pursuit", choices=["pursuit", "pid", "ddqn", "ppo", "hybrid_ddqn", "hybrid_ppo"]),
        DeclareLaunchArgument("speed", default_value="0.35"),
        DeclareLaunchArgument("allocator", default_value="pso", choices=["pso", "priority_distance"]),
        DeclareLaunchArgument("pso_swarm_size", default_value="24"),
        DeclareLaunchArgument("pso_max_iter", default_value="35"),
        DeclareLaunchArgument("rviz", default_value="true"),
        OpaqueFunction(function=_setup),
    ])
