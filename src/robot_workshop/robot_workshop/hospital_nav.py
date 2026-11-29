"""ROS 2 node: plan with your A*, drive BEMO there with your controller.

    ros2 run robot_workshop hospital_nav --ros-args -p place:=Laboratory -p use_sim_time:=true

It needs the simulation and SLAM Toolbox running: SLAM provides the /map topic
and the map -> base_footprint position.
"""

import math
from datetime import datetime
from pathlib import Path

import rclpy
from geometry_msgs.msg import PoseStamped, Twist
from nav_msgs.msg import OccupancyGrid
from nav_msgs.msg import Path as PathMsg
from rclpy.node import Node
from rclpy.qos import (DurabilityPolicy, QoSProfile, ReliabilityPolicy,
                       qos_profile_sensor_data)
from rclpy.time import Time
from sensor_msgs.msg import LaserScan
from tf2_ros import Buffer, TransformException, TransformListener

from .grid_tools import occupancy_to_numpy
from .hospital_nav_core import (PLACES, Navigator, find_place, plan_route,
                                save_run, summarize)
from .motion import Pose
from .scenario_core import scan_from_msg, scan_is_valid


class HospitalNav(Node):
    def __init__(self):
        super().__init__("hospital_nav")
        declare = self.declare_parameter
        declare("place", "")
        declare("goal_x", float("nan"))
        declare("goal_y", float("nan"))
        declare("speed", 0.20)
        declare("lookahead", 0.45)
        declare("robot_radius", 0.40)
        declare("unknown_is_obstacle", True)
        declare("controller", "pursuit")
        declare("goal_tolerance", 0.20)
        declare("stop_distance", 0.25)
        declare("timeout_s", 1500.0)
        declare("output_dir", str(Path.home() / "student_ws" / "runs"))

        self.done = False
        self.state = "wait"
        self.map_msg = None
        self.scan = None
        self.front_min = float("inf")
        self.trajectory = []
        self.t0 = 0.0
        self.goal_name = ""

        if not self.read_goal():
            self.done = True
            return

        self.nav = Navigator(
            speed=self.param("speed"), lookahead=self.param("lookahead"),
            controller=self.param("controller"), tolerance=self.param("goal_tolerance"),
            stop_distance=self.param("stop_distance"))

        map_qos = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE,
                             durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.create_subscription(OccupancyGrid, "/map", self.on_map, map_qos)
        self.create_subscription(LaserScan, "/scan", self.on_scan, qos_profile_sensor_data)
        self.cmd_pub = self.create_publisher(Twist, "/cmd_vel", 10)
        self.path_pub = self.create_publisher(PathMsg, "/planned_path", map_qos)
        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)
        self.create_timer(0.05, self.tick)

    def param(self, name):
        return self.get_parameter(name).value

    def read_goal(self):
        place = self.param("place")
        if place:
            xy = find_place(place)
            if xy is None:
                self.get_logger().error(
                    "unknown place '%s'. Known places: %s" % (place, ", ".join(PLACES)))
                return False
            self.goal_xy, self.goal_name = xy, place
            return True
        gx, gy = self.param("goal_x"), self.param("goal_y")
        if math.isnan(gx) or math.isnan(gy):
            self.get_logger().error(
                "no goal. Use -p place:=Laboratory or -p goal_x:=9.0 -p goal_y:=3.5")
            return False
        self.goal_xy, self.goal_name = (gx, gy), "x%.1f_y%.1f" % (gx, gy)
        return True

    # ---- inputs -----------------------------------------------------------
    def on_map(self, msg):
        self.map_msg = msg

    def on_scan(self, msg):
        now = self.get_clock().now().nanoseconds * 1e-9
        self.scan = scan_from_msg(msg, stamp=now)
        best = float("inf")
        for angle, distance in zip(self.scan.angles, self.scan.ranges):
            if (abs(angle) <= 0.4 and math.isfinite(distance)
                    and self.scan.range_min <= distance <= self.scan.range_max):
                best = min(best, float(distance))
        self.front_min = best

    def get_pose(self):
        try:
            t = self.tf_buffer.lookup_transform("map", "base_footprint", Time())
        except TransformException:
            return None
        q = t.transform.rotation
        yaw = math.atan2(2.0 * (q.w * q.z + q.x * q.y), 1.0 - 2.0 * (q.y * q.y + q.z * q.z))
        return Pose(t.transform.translation.x, t.transform.translation.y, yaw)

    # ---- outputs ----------------------------------------------------------
    def send(self, v, w):
        msg = Twist()
        msg.linear.x = float(v)
        msg.angular.z = float(w)
        self.cmd_pub.publish(msg)

    def stop_robot(self):
        try:
            for _ in range(3):
                self.send(0.0, 0.0)
        except Exception:
            pass

    def publish_path(self, path_xy):
        msg = PathMsg()
        msg.header.frame_id = "map"
        msg.header.stamp = self.get_clock().now().to_msg()
        for x, y in path_xy[::4]:
            pose = PoseStamped()
            pose.header = msg.header
            pose.pose.position.x = float(x)
            pose.pose.position.y = float(y)
            pose.pose.orientation.w = 1.0
            msg.poses.append(pose)
        self.path_pub.publish(msg)

    # ---- the control loop -------------------------------------------------
    def tick(self):
        if self.done:
            return
        now = self.get_clock().now().nanoseconds * 1e-9
        pose = self.get_pose()
        if self.state == "wait":
            if pose is None:
                self.get_logger().info(
                    "waiting for the map -> base_footprint position (is SLAM running?)",
                    throttle_duration_sec=3.0)
            elif self.map_msg is None:
                self.get_logger().info("waiting for /map (is SLAM running?)",
                                       throttle_duration_sec=3.0)
            elif not scan_is_valid(self.scan, now=now):
                self.stop_robot()
                self.get_logger().warn("waiting for valid /scan", throttle_duration_sec=2.0)
            else:
                self.start_run(pose, now)
            return

        if pose is None:
            self.stop_robot()
            self.get_logger().warn("lost the robot position", throttle_duration_sec=3.0)
            return
        if not scan_is_valid(self.scan, now=now):
            self.stop_robot()
            self.get_logger().warn("waiting for fresh valid /scan; stopping",
                                   throttle_duration_sec=2.0)
            return
        self.trajectory.append((now - self.t0, pose.x, pose.y, pose.theta))
        v, w, status = self.nav.step(pose, self.front_min)
        if status in ("arrived", "failed_blocked"):
            self.finish(status, now)
            return
        if now - self.t0 > self.param("timeout_s"):
            self.finish("timeout", now)
            return
        if status == "waiting_blocked":
            self.get_logger().warn("something is in front of the robot, waiting",
                                   throttle_duration_sec=2.0)
        self.send(v, w)
        left = math.hypot(self.nav.goal[0] - pose.x, self.nav.goal[1] - pose.y)
        self.get_logger().info("driving to %s: %.1f m to go" % (self.goal_name, left),
                               throttle_duration_sec=3.0)

    def start_run(self, pose, now):
        self.grid, self.info = occupancy_to_numpy(self.map_msg)
        result = plan_route(self.grid, self.info, (pose.x, pose.y), self.goal_xy,
                            self.param("robot_radius"), self.param("unknown_is_obstacle"))
        if not result["ok"]:
            self.get_logger().error("cannot plan: " + result["message"])
            self.done = True
            return
        self.blocked = result["blocked"]
        self.path_xy = result["path_xy"]
        self.nav.set_path(self.path_xy)
        self.publish_path(self.path_xy)
        self.get_logger().info(
            "route to %s found: %d points, A* expanded %d cells (start moved %.2f m, goal moved %.2f m)"
            % (self.goal_name, len(self.path_xy), result["expanded"],
               result["start_snap_m"], result["goal_snap_m"]))
        self.state = "follow"
        self.t0 = now

    def finish(self, status, now):
        self.stop_robot()
        settings = {
            "place": self.goal_name,
            "controller": self.param("controller"),
            "speed": self.param("speed"),
            "lookahead": self.param("lookahead"),
            "robot_radius_m": self.param("robot_radius"),
            "unknown_is_obstacle": self.param("unknown_is_obstacle"),
        }
        report = summarize(self.path_xy, self.trajectory, status, now - self.t0, settings)
        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        folder = Path(self.param("output_dir")) / ("%s_%s" % (stamp, self.goal_name))
        title = "%s: %s, goal error %.2f m" % (self.goal_name, status, report["goal_error_m"])
        save_run(folder, self.grid, self.info, self.blocked, self.path_xy,
                 self.trajectory, report, title)
        self.get_logger().info("finished: %s" % status)
        self.get_logger().info(
            "goal error %.2f m, drove %.1f m in %.0f s (simulation time), worst distance from route %.2f m"
            % (report["goal_error_m"], report["driven_distance_m"], report["duration_s"],
               report["max_cross_track_error_m"]))
        self.get_logger().info("results saved in " + str(folder))
        self.done = True


def main():
    rclpy.init()
    node = HospitalNav()
    try:
        while rclpy.ok() and not node.done:
            rclpy.spin_once(node, timeout_sec=0.1)
    except KeyboardInterrupt:
        pass
    finally:
        node.stop_robot()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
