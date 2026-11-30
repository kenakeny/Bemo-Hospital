"""OccupancyGrid conversion, metric/grid coordinate transforms, and obstacle inflation."""

from __future__ import annotations

from dataclasses import dataclass

import numpy as np

FREE, UNKNOWN, LETHAL = 0, -1, 100


@dataclass
class GridInfo:
    """The three numbers you need to move between world metres and grid cells."""

    resolution: float
    origin_x: float
    origin_y: float
    width: int
    height: int


def occupancy_to_numpy(msg) -> tuple[np.ndarray, GridInfo]:
    """Convert nav_msgs/OccupancyGrid into a 2D array indexed [row, col].

    The message stores data in row major order starting at the origin corner, so
    the reshape is (height, width) and NOT (width, height). Getting this wrong
    produces a map that looks plausible but is transposed, and the symptom is a
    planner that refuses goals in apparently open space.
    """
    info = GridInfo(
        resolution=msg.info.resolution,
        origin_x=msg.info.origin.position.x,
        origin_y=msg.info.origin.position.y,
        width=msg.info.width,
        height=msg.info.height,
    )
    grid = np.asarray(msg.data, dtype=np.int8).reshape(info.height, info.width)
    return grid, info


def world_to_grid(x: float, y: float, info: GridInfo) -> tuple[int, int]:
    # Floor keeps a point just below the origin outside cell zero.
    col = int(np.floor((x - info.origin_x) / info.resolution))
    row = int(np.floor((y - info.origin_y) / info.resolution))
    return row, col


def grid_to_world(row: int, col: int, info: GridInfo) -> tuple[float, float]:
    x = info.origin_x + (col + 0.5) * info.resolution
    y = info.origin_y + (row + 0.5) * info.resolution
    return x, y


def to_binary_obstacle_map(grid: np.ndarray, occupied_threshold: int = 65,
                           unknown_is_obstacle: bool = True) -> np.ndarray:
    """Reduce the 0 to 100 occupancy values to a boolean obstacle mask."""
    obstacles = grid >= occupied_threshold
    if unknown_is_obstacle:
        obstacles = obstacles | (grid == UNKNOWN)
    return obstacles


def inflate(obstacles: np.ndarray, radius_cells: int) -> np.ndarray:
    """Grow obstacles by radius_cells to convert robot footprint into point clearance."""
    if radius_cells <= 0:
        return obstacles.copy()

    r = int(radius_cells)
    offsets = [(dy, dx) for dy in range(-r, r + 1) for dx in range(-r, r + 1)
               if dy * dy + dx * dx <= r * r]
    rows, cols = np.nonzero(obstacles)
    height, width = obstacles.shape
    inflated = obstacles.copy()
    for dy, dx in offsets:
        shifted_rows = rows + dy
        shifted_cols = cols + dx
        inside = ((shifted_rows >= 0) & (shifted_rows < height) &
                  (shifted_cols >= 0) & (shifted_cols < width))
        inflated[shifted_rows[inside], shifted_cols[inside]] = True
    return inflated
