#!/usr/bin/env python3
"""Drive BEMO round every room automatically so SLAM Toolbox can build the map.

AI-ASSISTED (Claude).  Replaces manual teleop for the mapping step.

    # terminal 1: ros2 launch robot_workshop hospital_mapping.launch.py obstacle_scenario:=static rviz:=false
    # terminal 2: python3 tools/auto_map_tour.py
    # then: ros2 run nav2_map_server map_saver_cli -f src/bemo_control/maps/hospital_map --ros-args -p use_sim_time:=true

How it works: routes are planned with the workshop's own planner and controller on the
*designed* floor plan (tools/make_world_compact.py), but the robot's position always comes
from SLAM (TF map -> base_footprint), and it stops for anything the LiDAR sees in front.
Start it while BEMO is still on the dock (its spawn point), because the plan assumes map = world - (1.5, 7.0).
The tour runs with authorization 3 so that it can map ICU and the Operating Theatre too.
"""
import math
import os
import sys

import rclpy
from geometry_msgs.msg import Twist
from rclpy.node import Node
from rclpy.qos import qos_profile_sensor_data
from rclpy.time import Time
from sensor_msgs.msg import LaserScan
from tf2_ros import Buffer, TransformException, TransformListener

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, HERE)
import make_world_compact as mw                                   # noqa: E402
import offline_nav_check as onc                                    # noqa: E402
from robot_workshop.hospital_nav_core import Navigator, plan_route  # noqa: E402
from robot_workshop.motion import Pose                              # noqa: E402
from robot_workshop.scenario_core import scan_from_msg, scan_is_valid  # noqa: E402

OFFX, OFFY = mw.SPAWN


def room_centre(name):
    x0, x1, y0, y1, _ = mw.ROOMS[name]
    return ((x0 + x1) / 2 - OFFX, (y0 + y1) / 2 - OFFY)


# every room once, then back to the dock; the room-to-room openings are used where they are shorter
TOUR = ["Pharmacy", "Laboratory", "Emergency", "ICU", "Operating_Theatre", "Reception", "Ward"]


class Tour(Node):
    def __init__(self):
        super().__init__("auto_map_tour", parameter_overrides=[
            rclpy.parameter.Parameter("use_sim_time", rclpy.Parameter.Type.BOOL, True)])
        self.grid, self.info = onc.build_truth()
        self.tf = Buffer()
        self.tfl = TransformListener(self.tf, self)
        self.pub = self.create_publisher(Twist, "/cmd_vel", 10)
        self.create_subscription(LaserScan, "/scan", self.on_scan, qos_profile_sensor_data)
        self.scan = None
        self.front = float("inf")
        self.legs = [room_centre(n) for n in TOUR] + [(0.0, 0.0)]   # the dock is the map origin
        self.names = TOUR + ["dock"]
        self.leg = -1
        self.nav = Navigator(speed=0.25, lookahead=0.45, stop_distance=0.30, blocked_limit_s=20.0)
        self.mode = "next"
        self.spin_left = 0.0
        self.create_timer(0.05, self.tick)

    def on_scan(self, msg):
        now = self.get_clock().now().nanoseconds * 1e-9
        self.scan = scan_from_msg(msg, stamp=now)
        best = float("inf")
        for a, r in zip(self.scan.angles, self.scan.ranges):
            if abs(a) <= 0.4 and math.isfinite(r) and self.scan.range_min <= r <= self.scan.range_max:
                best = min(best, float(r))
        self.front = best

    def pose(self):
        try:
            t = self.tf.lookup_transform("map", "base_footprint", Time())
        except TransformException:
            return None
        q = t.transform.rotation
        yaw = math.atan2(2 * (q.w * q.z + q.x * q.y), 1 - 2 * (q.y * q.y + q.z * q.z))
        return Pose(t.transform.translation.x, t.transform.translation.y, yaw)

    def send(self, v, w):
        m = Twist()
        m.linear.x, m.angular.z = float(v), float(w)
        self.pub.publish(m)

    def tick(self):
        p = self.pose()
        if p is None:
            return
        now = self.get_clock().now().nanoseconds * 1e-9
        if not scan_is_valid(self.scan, now=now):
            self.send(0.0, 0.0)
            self.get_logger().warn("waiting for fresh valid /scan", throttle_duration_sec=2.0)
            return
        if self.mode == "next":
            self.leg += 1
            if self.leg >= len(self.legs):
                self.get_logger().info("TOUR_DONE")
                self.send(0.0, 0.0)
                raise SystemExit
            plan = plan_route(self.grid, self.info, (p.x, p.y), self.legs[self.leg], 0.40, authorization=3)
            if not plan["ok"]:
                self.get_logger().warn("no route to %s: %s" % (self.names[self.leg], plan["message"]))
                return
            self.nav.set_path(plan["path_xy"])
            self.get_logger().info("-> %s (%.1f m)" % (self.names[self.leg], len(plan["path_xy"]) * 0.05))
            self.mode = "drive"
        elif self.mode == "drive":
            v, w, st = self.nav.step(p, self.front)
            if st == "arrived":
                self.mode, self.spin_left = "spin", 9.0
                self.send(0.0, 0.0)
            elif st == "failed_blocked":
                self.get_logger().warn("blocked on the way to %s, skipping" % self.names[self.leg])
                self.mode = "next"
            else:
                self.send(v, w)
        elif self.mode == "spin":
            self.send(0.0, 0.7)          # full turn on the spot lets SLAM see the whole room
            self.spin_left -= 0.05
            if self.spin_left <= 0:
                self.send(0.0, 0.0)
                self.mode = "next"


def main():
    rclpy.init()
    node = Tour()
    try:
        rclpy.spin(node)
    except SystemExit:
        pass
    node.destroy_node()
    rclpy.shutdown()


if __name__ == "__main__":
    main()
