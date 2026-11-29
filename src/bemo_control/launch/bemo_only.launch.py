from launch import LaunchDescription
from launch.actions import (
    IncludeLaunchDescription,
    RegisterEventHandler,
)
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, PathJoinSubstitution, FindExecutable

from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():

    package_share = FindPackageShare("bemo_control")

    # BEMO robot description
    xacro_file = PathJoinSubstitution([
        package_share,
        "urdf",
        "bemo.urdf.xacro"
    ])

    robot_description = ParameterValue(
        Command([
            FindExecutable(name="xacro"),
            " ",
            xacro_file
        ]),
        value_type=str
    )

    # Gazebo: empty world with OGRE rendering
    gazebo = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution([
                FindPackageShare("ros_gz_sim"),
                "launch",
                "gz_sim.launch.py"
            ])
        ),
        launch_arguments={
            "gz_args": (
                "-r --render-engine ogre "
                "--render-engine-server ogre empty.sdf"
            )
        }.items()
    )

    # Robot state publisher
    robot_state_publisher = Node(
        package="robot_state_publisher",
        executable="robot_state_publisher",
        parameters=[{
            "robot_description": robot_description,
            "use_sim_time": True
        }],
        output="screen"
    )

    # Spawn BEMO at the origin
    spawn_bemo = Node(
        package="ros_gz_sim",
        executable="create",
        arguments=[
            "-topic", "robot_description",
            "-name", "bemo",
            "-x", "0",
            "-y", "0",
            "-z", "0.02"
        ],
        output="screen"
    )

    # Gazebo -> ROS bridges
    bridge = Node(
        package="ros_gz_bridge",
        executable="parameter_bridge",
        arguments=[
            "/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock",
            "/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan",
            "/scan_rear@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan"
        ],
        output="screen"
    )

    # Joint state broadcaster
    joint_state_broadcaster = Node(
        package="controller_manager",
        executable="spawner",
        arguments=[
            "joint_state_broadcaster",
            "--controller-manager",
            "/controller_manager"
        ],
        output="screen"
    )

    # Differential drive controller
    diff_drive_controller = Node(
        package="controller_manager",
        executable="spawner",
        arguments=[
            "diff_drive_controller",
            "--controller-manager",
            "/controller_manager",
            "--controller-ros-args",
            "-r /diff_drive_controller/odom:=/odom"
        ],
        output="screen"
    )

    # Twist -> TwistStamped relay
    cmd_vel_relay = Node(
        package="arc_gazebo",
        executable="cmd_vel_relay.py",
        output="screen",
        parameters=[{
            "use_sim_time": True
        }]
    )

    # Start joint controller after BEMO spawns
    start_joint_controller = RegisterEventHandler(
        OnProcessExit(
            target_action=spawn_bemo,
            on_exit=[joint_state_broadcaster]
        )
    )

    # Start drive controller after joint broadcaster
    start_drive_controller = RegisterEventHandler(
        OnProcessExit(
            target_action=joint_state_broadcaster,
            on_exit=[diff_drive_controller]
        )
    )

    return LaunchDescription([
        gazebo,
        robot_state_publisher,
        bridge,
        spawn_bemo,
        cmd_vel_relay,
        start_joint_controller,
        start_drive_controller,
    ])
