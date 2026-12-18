"""Launch BEMO following ARC Lab 2 simulation.launch.py sequencing."""

from launch import LaunchDescription
from launch.actions import (
    DeclareLaunchArgument,
    IncludeLaunchDescription,
    RegisterEventHandler,
)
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
    obstacle_scenario = LaunchConfiguration('obstacle_scenario')
    obstacle_autostart_delay = LaunchConfiguration('obstacle_autostart_delay_s')
    fix_agent4 = LaunchConfiguration('fix_agent4')

    pkg_share = FindPackageShare('bemo_control')

    robot_description = ParameterValue(
        Command([
            'xacro ',
            PathJoinSubstitution([
                pkg_share,
                'urdf',
                'bemo.urdf.xacro'
            ])
        ]),
        value_type=str,
    )

    gz_launch = PythonLaunchDescriptionSource(
        PathJoinSubstitution([
            FindPackageShare('ros_gz_sim'),
            'launch',
            'gz_sim.launch.py'
        ])
    )

    # Headless Gazebo
    gz = IncludeLaunchDescription(
        gz_launch,
        launch_arguments={
            'gz_args': [
                PathJoinSubstitution([pkg_share, 'worlds', 'arc_hospital.sdf']),
                ' -r -s --render-engine-server ',
                engine
            ]
        }.items(),
        condition=IfCondition(headless),
    )

    # Gazebo with GUI — OGRE for both GUI and server
    gz_gui = IncludeLaunchDescription(
        gz_launch,
        launch_arguments={
            'gz_args': [
                PathJoinSubstitution([pkg_share, 'worlds', 'arc_hospital.sdf']),
                ' -r --render-engine ',
                engine,
                ' --render-engine-server ',
                engine
            ]
        }.items(),
        condition=UnlessCondition(headless),
    )

    state_publisher = Node(
        package='robot_state_publisher',
        executable='robot_state_publisher',
        output='screen',
        parameters=[{
            'robot_description': robot_description,
            'use_sim_time': True
        }],
    )

    spawn = Node(
        package='ros_gz_sim',
        executable='create',
        output='screen',
        arguments=[
            '-topic', 'robot_description',
            '-world', 'arc_hospital',
            '-name', 'bemo',
            '-x', '1.5',
            '-y', '7.0',
            '-z', '0.02'
        ],
    )

    bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        output='screen',
        arguments=[
            '/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock',
    '/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan',
            '/scan_rear@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan',

        ],
        parameters=[{'use_sim_time': True}],
    )

    joint_state = Node(
        package='controller_manager',
        executable='spawner',
        arguments=['joint_state_broadcaster'],
        output='screen',
    )

    diff_drive = Node(
        package='controller_manager',
        executable='spawner',
        arguments=[
            'diff_drive_controller',
            '--controller-ros-args',
            '-r /diff_drive_controller/odom:=/odom'
        ],
    )

    # Twist -> TwistStamped relay for diff_drive_controller
    cmd_vel_relay = Node(
        package='bemo_control',
        executable='cmd_vel_relay.py',
        output='screen',
        parameters=[{'use_sim_time': True}],
    )

    # Spawn deterministic moving people after Gazebo has created BEMO.  Keeping
    # the people in their own package lets the same hospital world be exercised
    # with no traffic, normal traffic, or the six-person high-traffic scenario.
    dynamic_obstacles = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution([
                FindPackageShare('hospital_obstacles'),
                'launch',
                'dynamic_obstacles.launch.py'
            ])
        ),
        launch_arguments={
            'scenario': obstacle_scenario,
            'autostart_delay_s': obstacle_autostart_delay,
            'fix_agent4': fix_agent4,
        }.items(),
    )

    return LaunchDescription([

        DeclareLaunchArgument(
            'headless',
            default_value='false'
        ),

        DeclareLaunchArgument(
            'render_engine',
            default_value='ogre',
            choices=['ogre', 'ogre2']
        ),

        DeclareLaunchArgument(
            'obstacle_scenario',
            default_value='dynamic',
            choices=['static', 'dynamic', 'high_traffic'],
            description='People scenario: static has none, dynamic has 3, high_traffic has 4'
        ),

        DeclareLaunchArgument(
            'obstacle_autostart_delay_s',
            default_value='5.0',
            description='Simulation seconds before people begin moving; negative waits for service'
        ),

        DeclareLaunchArgument(
            'fix_agent4',
            default_value='true',
            choices=['true', 'false'],
            description='No effect in the 24 x 14 m layout (routes are already clear)'
        ),

        gz,
        gz_gui,
        state_publisher,
        bridge,
        spawn,
        cmd_vel_relay,

        RegisterEventHandler(
            OnProcessExit(
                target_action=spawn,
                on_exit=[joint_state, dynamic_obstacles]
            )
        ),

        RegisterEventHandler(
            OnProcessExit(
                target_action=joint_state,
                on_exit=[diff_drive]
            )
        ),
    ])
