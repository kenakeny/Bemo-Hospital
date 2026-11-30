"""Spawn the moving people of one scenario into the running Gazebo world and walk them.

AI-ASSISTED (Claude): launch scaffolding.

Start the hospital simulation FIRST, then in another terminal:
    ros2 launch hospital_obstacles dynamic_obstacles.launch.py scenario:=dynamic
Arguments
    scenario           static | dynamic | high_traffic     (default dynamic)
    fix_agent4         true | false                        (default true: avoids the Reception desk)
    offset_x/offset_y  shift if the Gazebo world's origin is not the hospital's
                       bottom-left corner                  (default 0, 0)
    motion_mode        pose (default, teleports people) | velocity (VelocityControl plugin)
    autostart_delay_s  seconds until the people start; negative = wait for
                       ros2 service call /obstacle_mover/start std_srvs/srv/Trigger
"""
import os
import tempfile

from ament_index_python.packages import get_package_share_directory
from launch import LaunchDescription
from launch.actions import DeclareLaunchArgument, LogInfo, OpaqueFunction
from launch.substitutions import LaunchConfiguration
from launch_ros.actions import Node

from hospital_obstacles.agent_model import bridge_yaml, build_agents, load_config, spawn_plan


def launch_setup(context, *args, **kwargs):
    share = get_package_share_directory("hospital_obstacles")
    arg = lambda name: LaunchConfiguration(name).perform(context)
    scenario = arg("scenario")
    fix = arg("fix_agent4").lower() in ("true", "1", "yes")
    offset = (float(arg("offset_x")), float(arg("offset_y")))
    delay = float(arg("autostart_delay_s"))
    mode = arg("motion_mode").lower()

    cfg_file = os.path.join(share, "config", "agents_24x14.yaml")
    agents = build_agents(load_config(cfg_file), scenario, fix)
    if not agents:
        return [LogInfo(msg=f"scenario '{scenario}' has no moving obstacles: nothing to spawn")]

    spawns = []
    for p in spawn_plan(agents, offset):
        spawns.append(Node(
            package="ros_gz_sim", executable="create", output="screen",
            arguments=["-file", os.path.join(share, "models", f"person_{p['kind']}.sdf"),
                       "-name", p["name"],
                       "-x", f"{p['x']:.3f}", "-y", f"{p['y']:.3f}", "-z", f"{p['z']:.3f}"]))

    nodes = [*spawns]
    if mode == "velocity":
        # One ROS -> Gazebo velocity topic per person, written to a temporary config file.
        fd, bridge_path = tempfile.mkstemp(prefix="hospital_obstacles_bridge_", suffix=".yaml")
        with os.fdopen(fd, "w") as f:
            f.write(bridge_yaml([a.name for a in agents]))
        bridge = Node(
            package="ros_gz_bridge",
            executable="parameter_bridge",
            name="obstacles_gz_bridge",
            output="screen",
            parameters=[{"config_file": bridge_path, "use_sim_time": True}],
        )
        nodes.insert(0, bridge)

    mover = Node(package="hospital_obstacles", executable="obstacle_mover", output="screen",
                 parameters=[{"config_file": cfg_file, "scenario": scenario, "fix_agent4": fix,
                              "autostart_delay_s": delay, "motion_mode": mode, "people_speed_scale": float(arg("people_speed")),
                              "world": arg("world"), "offset_x": offset[0], "offset_y": offset[1],
                              "use_sim_time": True}])
    nodes.append(mover)
    return nodes


def generate_launch_description():
    return LaunchDescription([
        DeclareLaunchArgument("scenario", default_value="dynamic",
                              description="static, dynamic or high_traffic"),
        DeclareLaunchArgument("fix_agent4", default_value="true",
                              description="true: agent 4 avoids the Reception desk"),
        DeclareLaunchArgument("offset_x", default_value="0.0"),
        DeclareLaunchArgument("offset_y", default_value="0.0"),
        DeclareLaunchArgument("autostart_delay_s", default_value="10.0",
                              description="negative: wait for the start service"),
        DeclareLaunchArgument("motion_mode", default_value="pose",
                              description="pose: teleport people each tick (reliable); velocity: VelocityControl plugin"),
        DeclareLaunchArgument("people_speed", default_value="1.0",
                              description="walking speed of the people as a fraction of the yaml speeds (1.0 = the slow speeds in agents_24x14.yaml)"),
        DeclareLaunchArgument("world", default_value="arc_hospital", description="Gazebo world name"),
        OpaqueFunction(function=launch_setup),
    ])
