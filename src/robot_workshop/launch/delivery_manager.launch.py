from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("history_file", default_value="task_history.md"),
        DeclareLaunchArgument("unknown_is_obstacle", default_value="true",
                              choices=["true", "false"]),
        Node(
            package="robot_workshop",
            executable="delivery_manager",
            output="screen",
            parameters=[{
                "history_file": LaunchConfiguration("history_file"),
                "unknown_is_obstacle": LaunchConfiguration("unknown_is_obstacle"),
                "use_sim_time": True,
            }],
        ),
    ])
