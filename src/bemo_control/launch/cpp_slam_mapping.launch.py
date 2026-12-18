"""Launch the hospital, C++17/rclcpp BEMO SLAM node, and automatic measurement collection."""

from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, TimerAction
from launch.conditions import IfCondition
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
    slam = Node(
        package="bemo_control",
        executable="bemo_slam_node",
        name="bemo_cpp_slam",
        output="screen",
        parameters=[{
            "use_sim_time": use_sim_time,
            "do_match": LaunchConfiguration("do_match"),
            "publish_period_s": LaunchConfiguration("publish_period_s"),
        }],
    )
    metrics = Node(
        package="robot_workshop",
        executable="slam_metrics",
        output="screen",
        parameters=[{
            "use_sim_time": use_sim_time,
            "output_dir": LaunchConfiguration("metrics_dir"),
            "sample_period_s": LaunchConfiguration("sample_period_s"),
        }],
    )
    rviz = Node(
        package="rviz2",
        executable="rviz2",
        name="rviz2",
        output="screen",
        condition=IfCondition(LaunchConfiguration("rviz")),
        arguments=["-d", PathJoinSubstitution(
            [FindPackageShare("bemo_control"), "rviz", "slam.rviz"])],
        parameters=[{"use_sim_time": use_sim_time}],
    )
    return LaunchDescription([
        DeclareLaunchArgument("use_sim_time", default_value="true"),
        DeclareLaunchArgument("headless", default_value="false"),
        DeclareLaunchArgument("rviz", default_value="true",
                              description="Open the course SLAM RViz configuration"),
        DeclareLaunchArgument("obstacle_scenario", default_value="static",
                              choices=["static", "dynamic", "high_traffic"]),
        DeclareLaunchArgument("do_match", default_value="true",
                              description="Enable correlative scan matching in bemo_slam_node"),
        DeclareLaunchArgument("publish_period_s", default_value="1.0",
                              description="OccupancyGrid publish period in seconds"),
        DeclareLaunchArgument("metrics_dir", default_value="slam_results"),
        DeclareLaunchArgument("sample_period_s", default_value="1.0"),
        simulator,
        TimerAction(period=5.0, actions=[slam, metrics, rviz]),
    ])
