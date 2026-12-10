#!/usr/bin/env python3
"""obstacle_mover - walk the hospital's moving people along their fixed routes.

node scaffolding. The motion maths is in agent_model.py.

Two ways to move the people (parameter motion_mode)
    pose      (default) every tick this node tells Gazebo where each person must stand
              (service /world/<world>/set_pose_vector, one call for all people) and which way
              they face. It does not depend on physics or on the ros_gz_bridge.
    velocity  publishes a Twist on /model/<name>/cmd_vel (bridged by ros_gz_bridge) for the
              VelocityControl plugin in the model. Kept for comparison.
The robot's lidar sees the people like any other object in the scene.

Timing
    The schedule starts at t = 0 either automatically, `autostart_delay_s`
    seconds after this node starts, or when you call the start service:
        ros2 service call /obstacle_mover/start std_srvs/srv/Trigger
    Use the service (autostart_delay_s:=-1) to start the people at the same
    moment as the robot's mission. Then every run, and every algorithm, meets
    exactly the same obstacle motion.

Run with use_sim_time:=true (the launch file does this), so a paused or slow
simulation pauses or slows the people too.
"""
import math
import shutil
import subprocess
import threading

import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node
from std_srvs.srv import Trigger

from hospital_obstacles.agent_model import BODY_HEIGHT, build_agents, load_config


def _gz_pose_client():
    """Return (name, request(service, pose_list) -> bool) using the gz python bindings, or None."""
    for tr, ms in (("gz.transport13", "gz.msgs10"), ("gz.transport14", "gz.msgs11"),
                   ("gz.transport12", "gz.msgs9")):
        try:
            tmod = __import__(tr, fromlist=["Node"])
            pose_v = __import__(ms + ".pose_v_pb2", fromlist=["Pose_V"]).Pose_V
            boolean = __import__(ms + ".boolean_pb2", fromlist=["Boolean"]).Boolean
        except Exception:
            continue
        node = tmod.Node()

        def request(service, poses, node=node, pose_v=pose_v, boolean=boolean):
            msg = pose_v()
            for name, x, y, z, yaw in poses:
                q = msg.pose.add()
                q.name = name
                q.position.x, q.position.y, q.position.z = x, y, z
                q.orientation.z, q.orientation.w = math.sin(yaw / 2.0), math.cos(yaw / 2.0)
            ok, rep = node.request(service, msg, pose_v, boolean, 300)
            return bool(ok and rep.data)
        return "python " + tr, request
    return None


def _gz_pose_cli():
    """Fallback: the `gz service` command line tool (one process per call)."""
    if shutil.which("gz") is None:
        return None

    def request(service, poses):
        txt = " ".join(
            'pose { name: "%s" position { x: %.4f y: %.4f z: %.4f } orientation { z: %.5f w: %.5f } }'
            % (n, x, y, z, math.sin(yaw / 2.0), math.cos(yaw / 2.0)) for n, x, y, z, yaw in poses)
        r = subprocess.run(["gz", "service", "-s", service, "--reqtype", "gz.msgs.Pose_V",
                            "--reptype", "gz.msgs.Boolean", "--timeout", "400", "--req", txt],
                           capture_output=True, text=True, timeout=5)
        return "true" in r.stdout.lower()
    return "gz command line", request


class PoseWriter:
    """Sends the latest poses to Gazebo from a worker thread, so a slow call never blocks ROS.
    Only the newest set of poses is kept: if Gazebo is slower than the tick, old ones are dropped."""

    def __init__(self, world, log):
        self.service = f"/world/{world}/set_pose_vector"
        self.log = log
        found = _gz_pose_client() or _gz_pose_cli()
        if found is None:
            raise RuntimeError("neither the gz python bindings nor the `gz` command were found")
        self.how, self._request = found
        self._lock = threading.Condition()
        self._latest = None
        self.ok = self.fail = 0
        self._stop = False
        threading.Thread(target=self._run, daemon=True).start()

    def send(self, poses):
        with self._lock:
            self._latest = poses
            self._lock.notify()

    def _run(self):
        while True:
            with self._lock:
                while self._latest is None and not self._stop:
                    self._lock.wait(0.5)
                if self._stop:
                    return
                poses, self._latest = self._latest, None
            try:
                good = self._request(self.service, poses)
            except Exception as exc:                       # noqa: BLE001 - keep the thread alive
                good = False
                if self.fail == 0:
                    self.log(f"set_pose_vector call raised: {exc}")
            self.ok += good
            self.fail += (not good)

    def close(self):
        with self._lock:
            self._stop = True
            self._lock.notify()


class ObstacleMover(Node):
    def __init__(self):
        super().__init__("obstacle_mover")
        self.declare_parameter("config_file", "")
        self.declare_parameter("scenario", "dynamic")
        self.declare_parameter("fix_agent4", True)
        self.declare_parameter("autostart_delay_s", 10.0)   # negative = wait for the service
        self.declare_parameter("rate_hz", 20.0)
        self.declare_parameter("people_speed_scale", 1.0)    # 1.0 = speeds in agents yaml (up to 1.0 m/s); e.g. 0.5 = half
        self.declare_parameter("motion_mode", "pose")        # pose | velocity
        self.declare_parameter("world", "arc_hospital")
        self.declare_parameter("offset_x", 0.0)              # same offset the launch file spawned with
        self.declare_parameter("offset_y", 0.0)

        cfg = load_config(self.get_parameter("config_file").value)
        self.agents = build_agents(cfg, self.get_parameter("scenario").value,
                                   self.get_parameter("fix_agent4").value)
        self.dt = 1.0 / float(self.get_parameter("rate_hz").value)
        self.mode = str(self.get_parameter("motion_mode").value).lower()
        self.pubs, self.writer = {}, None
        if self.mode == "pose":
            try:
                self.writer = PoseWriter(self.get_parameter("world").value, self.get_logger().warn)
                self.get_logger().info(f"people move by teleporting with {self.writer.service} "
                                       f"({self.writer.how})")
            except RuntimeError as exc:
                self.get_logger().warn(f"pose mode unavailable ({exc}); falling back to velocity mode")
                self.mode = "velocity"
        if self.mode != "pose":
            self.pubs = {a.name: self.create_publisher(Twist, f"/model/{a.name}/cmd_vel", 10)
                         for a in self.agents}
        self.heading = {a.name: 0.0 for a in self.agents}
        self.next_report = None
        self.switched = False

        self.t_node = self.get_clock().now()
        self.t_start = None                                  # None = schedule not started
        self.create_service(Trigger, "~/start", self.on_start)
        self.create_timer(self.dt, self.tick)
        self.get_logger().info(
            f"scenario '{self.get_parameter('scenario').value}': {[a.name for a in self.agents]}; "
            "waiting to start")

    def begin(self, now):
        self.t_start = now
        self.get_logger().info("schedule started, t = 0")

    def on_start(self, request, response):
        if self.t_start is None:
            self.begin(self.get_clock().now())
            response.success, response.message = True, "started"
        else:
            response.success, response.message = False, "already running"
        return response

    def tick(self):
        now = self.get_clock().now()
        if now.nanoseconds == 0:
            return
        if self.t_node.nanoseconds == 0:
            self.t_node = now
        if self.t_start is None:
            delay = float(self.get_parameter("autostart_delay_s").value)
            if delay >= 0.0 and (now - self.t_node).nanoseconds * 1e-9 >= delay:
                self.begin(now)
            else:
                return
        k = max(0.05, float(self.get_parameter("people_speed_scale").value))
        t = (now - self.t_start).nanoseconds * 1e-9 * k           # slower people = slower schedule clock
        if self.mode == "pose":
            self.tick_pose(t)
            return
        for a in self.agents:
            vx, vy = a.velocity_over(t, self.dt * k)  # where it must be one tick from now
            cmd = Twist()
            cmd.linear.x = vx * k
            cmd.linear.y = vy * k
            self.pubs[a.name].publish(cmd)

    def tick_pose(self, t):
        ox = float(self.get_parameter("offset_x").value)
        oy = float(self.get_parameter("offset_y").value)
        poses = []
        for a in self.agents:
            x, y = a.position(t)
            vx, vy = a.velocity_over(t, self.dt)
            if math.hypot(vx, vy) > 1e-3:                         # face the way it walks
                self.heading[a.name] = math.atan2(vy, vx)
            poses.append((a.name, x + ox, y + oy, BODY_HEIGHT / 2.0 + 0.01, self.heading[a.name]))
        self.writer.send(poses)
        if self.next_report is None:
            self.next_report = t + 6.0
        elif t >= self.next_report:                               # tell the user if nothing arrives
            self.next_report = t + 30.0
            w = self.writer
            if w.ok == 0 and not self.switched:
                # nothing accepted: fall back to the velocity plugin so the people still move
                self.switched = True
                self.get_logger().error(
                    "Gazebo accepted no pose updates; switching to velocity mode (/model/<name>/cmd_vel). "
                    f"For the cause run: gz service -l | grep set_pose  (world param = '{self.get_parameter('world').value}')")
                self.pubs = {a.name: self.create_publisher(Twist, f"/model/{a.name}/cmd_vel", 10) for a in self.agents}
                self.mode = "velocity"
                self.next_report = t + 30.0
            elif w.ok == 0:
                self.get_logger().error(
                    f"{w.fail} pose updates sent, none accepted by Gazebo. Check that the world is "
                    f"named '{self.get_parameter('world').value}' (parameter world) and run: "
                    f"gz service -l | grep set_pose")
            else:
                self.get_logger().info(f"people moving: {w.ok} pose updates accepted, {w.fail} dropped")

    def stop_all(self):
        for pub in self.pubs.values():
            pub.publish(Twist())
        if self.writer is not None:
            self.writer.close()


def main(args=None):
    rclpy.init(args=args)
    node = ObstacleMover()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        try:
            node.stop_all()
        except Exception:
            pass
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
