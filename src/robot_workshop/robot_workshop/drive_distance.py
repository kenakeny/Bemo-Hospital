#!/usr/bin/env python3
"""Drive BEMO forward using odometry and LiDAR obstacle detection."""

import math
import time

import numpy as np
import rclpy

from rclpy.node import Node
from rclpy.clock import Clock, ClockType
from rclpy.qos import qos_profile_sensor_data

from geometry_msgs.msg import Twist
from nav_msgs.msg import Odometry
from sensor_msgs.msg import LaserScan


class DriveDistance(Node):

    def __init__(self):
        super().__init__("drive_distance")

        # Parameters
        self.declare_parameter("distance", 0.3)
        self.declare_parameter("speed", 0.05)
        self.declare_parameter("obstacle_distance", 0.45)
        self.declare_parameter("sensor_timeout", 2.0)

        self.distance = float(self.get_parameter("distance").value)
        self.speed = float(self.get_parameter("speed").value)
        self.obstacle_distance = float(
            self.get_parameter("obstacle_distance").value
        )
        self.sensor_timeout = float(
            self.get_parameter("sensor_timeout").value
        )

        if not (0 < self.distance <= 2000):
            raise ValueError("distance must be between 0 and 2000 m")

        if not (0 < self.speed <= 1):
            raise ValueError("speed must be between 0 and 1 m/s")

        # State
        self.start = None
        self.travelled = 0.0

        self.odom_time = -math.inf
        self.scan_time = -math.inf

        self.clear = False
        self.front_distance = math.inf

        self.done = False
        self.started = time.monotonic()
        self.last_log = 0.0

        # ROS publisher
        self.publisher = self.create_publisher(
            Twist,
            "/cmd_vel",
            10
        )

        # ROS subscribers
        self.create_subscription(
            Odometry,
            "/odom",
            self.odom_callback,
            qos_profile_sensor_data
        )

        self.create_subscription(
            LaserScan,
            "/scan",
            self.scan_callback,
            qos_profile_sensor_data
        )

        # Wall-clock timer (works even if Gazebo simulation time is slow)
        self.wall_clock = Clock(clock_type=ClockType.STEADY_TIME)

        self.create_timer(
            0.05,
            self.tick,
            clock=self.wall_clock
        )

        self.get_logger().info(
            f"DriveDistance started | "
            f"distance={self.distance} m | "
            f"speed={self.speed} m/s"
        )

    def odom_callback(self, msg):

        position = msg.pose.pose.position

        if self.start is None:
            self.start = (position.x, position.y)
            self.get_logger().info("Odometry received.")

        self.travelled = math.hypot(
            position.x - self.start[0],
            position.y - self.start[1]
        )

        self.odom_time = time.monotonic()

    def scan_callback(self, msg):
        ranges = np.asarray(msg.ranges, dtype=float)

        angles = (
            msg.angle_min
            + np.arange(len(ranges)) * msg.angle_increment
        )

        forward = np.abs(angles) < 0.45
        front_ranges = ranges[forward]

        if len(front_ranges) == 0:
            self.clear = False
            self.front_distance = math.nan
            self.scan_time = time.monotonic()
            return

        valid = (
            np.isposinf(front_ranges)
            | (
                np.isfinite(front_ranges)
                & (front_ranges >= msg.range_min)
                & (front_ranges <= msg.range_max)
            )
        )

        valid_fraction = np.mean(valid)

        if valid_fraction < 0.7:
            self.clear = False
            self.front_distance = math.nan
        else:
            valid_ranges = front_ranges[valid]
            self.front_distance = float(np.min(valid_ranges))
            self.clear = self.front_distance > self.obstacle_distance

        self.scan_time = time.monotonic()
    
    def tick(self):

        now = time.monotonic()
        command = Twist()

        # Completed requested distance
        if self.travelled >= self.distance:
            if not self.done:
                self.get_logger().info(
                    f"Completed! Travelled {self.travelled:.3f} m"
                )
            self.done = True

        # Overall timeout
        if now - self.started > 60 and not self.done:
            self.get_logger().error(
                "Timed out after 60 seconds."
            )
            self.done = True

        odom_fresh = (
            now - self.odom_time < self.sensor_timeout
        )

        scan_fresh = (
            now - self.scan_time < self.sensor_timeout
        )

        # Move only with fresh sensors and a clear path
        if (
            not self.done
            and odom_fresh
            and scan_fresh
            and self.clear
        ):
            command.linear.x = self.speed

        # Print status once per second
        if not self.done and now - self.last_log >= 1.0:

            self.last_log = now

            if not odom_fresh:
                reason = "WAITING FOR ODOMETRY"

            elif not scan_fresh:
                reason = "WAITING FOR LIDAR"

            elif not self.clear:
                reason = (
                    f"BLOCKED / INVALID LIDAR "
                    f"(front={self.front_distance:.2f} m)"
                )

            else:
                reason = "MOVING"

            self.get_logger().info(
                f"{reason} | "
                f"distance={self.travelled:.3f}/{self.distance:.3f} m | "
                f"cmd_vel={command.linear.x:.3f} m/s"
            )

        self.publisher.publish(command)


def main(args=None):

    rclpy.init(args=args)

    node = DriveDistance()

    try:
        while rclpy.ok() and not node.done:
            rclpy.spin_once(node, timeout_sec=0.1)

    except KeyboardInterrupt:
        pass

    finally:
        if rclpy.ok():
            node.publisher.publish(Twist())

        node.destroy_node()

        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
