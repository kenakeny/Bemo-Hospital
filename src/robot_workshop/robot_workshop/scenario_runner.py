"""Publishes the delivery tasks of one test scenario on /delivery_tasks at the right times.

    ros2 run robot_workshop scenario_runner --ros-args -p scenario:=emergency -p use_sim_time:=true
"""

import json

import rclpy
from rclpy.node import Node
from std_msgs.msg import String

from .scenarios import EMERGENCY_DEFAULT, SCENARIO_TASKS


class ScenarioRunner(Node):
    def __init__(self):
        super().__init__("scenario_runner")
        self.declare_parameter("scenario", "static")
        self.declare_parameter("start_delay_s", 5.0)
        self.declare_parameter("emergency_at_s", -1.0)     # >= 0: inject the default emergency then
        name = self.get_parameter("scenario").value
        if name not in SCENARIO_TASKS:
            raise SystemExit("scenario must be one of %s" % sorted(SCENARIO_TASKS))
        self.name = name
        tasks = list(SCENARIO_TASKS[name])
        at = float(self.get_parameter("emergency_at_s").value)
        if at >= 0.0:
            tasks.append((at, dict(EMERGENCY_DEFAULT)))
        self.pending = sorted(tasks, key=lambda e: e[0])
        self.pub = self.create_publisher(String, "/delivery_tasks", 10)
        self.t0 = None
        self.create_timer(0.5, self.tick)
        self.get_logger().info("scenario '%s': %d tasks" % (name, len(self.pending)))

    def tick(self):
        if self.pub.get_subscription_count() == 0:
            return                                  # delivery manager not up yet
        now = self.get_clock().now().nanoseconds * 1e-9
        if now == 0.0:
            return                                  # waiting for /clock (use_sim_time)
        if self.t0 is None:
            self.t0 = now + float(self.get_parameter("start_delay_s").value)
        while self.pending and self.pending[0][0] + self.t0 <= now:
            task = self.pending.pop(0)[1]
            self.pub.publish(String(data=json.dumps(task)))
            self.get_logger().info("submitted %s" % task["id"])
        if not self.pending:
            self.get_logger().info("all tasks of '%s' submitted" % self.name)
            raise SystemExit(0)


def main(args=None):
    rclpy.init(args=args)
    node = ScenarioRunner()
    try:
        rclpy.spin(node)
    except (KeyboardInterrupt, SystemExit):
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()
