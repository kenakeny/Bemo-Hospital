"""ROS task manager for BEMO hospital deliveries.

Tasks arrive as JSON on ``/delivery_tasks``.  Example::

    {"id":"routine-1", "priority":2, "authorization":1, "pickup":"Pharmacy",
     "destination":"Ward", "payload":"medication"}

A task with a larger priority number preempts the active task.  The interrupted
task keeps its pickup/delivery stage and returns to the heap.
"""

from __future__ import annotations

import csv
import json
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
from std_msgs.msg import Float32, String
from tf2_ros import Buffer, TransformException, TransformListener

from .grid_tools import occupancy_to_numpy
from .motion import Pose
from .scenario_core import MissionController, scan_from_msg, scan_is_valid
from .task_queue import DeliveryTask


class DeliveryManager(Node):
    """ROS wrapper around scenario_core.MissionController (all the logic is there)."""

    def __init__(self):
        super().__init__("delivery_manager")
        declare = self.declare_parameter
        declare("algorithm", "astar")           # astar | dijkstra | astar8 | dijkstra8
        declare("controller", "pursuit")        # pursuit | pid
        declare("smooth", False),
        declare("speed", 0.30),
        declare("lookahead", 0.70)      
        declare("robot_radius", 0.40)
        declare("unknown_is_obstacle", True)    # kept for compatibility; always true now
        declare("goal_tolerance", 0.20)
        declare("stop_distance", 0.50)
        declare("blocked_replan_s", 6.0)
        declare("max_replans", 6)
        declare("history_file", str(Path.cwd() / "task_history.md"))
        declare("metrics_file", str(Path.cwd() / "task_metrics.csv"))

        self.mc = None
        self.map_msg = None
        self.scan = None
        self.rear_scan = None
        self.completed_ids = set()

        map_qos = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE,
                             durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.create_subscription(String, "/delivery_tasks", self.on_task, 10)
        self.create_subscription(Float32, "/bemo_speed", self.on_speed, 10)       # control panel
        self.state_pub = self.create_publisher(String, "/bemo_state", 10)         # control panel
        self.create_subscription(OccupancyGrid, "/map", self.on_map, map_qos)
        self.create_subscription(LaserScan, "/scan", self.on_scan, qos_profile_sensor_data)
        self.create_subscription(LaserScan, "/scan_rear", self.on_rear_scan, qos_profile_sensor_data)
        self.cmd_pub = self.create_publisher(Twist, "/cmd_vel", 10)
        self.path_pub = self.create_publisher(PathMsg, "/planned_path", map_qos)
        self.status_pub = self.create_publisher(String, "/delivery_status", map_qos)
        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)
        self.create_timer(0.05, self.tick)
        self.create_timer(0.2, self.publish_state)
        self.ensure_history()
        self.publish_status("READY", "waiting for the map and for delivery tasks")
        self.get_logger().info("delivery manager ready (algorithm=%s, controller=%s); submit JSON on /delivery_tasks"
                               % (self.param("algorithm"), self.param("controller")))

    def param(self, name):
        return self.get_parameter(name).value

    # ---------------------------------------------------------------- history / status
    def ensure_history(self):
        path = Path(self.param("history_file")).expanduser()
        path.parent.mkdir(parents=True, exist_ok=True)
        if not path.exists():
            path.write_text(
                "# BEMO Delivery History\n\n"
                "Larger priority numbers are more urgent. This file is append-only.\n\n"
                "| Time | Event | Task | Priority | Payload | Pickup | Destination | Detail |\n"
                "|---|---|---|---:|---|---|---|---|\n",
                encoding="utf-8",
            )

    @staticmethod
    def clean_cell(value):
        return str(value).replace("|", "\\|").replace("\n", " ")

    def record(self, event, task, detail=""):
        row = [datetime.now().isoformat(timespec="seconds"), event,
               task.task_id if task else "-", task.priority if task else "-",
               task.payload if task else "-", (task.pickup or "—") if task else "-",
               task.destination if task else "-", detail]
        line = "| " + " | ".join(self.clean_cell(v) for v in row) + " |\n"
        with Path(self.param("history_file")).expanduser().open("a", encoding="utf-8") as f:
            f.write(line)
        self.publish_status(event, detail)

    def publish_status(self, event, detail=""):
        active = self.mc.active if self.mc else None
        data = {
            "event": event, "detail": detail,
            "active": None if active is None else {
                "id": active.task_id, "priority": active.priority,
                "authorization": active.authorization,
                "stage": active.stage, "target": active.target},
            "queued": [] if not self.mc else [
                {"id": t.task_id, "priority": t.priority, "authorization": t.authorization,
                 "stage": t.stage} for t in self.mc.queue.snapshot()],
            "completed": sorted(self.completed_ids),
        }
        self.status_pub.publish(String(data=json.dumps(data)))

    def write_metrics(self):
        rows = list(self.mc.metrics.values()) if self.mc else []
        if not rows:
            return

        path = Path(self.param("metrics_file")).expanduser()
        path.parent.mkdir(parents=True, exist_ok=True)

        # Collect ALL metric keys from every task.
        # Different tasks may contain additional metrics.
        fieldnames = list(dict.fromkeys(
            key
            for row in rows
            for key in row.keys()
        ))

        with path.open("w", newline="", encoding="utf-8") as f:
            writer = csv.DictWriter(
                f,
                fieldnames=fieldnames,
                extrasaction="ignore"
            )

            writer.writeheader()

            for row in rows:
                writer.writerow({
                    key: round(value, 2) if isinstance(value, float) else value
                    for key, value in row.items()
                })
    def on_event(self, t, event, task, detail):
        """Called by the MissionController for every event."""
        if event in ("ROUTE_PLANNED", "REPLANNED") and self.mc.nav is not None:
            self.publish_path(self.mc.nav.path)
        if event == "COMPLETED" and task:
            self.completed_ids.add(task.task_id)
        self.record(event, task, detail)
        self.get_logger().info("%s %s: %s" % (event, task.task_id if task else "-", detail))
        if event in ("COMPLETED", "FAILED", "ACCESS_DENIED"):
            self.write_metrics()

    # ---------------------------------------------------------------- inputs
    def on_task(self, msg):
        if self.mc is None:
            self.get_logger().warning("no map yet: task ignored, submit it again in a moment")
            self.publish_status("REJECTED", "no map yet")
            return
        try:
            task = DeliveryTask.from_dict(json.loads(msg.data))
        except (ValueError, TypeError, json.JSONDecodeError) as exc:
            self.get_logger().error("rejected delivery task: %s" % exc)
            self.publish_status("REJECTED", str(exc))
            return
        if self.mc.submit(task, self.now()):      # unknown place / denied / duplicate already emitted event
            self.publish_status("QUEUED", "task handled")

    def on_speed(self, msg):
        """Control panel speed slider: /bemo_speed (std_msgs/Float32, m/s)."""
        if self.mc is not None:
            self.mc.set_speed(msg.data)

    def totals(self):
        rows = list(self.mc.metrics.values())
        return {"distance_m": round(sum(r["distance_m"] for r in rows), 1),
                "replans": sum(r["replans"] for r in rows),
                "wait_s": round(sum(r["wait_s"] for r in rows), 1),
                "expanded": sum(r["expanded"] for r in rows)}

    def publish_state(self):
        """5 Hz snapshot for the control panel: pose, route, speed, active task and queue."""
        mc, pose = self.mc, getattr(self, "last_pose", None)
        if mc is None or pose is None:
            return
        active = mc.active
        data = {
            "t": round(self.now(), 2), "pose": [pose.x, pose.y, pose.theta],
            "speed": mc.speed, "state": mc.state, "algorithm": mc.algorithm,
            "controller": mc.controller,
            "path": [] if mc.nav is None or mc.nav.path is None else
                    [[round(float(x), 2), round(float(y), 2)] for x, y in mc.nav.path[::6]],
            "active": None if active is None else {"id": active.task_id, "priority": active.priority,
                                                   "stage": active.stage, "target": active.target,
                                                   "authorization": active.authorization},
            "metrics": self.totals(),
            "queued": [{"id": t.task_id, "priority": t.priority, "stage": t.stage,
                        "target": t.target} for t in mc.queue.snapshot()],
            "completed": sorted(self.completed_ids),
            "events": [list(e) for e in mc.events[-25:]],
        }
        self.state_pub.publish(String(data=json.dumps(data)))

    def on_map(self, msg):
        self.map_msg = msg
        if self.mc is None:
            grid, info = occupancy_to_numpy(msg)
            self.mc = MissionController(
                grid, info, algorithm=self.param("algorithm"), smooth=bool(self.param("smooth")),
                radius=self.param("robot_radius"), speed=self.param("speed"),
                lookahead=self.param("lookahead"), controller=self.param("controller"),
                tolerance=self.param("goal_tolerance"),
                stop_distance=self.param("stop_distance"),
                blocked_limit_s=self.param("blocked_replan_s"),
                max_replans=int(self.param("max_replans")), on_event=self.on_event)
            self.get_logger().info("map received: planning with %s" % self.param("algorithm"))

    def on_scan(self, msg):
        self.scan = scan_from_msg(msg, stamp=self.now())

    def on_rear_scan(self, msg):
        self.rear_scan = scan_from_msg(msg, stamp=self.now())

    def now(self):
        return self.get_clock().now().nanoseconds * 1e-9

    def get_pose(self):
        try:
            transform = self.tf_buffer.lookup_transform("map", "base_footprint", Time())
        except TransformException:
            return None
        q = transform.transform.rotation
        yaw = math.atan2(2.0 * (q.w * q.z + q.x * q.y),
                         1.0 - 2.0 * (q.y * q.y + q.z * q.z))
        return Pose(transform.transform.translation.x,
                    transform.transform.translation.y, yaw)

    ACCEL_UP, ACCEL_DOWN, ANG_ACCEL = 0.7, 2.0, 3.5          # m/s^2 gentle start, firm stop, rad/s^2

    def send(self, linear, angular, smooth=True):
        """Publish a velocity command through a slew-rate limiter so BEMO starts and turns smoothly
        (a stop request is still quick: 2 m/s^2).  AI-ASSISTED (Claude)."""
        now = self.now()
        dt = min(0.2, max(0.0, now - getattr(self, "_cmd_t", now)))
        self._cmd_t = now
        v0, w0 = getattr(self, "_cmd_v", 0.0), getattr(self, "_cmd_w", 0.0)
        if linear == 0.0 and angular == 0.0:
            smooth = False
        if smooth:
            up = self.ACCEL_UP * dt if abs(linear) > abs(v0) else self.ACCEL_DOWN * dt
            linear = v0 + max(-up, min(up, linear - v0))
            dw = self.ANG_ACCEL * dt
            angular = w0 + max(-dw, min(dw, angular - w0))
        self._cmd_v, self._cmd_w = float(linear), float(angular)
        msg = Twist()
        msg.linear.x = float(linear)
        msg.angular.z = float(angular)
        self.cmd_pub.publish(msg)

    def stop_robot(self):
        self.send(0.0, 0.0, smooth=False)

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

    def tick(self):
        if self.mc is None:
            return
        pose = self.get_pose()
        if pose is None:
            if self.mc.busy():
                self.stop_robot()
                self.get_logger().info("waiting for map->base_footprint", throttle_duration_sec=3.0)
            return
        self.last_pose = pose
        now = self.now()
        if not scan_is_valid(self.scan, now=now):
            if self.mc.busy() or self.mc.state != "idle":
                self.get_logger().warning("waiting for fresh valid /scan", throttle_duration_sec=2.0)
                self.stop_robot()
        v, w = self.mc.step(now, pose, self.scan, self.rear_scan)
        if self.mc.busy() or self.mc.state != "idle":
            self.send(v, w)

    def destroy_node(self):
        try:
            if rclpy.ok():
                self.stop_robot()
        except Exception:
            pass
        return super().destroy_node()


def main(args=None):
    rclpy.init(args=args)
    node = DeliveryManager()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
