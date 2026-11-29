"""Launch the hospital simulation localized against a previously saved map."""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    use_sim_time = LaunchConfiguration("use_sim_time")
    simulator = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(PathJoinSubstitution(
            [FindPackageShare("bemo_control"), "launch", "spawn.launch.py"])),
        launch_arguments={
            "headless": LaunchConfiguration("headless"),
            "obstacle_scenario": LaunchConfiguration("obstacle_scenario"),
        }.items(),
    )
    map_server = Node(
        package="nav2_map_server", executable="map_server", name="map_server",
        output="screen", parameters=[{
            "use_sim_time": use_sim_time,
            "yaml_filename": LaunchConfiguration("map"),
        }],
    )
    amcl = Node(
        package="nav2_amcl", executable="amcl", name="amcl", output="screen",
        parameters=[{
            "use_sim_time": use_sim_time,
            "base_frame_id": "base_footprint",
            "odom_frame_id": "odom",
            "global_frame_id": "map",
            "scan_topic": "/scan",
            "set_initial_pose": True,
            "initial_pose.x": 0.0,
            "initial_pose.y": 0.0,
            "initial_pose.yaw": 0.0,
        }],
    )
    lifecycle = Node(
        package="nav2_lifecycle_manager", executable="lifecycle_manager",
        name="lifecycle_manager_localization", output="screen",
        parameters=[{
            "use_sim_time": use_sim_time,
            "autostart": True,
            "node_names": ["map_server", "amcl"],
        }],
    )
    return LaunchDescription([
        DeclareLaunchArgument("use_sim_time", default_value="true"),
        DeclareLaunchArgument("headless", default_value="false"),
        DeclareLaunchArgument("obstacle_scenario", default_value="static",
                              choices=["static", "dynamic", "high_traffic"]),
        DeclareLaunchArgument(
            "map",
            default_value=PathJoinSubstitution(
                [FindPackageShare("bemo_control"), "maps", "hospital_map.yaml"]),
            description="Absolute path to the saved map YAML file",
        ),
        simulator, map_server, amcl, lifecycle,
    ])
