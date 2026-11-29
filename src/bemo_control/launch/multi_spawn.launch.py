"""Launch 3 namespaced BEMO robots in the ARC Hospital Gazebo Harmonic world."""

import launch.logging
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


# Multi-robot fleet definitions: distinct body colors and non-overlapping
# staging poses near the main reception / lobby area of arc_hospital.sdf.
ROBOTS = [
    {
        'name': 'bemo_1',
        'rgba': '0.16 0.70 0.70 1',  # Teal
        'x': '1.5',
        'y': '7.0',
        'z': '0.02',
    },
    {
        'name': 'bemo_2',
        'rgba': '0.92 0.50 0.14 1',  # Orange
        'x': '2.8',
        'y': '7.7',
        'z': '0.02',
    },
    {
        'name': 'bemo_3',
        'rgba': '0.55 0.32 0.82 1',  # Purple
        'x': '2.8',
        'y': '6.3',
        'z': '0.02',
    },
]


def _chain_on_exit(target_action, next_actions, label):
    """Register an OnProcessExit handler that logs non-zero exits before continuing."""
    def _on_exit(event, _context):
        if event.returncode != 0:
            launch.logging.get_logger('multi_spawn').error(
                f'{label} exited with code {event.returncode}; '
                'continuing startup sequence.'
            )
        return list(next_actions)

    return RegisterEventHandler(
        OnProcessExit(
            target_action=target_action,
            on_exit=_on_exit,
        )
    )


def generate_launch_description():
    headless = LaunchConfiguration('headless')
    engine = LaunchConfiguration('render_engine')
    obstacle_scenario = LaunchConfiguration('obstacle_scenario')
    obstacle_autostart_delay = LaunchConfiguration('obstacle_autostart_delay_s')
    fix_agent4 = LaunchConfiguration('fix_agent4')

    pkg_share = FindPackageShare('bemo_control')
    xacro_path = PathJoinSubstitution([pkg_share, 'urdf', 'bemo.urdf.xacro'])
    multi_ctrl_config = PathJoinSubstitution(
        [pkg_share, 'config', 'bemo_controllers_multi.yaml']
    )

    gz_launch = PythonLaunchDescriptionSource(
        PathJoinSubstitution([
            FindPackageShare('ros_gz_sim'),
            'launch',
            'gz_sim.launch.py',
        ])
    )

    # Headless Gazebo Harmonic
    gz = IncludeLaunchDescription(
        gz_launch,
        launch_arguments={
            'gz_args': [
                PathJoinSubstitution([pkg_share, 'worlds', 'arc_hospital.sdf']),
                ' -r -s --render-engine-server ',
                engine,
            ]
        }.items(),
        condition=IfCondition(headless),
    )

    # Gazebo Harmonic with GUI
    gz_gui = IncludeLaunchDescription(
        gz_launch,
        launch_arguments={
            'gz_args': [
                PathJoinSubstitution([pkg_share, 'worlds', 'arc_hospital.sdf']),
                ' -r --render-engine ',
                engine,
                ' --render-engine-server ',
                engine,
            ]
        }.items(),
        condition=UnlessCondition(headless),
    )

    # Shared Gazebo -> ROS 2 bridge for simulation clock and all 6 LiDAR streams
    bridge_args = ['/clock@rosgraph_msgs/msg/Clock[gz.msgs.Clock']
    for robot in ROBOTS:
        name = robot['name']
        bridge_args.extend([
            f'/{name}/scan@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan',
            f'/{name}/scan_rear@sensor_msgs/msg/LaserScan[gz.msgs.LaserScan',
        ])

    bridge = Node(
        package='ros_gz_bridge',
        executable='parameter_bridge',
        name='fleet_gz_bridge',
        output='screen',
        arguments=bridge_args,
        parameters=[{'use_sim_time': True}],
    )

    # Spawn deterministic moving hospital staff after the third robot spawns
    dynamic_obstacles = IncludeLaunchDescription(
        PythonLaunchDescriptionSource(
            PathJoinSubstitution([
                FindPackageShare('hospital_obstacles'),
                'launch',
                'dynamic_obstacles.launch.py',
            ])
        ),
        launch_arguments={
            'scenario': obstacle_scenario,
            'autostart_delay_s': obstacle_autostart_delay,
            'fix_agent4': fix_agent4,
        }.items(),
    )

    actions = [
        DeclareLaunchArgument(
            'headless',
            default_value='false',
        ),
        DeclareLaunchArgument(
            'render_engine',
            default_value='ogre',
            choices=['ogre', 'ogre2'],
        ),
        DeclareLaunchArgument(
            'obstacle_scenario',
            default_value='dynamic',
            choices=['static', 'dynamic', 'high_traffic'],
            description='People scenario: static has none, dynamic has 3, high_traffic has 4',
        ),
        DeclareLaunchArgument(
            'obstacle_autostart_delay_s',
            default_value='5.0',
            description='Simulation seconds before people begin moving; negative waits for service',
        ),
        DeclareLaunchArgument(
            'fix_agent4',
            default_value='true',
            choices=['true', 'false'],
            description='No effect in the 24 x 14 m layout (routes are already clear)',
        ),
        gz,
        gz_gui,
        bridge,
    ]

    spawner_timeouts = [
        '--controller-manager-timeout', '30',
        '--switch-timeout', '20',
        '--service-call-timeout', '20',
    ]

    spawn_nodes = []
    joint_state_nodes = []
    diff_drive_nodes = []

    for robot in ROBOTS:
        name = robot['name']

        robot_description = ParameterValue(
            Command([
                'xacro ',
                xacro_path,
                f' robot_name:={name}',
                f" body_rgba:='{robot['rgba']}'",
                ' controller_config:=',
                multi_ctrl_config,
            ]),
            value_type=str,
        )

        state_publisher = Node(
            package='robot_state_publisher',
            executable='robot_state_publisher',
            namespace=name,
            output='screen',
            parameters=[{
                'robot_description': robot_description,
                'frame_prefix': f'{name}/',
                'use_sim_time': True,
            }],
        )

        spawn = Node(
            package='ros_gz_sim',
            executable='create',
            name=f'spawn_{name}',
            output='screen',
            arguments=[
                '-topic', f'/{name}/robot_description',
                '-world', 'arc_hospital',
                '-name', name,
                '-x', robot['x'],
                '-y', robot['y'],
                '-z', robot['z'],
            ],
        )

        joint_state = Node(
            package='controller_manager',
            executable='spawner',
            name=f'spawner_jsb_{name}',
            arguments=[
                'joint_state_broadcaster',
                '-c', f'/{name}/controller_manager',
                *spawner_timeouts,
            ],
            output='screen',
        )

        diff_drive = Node(
            package='controller_manager',
            executable='spawner',
            name=f'spawner_ddc_{name}',
            arguments=[
                'diff_drive_controller',
                '-c', f'/{name}/controller_manager',
                *spawner_timeouts,
                '--controller-ros-args',
                f'-r /{name}/diff_drive_controller/odom:=/{name}/odom',
            ],
            output='screen',
        )

        actions.append(state_publisher)
        spawn_nodes.append(spawn)
        joint_state_nodes.append(joint_state)
        diff_drive_nodes.append(diff_drive)

    # Sequence all Gazebo model spawns first (bemo_1 -> bemo_2 -> bemo_3 -> dynamic_obstacles),
    # then activate controllers sequentially (jsb_1 -> ddc_1 -> jsb_2 -> ddc_2 -> jsb_3 -> ddc_3)
    # once spawn_bemo_3 exits so Gazebo is not stalled on entity creation and spawners do not
    # contend on the controller_manager spawner lock.
    controller_steps = []
    for idx, robot in enumerate(ROBOTS):
        name = robot['name']
        controller_steps.append((joint_state_nodes[idx], f'spawner_jsb_{name}'))
        controller_steps.append((diff_drive_nodes[idx], f'spawner_ddc_{name}'))

    actions.append(spawn_nodes[0])

    for idx, robot in enumerate(ROBOTS):
        name = robot['name']
        if idx + 1 < len(ROBOTS):
            on_spawn_exit = [spawn_nodes[idx + 1]]
        else:
            on_spawn_exit = [dynamic_obstacles, controller_steps[0][0]]

        actions.append(
            _chain_on_exit(spawn_nodes[idx], on_spawn_exit, f'spawn_{name}')
        )

    for idx, (spawner_node, label) in enumerate(controller_steps):
        next_actions = (
            [controller_steps[idx + 1][0]]
            if idx + 1 < len(controller_steps)
            else []
        )
        actions.append(_chain_on_exit(spawner_node, next_actions, label))

    return LaunchDescription(actions)
