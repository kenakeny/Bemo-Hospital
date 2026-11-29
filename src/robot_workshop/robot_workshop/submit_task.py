"""Command-line publisher for BEMO delivery tasks."""

import argparse
import json
import time

import rclpy
from rclpy.node import Node
from std_msgs.msg import String


def main(args=None):
    parser = argparse.ArgumentParser(description="Submit one BEMO hospital delivery")
    parser.add_argument("--id", required=True, dest="task_id")
    parser.add_argument("--priority", required=True, type=int,
                        help="larger numbers are more urgent")
    parser.add_argument("--authorization", type=int, default=1,
                        help="0 is unrestricted; otherwise higher levels grant more access")
    parser.add_argument("--destination", required=True)
    parser.add_argument("--pickup", default=None,
                        help="omit when BEMO already carries the item")
    parser.add_argument("--payload", default="medical item")
    parsed = parser.parse_args(args)
    task = {"id": parsed.task_id, "priority": parsed.priority,
            "authorization": parsed.authorization,
            "destination": parsed.destination, "payload": parsed.payload}
    if parsed.pickup:
        task["pickup"] = parsed.pickup

    rclpy.init()
    node = Node("submit_delivery_task")
    publisher = node.create_publisher(String, "/delivery_tasks", 10)
    deadline = time.monotonic() + 3.0
    while publisher.get_subscription_count() == 0 and time.monotonic() < deadline:
        rclpy.spin_once(node, timeout_sec=0.1)
    if publisher.get_subscription_count() == 0:
        node.get_logger().error("no delivery manager is listening on /delivery_tasks")
        node.destroy_node()
        rclpy.shutdown()
        return
    payload = json.dumps(task)
    publisher.publish(String(data=payload))
    node.get_logger().info("submitted " + payload)
    rclpy.spin_once(node, timeout_sec=0.25)
    node.destroy_node()
    rclpy.shutdown()
