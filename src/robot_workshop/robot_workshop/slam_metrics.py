"""Record objective measurements during a BEMO SLAM session."""

from __future__ import annotations

import csv
import math
import time
from datetime import datetime
from pathlib import Path

import rclpy
from nav_msgs.msg import OccupancyGrid, Odometry
from rclpy.node import Node
from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy


class SlamMetrics(Node):
    def __init__(self):
        super().__init__("slam_metrics")
        self.declare_parameter("output_dir", str(Path.cwd() / "slam_results"))
        self.declare_parameter("sample_period_s", 1.0)

        stamp = datetime.now().strftime("%Y%m%d_%H%M%S")
        self.session_dir = (Path(self.get_parameter("output_dir").value).expanduser()
                            / ("slam_" + stamp))
        self.session_dir.mkdir(parents=True, exist_ok=True)
        self.csv_path = self.session_dir / "slam_metrics.csv"
        self.summary_path = self.session_dir / "SLAM_METRICS.md"
        self.csv_file = self.csv_path.open("w", newline="", encoding="utf-8")
        self.writer = csv.writer(self.csv_file)
        self.writer.writerow([
            "wall_elapsed_s", "sim_elapsed_s", "distance_driven_m", "map_updates",
            "map_width_cells", "map_height_cells", "resolution_m", "known_cells",
            "free_cells", "occupied_cells", "explored_area_m2", "known_percent",
        ])
        self.csv_file.flush()

        self.wall_start = time.monotonic()
        self.sim_start_ns = None
        self.last_odom = None
        self.distance_m = 0.0
        self.map_updates = 0
        self.samples = 0
        self.latest_map = None

        map_qos = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE,
                             durability=DurabilityPolicy.TRANSIENT_LOCAL)
        self.create_subscription(OccupancyGrid, "/map", self.on_map, map_qos)
        self.create_subscription(Odometry, "/odom", self.on_odom, 20)
        period = max(0.2, float(self.get_parameter("sample_period_s").value))
        self.create_timer(period, self.sample)
        self.get_logger().info("SLAM measurements will be saved in %s" % self.session_dir)

    def on_map(self, msg):
        self.latest_map = msg
        self.map_updates += 1

    def on_odom(self, msg):
        point = (msg.pose.pose.position.x, msg.pose.pose.position.y)
        if self.last_odom is not None:
            step = math.hypot(point[0] - self.last_odom[0], point[1] - self.last_odom[1])
            # Reject discontinuities caused by a simulation reset or teleport.
            if step <= 1.0:
                self.distance_m += step
        self.last_odom = point

    def elapsed(self):
        now_ns = self.get_clock().now().nanoseconds
        if self.sim_start_ns is None:
            self.sim_start_ns = now_ns
        return time.monotonic() - self.wall_start, max(0.0, (now_ns - self.sim_start_ns) * 1e-9)

    def current_values(self):
        wall_s, sim_s = self.elapsed()
        if self.latest_map is None:
            return [wall_s, sim_s, self.distance_m, self.map_updates,
                    0, 0, 0.0, 0, 0, 0, 0.0, 0.0]
        msg = self.latest_map
        known = sum(value >= 0 for value in msg.data)
        free = sum(0 <= value < 65 for value in msg.data)
        occupied = sum(value >= 65 for value in msg.data)
        total = len(msg.data)
        area = known * msg.info.resolution ** 2
        known_percent = 100.0 * known / total if total else 0.0
        return [wall_s, sim_s, self.distance_m, self.map_updates,
                msg.info.width, msg.info.height, msg.info.resolution,
                known, free, occupied, area, known_percent]

    def sample(self):
        values = self.current_values()
        self.writer.writerow([
            f"{values[0]:.3f}", f"{values[1]:.3f}", f"{values[2]:.3f}", values[3],
            values[4], values[5], f"{values[6]:.4f}", values[7], values[8], values[9],
            f"{values[10]:.3f}", f"{values[11]:.2f}",
        ])
        self.csv_file.flush()
        self.samples += 1

    def write_summary(self):
        values = self.current_values()
        text = (
            "# BEMO SLAM Measurements\n\n"
            "Generated automatically from `/map` and `/odom`.\n\n"
            "| Measurement | Result |\n"
            "|---|---:|\n"
            f"| Real recording duration | {values[0]:.1f} s |\n"
            f"| Simulation duration | {values[1]:.1f} s |\n"
            f"| Distance driven | {values[2]:.2f} m |\n"
            f"| Map updates received | {values[3]} |\n"
            f"| Measurement samples | {self.samples} |\n"
            f"| Final map size | {values[4]} x {values[5]} cells |\n"
            f"| Map resolution | {values[6]:.3f} m/cell |\n"
            f"| Known cells | {values[7]} |\n"
            f"| Free cells | {values[8]} |\n"
            f"| Occupied cells | {values[9]} |\n"
            f"| Explored area | {values[10]:.2f} m² |\n"
            f"| Known portion of map grid | {values[11]:.2f}% |\n\n"
            "The accompanying `slam_metrics.csv` contains one sample per interval for graphs.\n"
        )
        self.summary_path.write_text(text, encoding="utf-8")
        if rclpy.ok():
            self.get_logger().info("SLAM summary saved to %s" % self.summary_path)

    def close(self):
        if self.csv_file.closed:
            return
        self.write_summary()
        self.csv_file.close()


def main(args=None):
    rclpy.init(args=args)
    node = SlamMetrics()
    try:
        rclpy.spin(node)
    except KeyboardInterrupt:
        pass
    finally:
        node.close()
        node.destroy_node()
        if rclpy.ok():
            rclpy.shutdown()


if __name__ == "__main__":
    main()
