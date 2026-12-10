"""ROS 2 multi-robot fleet coordinator wrapping ``swarm_core.SwarmFleet``.

Subscribes to ``/map``, ``/delivery_tasks``, and per-robot LiDAR scans, runs the
PSO task allocator and 3-layer peer safety guard, drives each robot via
``/{rid}/cmd_vel``, and publishes shared swarm telemetry and RViz2 markers on
``/fleet/*``.
"""

from __future__ import annotations

import json
import math
from typing import Any

import rclpy
from geometry_msgs.msg import Point, PoseStamped, TwistStamped
from nav_msgs.msg import OccupancyGrid
from nav_msgs.msg import Path as PathMsg
from rclpy.node import Node
from rclpy.qos import (
    DurabilityPolicy,
    QoSProfile,
    ReliabilityPolicy,
    qos_profile_sensor_data,
)
from rclpy.time import Time
from sensor_msgs.msg import LaserScan
from std_msgs.msg import Float32, String
from tf2_ros import Buffer, TransformException, TransformListener
from visualization_msgs.msg import Marker, MarkerArray

from .grid_tools import occupancy_to_numpy
from .hospital_nav_core import DEFAULT_ALGORITHM
from .motion import Pose, slew
from .restricted_zones import RESTRICTED_ZONES
from .scenario_core import Scan, scan_from_msg, scan_is_valid
from .swarm_core import (
    ALLOCATORS,
    DEFAULT_DOCK_POSES,
    DEFAULT_ROBOT_IDS,
    ROBOT_COLORS,
    SwarmFleet,
    make_scheduler,
)
from .task_queue import DeliveryTask


class FleetCoordinator(Node):
    """ROS 2 Node bridging ``SwarmFleet`` to namespaced BEMO robots and ``/fleet/*``."""

    def __init__(self) -> None:
        super().__init__("fleet_coordinator")

        self.declare_parameter("robot_ids", list(DEFAULT_ROBOT_IDS))
        self.declare_parameter("algorithm", DEFAULT_ALGORITHM)
        self.declare_parameter("controller", "pursuit")
        self.declare_parameter("speed", 0.35)
        self.declare_parameter("lookahead", 0.50)
        self.declare_parameter("robot_radius", 0.40)
        self.declare_parameter("goal_tolerance", 0.20)
        self.declare_parameter("stop_distance", 0.50)
        self.declare_parameter("allocator", "pso")
        self.declare_parameter("pso_swarm_size", 24)
        self.declare_parameter("pso_max_iter", 35)

        raw_ids = self.param("robot_ids")
        self.robot_ids: tuple[str, ...] = tuple(str(r) for r in raw_ids)

        self.fleet: SwarmFleet | None = None
        self._want_speed: float | None = None
        self.scans: dict[str, Scan | None] = {rid: None for rid in self.robot_ids}
        self.rear_scans: dict[str, Scan | None] = {rid: None for rid in self.robot_ids}
        self._cmd_state: dict[str, tuple[float, float, float]] = {}
        self._zero_sent_at: dict[str, float] = {}
        self._last_path_sig: dict[str, tuple[int, int] | None] = {
            rid: None for rid in self.robot_ids
        }
        self._published_assignment_idx: int = 0

        transient_qos = QoSProfile(
            depth=1,
            reliability=ReliabilityPolicy.RELIABLE,
            durability=DurabilityPolicy.TRANSIENT_LOCAL,
        )
        assignments_qos = QoSProfile(
            depth=20,
            reliability=ReliabilityPolicy.RELIABLE,
            durability=DurabilityPolicy.TRANSIENT_LOCAL,
        )
        status_qos = QoSProfile(
            depth=10,
            reliability=ReliabilityPolicy.RELIABLE,
            durability=DurabilityPolicy.TRANSIENT_LOCAL,
        )

        # Shared subscriptions
        self.create_subscription(OccupancyGrid, "/map", self.on_map, transient_qos)
        self.create_subscription(String, "/delivery_tasks", self.on_task, 10)
        self.create_subscription(Float32, "/bemo_speed", self.on_speed, 10)

        # Per-robot subscriptions & publishers
        self.cmd_pubs: dict[str, Any] = {}
        self.path_pubs: dict[str, Any] = {}
        for rid in self.robot_ids:
            self.create_subscription(
                LaserScan,
                f"/{rid}/scan",
                lambda msg, r=rid: self.on_scan(r, msg),
                qos_profile_sensor_data,
            )
            self.create_subscription(
                LaserScan,
                f"/{rid}/scan_rear",
                lambda msg, r=rid: self.on_rear_scan(r, msg),
                qos_profile_sensor_data,
            )
            # publish TwistStamped directly to diff_drive_controller instead of spawning
            # 3 cmd_vel_relay nodes (those burned ~105% CPU in WSL listening to 1kHz /clock)
            self.cmd_pubs[rid] = self.create_publisher(
                TwistStamped, f"/{rid}/diff_drive_controller/cmd_vel", 10
            )
            self.path_pubs[rid] = self.create_publisher(
                PathMsg, f"/{rid}/planned_path", transient_qos
            )

        # Shared swarm comms publishers
        self.state_pub = self.create_publisher(String, "/fleet/state", 10)
        self.assignments_pub = self.create_publisher(
            String, "/fleet/assignments", assignments_qos
        )
        self.reservations_pub = self.create_publisher(String, "/fleet/reservations", 10)
        self.status_pub = self.create_publisher(String, "/fleet/status", status_qos)
        self.markers_pub = self.create_publisher(MarkerArray, "/fleet/markers", 10)

        self.tf_buffer = Buffer()
        self.tf_listener = TransformListener(self.tf_buffer, self)

        # Timers: 20 Hz control loop, 5 Hz state & reservations, 2 Hz RViz markers
        self.create_timer(0.05, self.tick)
        self.create_timer(0.20, self.publish_fleet_comms)
        self.create_timer(0.50, self.publish_markers)

        self.publish_status("READY", "waiting for /map and /delivery_tasks")
        self.get_logger().info(
            "fleet_coordinator ready for robots=%s (allocator=%s, algorithm=%s, controller=%s)"
            % (list(self.robot_ids), self.param("allocator"), self.param("algorithm"), self.param("controller"))
        )

    def param(self, name: str) -> Any:
        return self.get_parameter(name).value

    def now(self) -> float:
        return self.get_clock().now().nanoseconds * 1e-9

    # ---------------------------------------------------------------- callbacks
    def on_map(self, msg: OccupancyGrid) -> None:
        if self.fleet is not None:
            return

        grid, info = occupancy_to_numpy(msg)
        speed = self._want_speed if self._want_speed is not None else float(self.param("speed"))
        allocator = str(self.param("allocator")).strip().lower()
        if allocator not in ALLOCATORS:
            allocator = "pso"
        scheduler = make_scheduler(
            allocator,
            nominal_speed=speed,
            swarm_size=int(self.param("pso_swarm_size")),
            max_iter=int(self.param("pso_max_iter")),
        )
        ctrl_kwargs = {
            "algorithm": str(self.param("algorithm")),
            "controller": str(self.param("controller")),
            "smooth": False,  # line-of-sight smoothing made robots hug doorway frames
            "speed": speed,
            "lookahead": float(self.param("lookahead")),
            "radius": float(self.param("robot_radius")),
            "tolerance": float(self.param("goal_tolerance")),
            "stop_distance": float(self.param("stop_distance")),
        }
        self.fleet = SwarmFleet(
            grid=grid,
            info=info,
            robot_ids=self.robot_ids,
            dock_poses=DEFAULT_DOCK_POSES,
            scheduler=scheduler,
            allocator=allocator,
            controller_kwargs=ctrl_kwargs,
            on_event=self.on_fleet_event,
        )
        self.publish_status("MAP_READY", f"initialized SwarmFleet ({allocator}) for {list(self.robot_ids)}")
        self.get_logger().info(
            "map received (%dx%d @ %.3f m): SwarmFleet initialized (allocator=%s, speed=%.2f)"
            % (info.width, info.height, info.resolution, allocator, speed)
        )

    def on_speed(self, msg: Float32) -> None:
        speed = max(0.05, min(1.00, float(msg.data)))
        self._want_speed = speed
        if self.fleet is not None:
            self.fleet.set_speed(speed)
            self.publish_status("", "")

    def on_scan(self, robot_id: str, msg: LaserScan) -> None:
        self.scans[robot_id] = scan_from_msg(msg)

    def on_rear_scan(self, robot_id: str, msg: LaserScan) -> None:
        self.rear_scans[robot_id] = scan_from_msg(msg)

    def on_fleet_event(self, t: float, event: str, entity: str, detail: str) -> None:
        self.get_logger().info("[%.1fs] %s (%s): %s" % (t, event, entity, detail))
        self.publish_status(event, f"{entity}: {detail}" if detail else entity)

    def on_task(self, msg: String) -> None:
        if self.fleet is None:
            self.get_logger().warning("no map yet: task ignored, submit again once /map arrives")
            self.publish_status("REJECTED", "no map yet")
            return

        try:
            payload = json.loads(msg.data)
        except (TypeError, json.JSONDecodeError) as exc:
            self.get_logger().error("invalid task JSON on /delivery_tasks: %s" % exc)
            self.publish_status("REJECTED", str(exc))
            return

        now = self.now()
        if isinstance(payload, list):
            tasks: list[DeliveryTask] = []
            for item in payload:
                if not isinstance(item, dict):
                    self.get_logger().error("task list entry must be a JSON object")
                    self.publish_status("REJECTED", "task list entry must be a JSON object")
                    continue
                try:
                    tasks.append(DeliveryTask.from_dict(item))
                except (ValueError, TypeError) as exc:
                    self.get_logger().error("rejected task in batch: %s" % exc)
                    self.publish_status("REJECTED", str(exc))
            if tasks:
                self.fleet.submit_tasks(tasks, t=now)
        elif isinstance(payload, dict):
            try:
                task = DeliveryTask.from_dict(payload)
            except (ValueError, TypeError) as exc:
                self.get_logger().error("rejected delivery task: %s" % exc)
                self.publish_status("REJECTED", str(exc))
                return
            self.fleet.submit_task(task, t=now)
        else:
            self.get_logger().error("expected JSON object or list on /delivery_tasks")
            self.publish_status("REJECTED", "expected JSON object or list")
            return

        self.publish_new_assignments()

    # ---------------------------------------------------------------- publishing
    def publish_new_assignments(self) -> None:
        if self.fleet is None:
            return
        log = self.fleet.assignments_log
        while self._published_assignment_idx < len(log):
            record = log[self._published_assignment_idx]
            self.assignments_pub.publish(String(data=record.to_json()))
            self._published_assignment_idx += 1

    def publish_status(self, event: str, detail: str = "") -> None:
        speed = self.fleet.speed if self.fleet is not None else float(self._want_speed or self.param("speed"))
        data: dict[str, Any] = {
            "t": round(self.now(), 2),
            "speed": round(speed, 2),
            "event": event,
            "detail": detail,
            "summary": self.fleet.fleet_summary() if self.fleet is not None else {},
        }
        self.status_pub.publish(String(data=json.dumps(data)))

    def publish_fleet_comms(self) -> None:
        """Publish per-robot beacons and corridor reservations at 5 Hz."""
        if self.fleet is None:
            return
        for rid in self.robot_ids:
            beacon = self.fleet.beacons.get(rid)
            if beacon is not None:
                self.state_pub.publish(String(data=beacon.to_json()))
            res = self.fleet.reservations.get(rid)
            if res is not None:
                self.reservations_pub.publish(String(data=res.to_json()))

    def publish_path(self, robot_id: str, path_xy) -> None:
        msg = PathMsg()
        msg.header.frame_id = "map"
        msg.header.stamp = self.get_clock().now().to_msg()
        step = max(1, 4 if len(path_xy) > 8 else 1)
        for x, y in path_xy[::step]:
            pose = PoseStamped()
            pose.header = msg.header
            pose.pose.position.x = float(x)
            pose.pose.position.y = float(y)
            pose.pose.orientation.w = 1.0
            msg.poses.append(pose)
        if len(path_xy) > 0:
            last_x, last_y = float(path_xy[-1][0]), float(path_xy[-1][1])
            if not msg.poses or (
                abs(msg.poses[-1].pose.position.x - last_x) > 1e-3
                or abs(msg.poses[-1].pose.position.y - last_y) > 1e-3
            ):
                pose = PoseStamped()
                pose.header = msg.header
                pose.pose.position.x = last_x
                pose.pose.position.y = last_y
                pose.pose.orientation.w = 1.0
                msg.poses.append(pose)
        self.path_pubs[robot_id].publish(msg)

    # ---------------------------------------------------------------- TF & motion
    def get_pose(self, robot_id: str) -> Pose | None:
        try:
            transform = self.tf_buffer.lookup_transform(
                "map", f"{robot_id}/base_footprint", Time()
            )
        except TransformException:
            return None
        q = transform.transform.rotation
        yaw = math.atan2(
            2.0 * (q.w * q.z + q.x * q.y),
            1.0 - 2.0 * (q.y * q.y + q.z * q.z),
        )
        return Pose(
            transform.transform.translation.x,
            transform.transform.translation.y,
            yaw,
        )

    def send_cmd(
        self, robot_id: str, linear: float, angular: float, smooth: bool = True
    ) -> None:
        now = self.now()
        last_t, v0, w0 = self._cmd_state.get(robot_id, (now, 0.0, 0.0))
        if linear == 0.0 and angular == 0.0:
            if v0 == 0.0 and w0 == 0.0 and (now - self._zero_sent_at.get(robot_id, -9.0)) < 0.25:
                return
            self._zero_sent_at[robot_id] = now
            smooth = False
        dt = min(0.2, max(0.0, now - last_t))
        if smooth:
            linear, angular = slew(v0, w0, linear, angular, dt)   # same limiter as training + single robot
        self._cmd_state[robot_id] = (now, float(linear), float(angular))

        msg = TwistStamped()
        msg.header.stamp = self.get_clock().now().to_msg()
        msg.header.frame_id = f"{robot_id}/base_link"
        msg.twist.linear.x = float(linear)
        msg.twist.angular.z = float(angular)
        self.cmd_pubs[robot_id].publish(msg)

    def stop_robot(self, robot_id: str) -> None:
        self.send_cmd(robot_id, 0.0, 0.0, smooth=False)

    # ---------------------------------------------------------------- control loop
    def tick(self) -> None:
        if self.fleet is None:
            return

        now = self.now()
        poses = {rid: self.get_pose(rid) for rid in self.robot_ids}
        # Refresh live peer poses/stamps before stepping any robot so no peer LiDAR leaks into DynamicLayer.
        for rid, pose in poses.items():
            if pose is not None:
                self.fleet.poses[rid] = pose
                beacon = self.fleet.beacons.get(rid)
                if beacon is not None:
                    # refresh every peer pose before stepping any robot so robot 1 doesnt
                    # paint robots 2 & 3 into DynamicLayer as static walls at startup
                    beacon.x, beacon.y, beacon.theta, beacon.stamp = pose.x, pose.y, pose.theta, now

        for rid in self.robot_ids:
            pose = poses[rid]
            if pose is None:
                self.stop_robot(rid)
                self.get_logger().info(
                    "waiting for TF map->%s/base_footprint" % rid,
                    throttle_duration_sec=3.0,
                )
                continue

            ctrl = self.fleet.controllers[rid]
            front_scan = self.scans[rid]
            rear_scan = self.rear_scans[rid]
            front_ok = scan_is_valid(front_scan, now=now)
            valid_rear = rear_scan if scan_is_valid(rear_scan, now=now) else None

            if not front_ok:
                if ctrl.busy() or ctrl.state != "idle":
                    self.get_logger().warning(
                        "waiting for fresh valid /%s/scan" % rid,
                        throttle_duration_sec=2.0,
                    )
                self.stop_robot(rid)
                beacon = self.fleet.beacons.get(rid)
                if beacon is not None:
                    beacon.v = 0.0
                    beacon.w = 0.0
                continue

            v, w = self.fleet.step_robot(rid, now, pose, front_scan, valid_rear)
            self.send_cmd(rid, v, w)

            # Publish planned path whenever it updates
            nav = ctrl.nav
            if nav is not None and nav.path is not None and len(nav.path) > 0:
                sig = (id(nav.path), len(nav.path))
                if sig != self._last_path_sig[rid]:
                    self._last_path_sig[rid] = sig
                    self.publish_path(rid, nav.path)

        self.publish_new_assignments()

    # ---------------------------------------------------------------- RViz markers
    def publish_markers(self) -> None:
        """Publish restricted zones, robot badges, and active reservations at 2 Hz."""
        stamp = self.get_clock().now().to_msg()
        now = self.now()
        markers: list[Marker] = []

        # 1. Restricted zones (ICU L2 red, Operating Theatre L3 amber)
        for idx, zone in enumerate(RESTRICTED_ZONES):
            cx = 0.5 * (zone.min_x + zone.max_x)
            cy = 0.5 * (zone.min_y + zone.max_y)
            sx = max(0.1, zone.max_x - zone.min_x)
            sy = max(0.1, zone.max_y - zone.min_y)

            is_icu = zone.required_authorization == 2
            r, g, b = (0.90, 0.15, 0.15) if is_icu else (0.95, 0.65, 0.10)
            short_name = "ICU" if is_icu else "OT"

            box = Marker()
            box.header.frame_id = "map"
            box.header.stamp = stamp
            box.ns = "restricted_zones"
            box.id = idx * 2
            box.type = Marker.CUBE
            box.action = Marker.ADD
            box.pose.position.x = cx
            box.pose.position.y = cy
            box.pose.position.z = 0.03
            box.pose.orientation.w = 1.0
            box.scale.x = sx
            box.scale.y = sy
            box.scale.z = 0.06
            box.color.r = r
            box.color.g = g
            box.color.b = b
            box.color.a = 0.25
            markers.append(box)

            label = Marker()
            label.header.frame_id = "map"
            label.header.stamp = stamp
            label.ns = "restricted_zones"
            label.id = idx * 2 + 1
            label.type = Marker.TEXT_VIEW_FACING
            label.action = Marker.ADD
            label.pose.position.x = cx
            label.pose.position.y = cy
            label.pose.position.z = 0.85
            label.pose.orientation.w = 1.0
            label.scale.z = 0.45
            label.color.r = r
            label.color.g = g
            label.color.b = b
            label.color.a = 0.95
            label.text = f"{short_name} [Auth L{zone.required_authorization}]"
            markers.append(label)

        # 2. Robot footprints & floating status badges
        radius = float(self.param("robot_radius"))
        for idx, rid in enumerate(self.robot_ids):
            if self.fleet is not None and rid in self.fleet.poses:
                pose = self.fleet.poses[rid]
            else:
                pose = DEFAULT_DOCK_POSES.get(rid, Pose(0.0, 0.0, 0.0))

            r, g, b = ROBOT_COLORS.get(rid, (0.5, 0.5, 0.5))

            cyl = Marker()
            cyl.header.frame_id = "map"
            cyl.header.stamp = stamp
            cyl.ns = "robots"
            cyl.id = idx * 2
            cyl.type = Marker.CYLINDER
            cyl.action = Marker.ADD
            cyl.pose.position.x = float(pose.x)
            cyl.pose.position.y = float(pose.y)
            cyl.pose.position.z = 0.12
            cyl.pose.orientation.w = 1.0
            cyl.scale.x = 2.0 * radius
            cyl.scale.y = 2.0 * radius
            cyl.scale.z = 0.24
            cyl.color.r = float(r)
            cyl.color.g = float(g)
            cyl.color.b = float(b)
            cyl.color.a = 0.65
            markers.append(cyl)

            badge_text = f"{rid} | IDLE"
            if self.fleet is not None:
                ctrl = self.fleet.controllers[rid]
                active = ctrl.active
                if active is not None:
                    badge_text = (
                        f"{rid} | {active.task_id} [P{active.priority}] -> {active.target}"
                    )

            badge = Marker()
            badge.header.frame_id = "map"
            badge.header.stamp = stamp
            badge.ns = "robots"
            badge.id = idx * 2 + 1
            badge.type = Marker.TEXT_VIEW_FACING
            badge.action = Marker.ADD
            badge.pose.position.x = float(pose.x)
            badge.pose.position.y = float(pose.y)
            badge.pose.position.z = 0.78
            badge.pose.orientation.w = 1.0
            badge.scale.z = 0.32
            badge.color.r = 1.0
            badge.color.g = 1.0
            badge.color.b = 1.0
            badge.color.a = 0.95
            badge.text = badge_text
            markers.append(badge)

        # 3. Active corridor lookahead strips & doorway claim spheres
        if self.fleet is not None:
            claimed_doorways: dict[str, tuple[int, str]] = {}
            for idx, rid in enumerate(self.robot_ids):
                res = self.fleet.reservations.get(rid)
                r, g, b = ROBOT_COLORS.get(rid, (0.5, 0.5, 0.5))

                strip = Marker()
                strip.header.frame_id = "map"
                strip.header.stamp = stamp
                strip.ns = "reservations"
                strip.id = idx
                strip.type = Marker.LINE_STRIP

                if res is not None and res.is_active(now) and len(res.lookahead_xy) >= 2:
                    strip.action = Marker.ADD
                    strip.pose.orientation.w = 1.0
                    strip.scale.x = 0.07
                    strip.color.r = float(r)
                    strip.color.g = float(g)
                    strip.color.b = float(b)
                    strip.color.a = 0.80
                    for px, py in res.lookahead_xy:
                        pt = Point()
                        pt.x = float(px)
                        pt.y = float(py)
                        pt.z = 0.10
                        strip.points.append(pt)
                    for door in res.doorways:
                        prev = claimed_doorways.get(door)
                        if prev is None or res.priority > prev[0]:
                            claimed_doorways[door] = (res.priority, rid)
                else:
                    strip.action = Marker.DELETE
                markers.append(strip)

            for d_idx, (door_name, (dx, dy)) in enumerate(
                self.fleet.doorways.doorways.items()
            ):
                sphere = Marker()
                sphere.header.frame_id = "map"
                sphere.header.stamp = stamp
                sphere.ns = "doorway_claims"
                sphere.id = d_idx
                sphere.type = Marker.SPHERE
                claim = claimed_doorways.get(door_name)
                if claim is not None:
                    _, owner_id = claim
                    r, g, b = ROBOT_COLORS.get(owner_id, (1.0, 1.0, 0.0))
                    sphere.action = Marker.ADD
                    sphere.pose.position.x = float(dx)
                    sphere.pose.position.y = float(dy)
                    sphere.pose.position.z = 0.20
                    sphere.pose.orientation.w = 1.0
                    sphere.scale.x = 0.45
                    sphere.scale.y = 0.45
                    sphere.scale.z = 0.45
                    sphere.color.r = float(r)
                    sphere.color.g = float(g)
                    sphere.color.b = float(b)
                    sphere.color.a = 0.75
                else:
                    sphere.action = Marker.DELETE
                markers.append(sphere)

        self.markers_pub.publish(MarkerArray(markers=markers))
        if self.fleet is not None:
            self.publish_status("", "")

    def destroy_node(self) -> bool:
        try:
            if rclpy.ok():
                for rid in self.robot_ids:
                    self.stop_robot(rid)
        except Exception:
            pass
        return super().destroy_node()


def main(args=None) -> None:
    rclpy.init(args=args)
    node = FleetCoordinator()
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
