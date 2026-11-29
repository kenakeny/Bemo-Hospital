"""Which places can hospital_nav reach right now? Run while SLAM is running:

    python3 ~/student_ws/places_ready.py
"""

import math
import sys
from pathlib import Path

sys.path.insert(0, str(Path.home() / "student_ws" / "src" / "robot_workshop"))

from robot_workshop.grid_tools import (inflate, occupancy_to_numpy,  # noqa: E402
                                       to_binary_obstacle_map, world_to_grid)
from robot_workshop.hospital_nav_core import PLACES, fill_small_gaps, nearest_free  # noqa: E402


def classify(grid, info, radius_m=0.40):
    """Return a list of (place, status) for every department."""
    obstacles = to_binary_obstacle_map(fill_small_gaps(grid), 65, True)
    blocked = inflate(obstacles, int(math.ceil(radius_m / info.resolution)))
    rows = []
    for name, (x, y) in PLACES.items():
        row, col = world_to_grid(x, y, info)
        if not (0 <= row < grid.shape[0] and 0 <= col < grid.shape[1]):
            rows.append((name, "outside the map so far: explore towards it"))
            continue
        if nearest_free(blocked, (row, col), int(0.6 / info.resolution)) is not None:
            rows.append((name, "READY"))
            continue
        value = grid[row, col]
        if value == -1:
            why = "not explored yet"
        elif value >= 65:
            why = "the map shows a wall here: the map may be shifted"
        else:
            why = "free, but too close to walls or unexplored space"
        rows.append((name, why))
    return rows


def main():
    import rclpy
    from nav_msgs.msg import OccupancyGrid
    from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
    from rclpy.time import Time
    from tf2_ros import Buffer, TransformListener

    rclpy.init()
    node = rclpy.create_node("places_ready")
    held = {}
    qos = QoSProfile(depth=1, reliability=ReliabilityPolicy.RELIABLE,
                     durability=DurabilityPolicy.TRANSIENT_LOCAL)
    node.create_subscription(OccupancyGrid, "/map", lambda m: held.update(map=m), qos)
    tf_buffer = Buffer()
    TransformListener(tf_buffer, node)
    for _ in range(100):                      # wait up to 10 seconds for the map
        rclpy.spin_once(node, timeout_sec=0.1)
        if "map" in held:
            break
    for _ in range(10):                       # and one more second for the position
        rclpy.spin_once(node, timeout_sec=0.1)
    if "map" not in held:
        print("No /map received. Is SLAM running (ros2 launch arc_nav slam.launch.py)?")
        rclpy.shutdown()
        return
    grid, info = occupancy_to_numpy(held["map"])
    cell = info.resolution ** 2
    print("Map: %d x %d cells, %.2f m per cell, lower-left corner at (%.1f, %.1f)"
          % (info.width, info.height, info.resolution, info.origin_x, info.origin_y))
    print("Explored floor: %.0f m2, walls: %.1f m2, unknown cells: %d"
          % (((grid >= 0) & (grid < 65)).sum() * cell, (grid >= 65).sum() * cell,
             (grid == -1).sum()))
    try:
        t = tf_buffer.lookup_transform("map", "base_footprint", Time())
        print("Robot is at map position (%.2f, %.2f)"
              % (t.transform.translation.x, t.transform.translation.y))
    except Exception:
        print("Robot position (map -> base_footprint) not available")
    print()
    for name, status in classify(grid, info):
        print("%-18s %s" % (name, status))
    rclpy.shutdown()


if __name__ == "__main__":
    main()
