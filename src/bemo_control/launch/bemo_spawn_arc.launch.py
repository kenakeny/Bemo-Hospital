"""Launch BEMO following ARC Lab 2 simulation.launch.py sequencing."""
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, IncludeLaunchDescription, RegisterEventHandler
from launch.conditions import IfCondition, UnlessCondition
from launch.event_handlers import OnProcessExit
from launch.launch_description_sources import PythonLaunchDescriptionSource
from launch.substitutions import Command, LaunchConfiguration, PathJoinSubstitution
from launch_ros.actions import Node
from launch_ros.parameter_descriptions import ParameterValue
from launch_ros.substitutions import FindPackageShare


def generate_launch_description():
    headless = LaunchConfiguration('headless')
    engine = LaunchConfiguration('render_engine')
    pkg_share = FindPackageShare('bemo_control')
    robot_description = ParameterValue(
        Command(['xacro ', PathJoinSubstitution([pkg_share, 'urdf', 'bemo.urdf.xacro'])]),
        value_type=str,
    )
    gz_launch = PythonLaunchDescriptionSource(PathJoinSubstitution(
        [FindPackageShare('ros_gz_sim'), 'launch', 'gz_sim.launch.py']))
    gz = IncludeLaunchDescription(
        gz_launch,
        launch_arguments={'gz_args': ['empty.sdf -r -s --render-engine-server ', engine]}.items(),
        condition=IfCondition(headless),
    )
    gz_gui = IncludeLaunchDescription(
        gz_launch,
        launch_arguments={'gz_args': ['empty.sdf -r --render-engine-server ', engine]}.items(),
        condition=UnlessCondition(headless),
    )
    state_publisher = Node(
        package='robot_state_publisher', executable='robot_state_publisher',
        output='screen', parameters=[{'robot_description': robot_description, 'use_sim_time': True}],
    )
    spawn = Node(
        package='ros_gz_sim', executable='create', output='screen',
        arguments=['-topic', 'robot_description', '-world', 'empty',
                   '-name', 'bemo', '-x', '0', '-y', '0', '-z', '0.76'],
    )
    bridge = Node(
        package='ros_gz_bridge', executable='parameter_bridge', output='screen',
        arguments=[
            '/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock',
            '/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan',
            '/scan_rear@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan',
        ],
        parameters=[{'use_sim_time': True}],
    )
    joint_state = Node(
        package='controller_manager', executable='spawner',
        arguments=['joint_state_broadcaster'], output='screen',
    )
    diff_drive = Node(
        package='controller_manager', executable='spawner', output='screen',
        arguments=['diff_drive_controller', '--controller-ros-args',
                   '-r /diff_drive_controller/odom:=/odom'],
    )
    # Reuse the university tutorial's Twist -> TwistStamped relay.
    cmd_vel_relay = Node(
        package='arc_gazebo', executable='cmd_vel_relay.py', output='screen',
        parameters=[{'use_sim_time': True}],
    )
    return LaunchDescription([
        DeclareLaunchArgument('headless', default_value='false'),
        DeclareLaunchArgument('render_engine', default_value='ogre2', choices=['ogre', 'ogre2']),
        gz, gz_gui, state_publisher, bridge, spawn, cmd_vel_relay,
        RegisterEventHandler(OnProcessExit(target_action=spawn, on_exit=[joint_state])),
        RegisterEventHandler(OnProcessExit(target_action=joint_state, on_exit=[diff_drive])),
    ])
