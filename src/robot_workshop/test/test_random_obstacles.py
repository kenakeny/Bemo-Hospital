"""Random fixed obstacles: repeatable, fair, and never closing a department off (no ROS)."""
import math
import os

from robot_workshop import random_obstacles as ro
from robot_workshop.hospital_nav_core import PLACES, plan_route

MAP = os.path.join(os.path.dirname(__file__), "..", "..", "bemo_control", "maps", "hospital_map.yaml")


def _boxes(seed, count=8):
    grid, info = ro.read_map_yaml(MAP)
    return grid, info, ro.generate(grid, info, count, seed)


def test_same_seed_same_layout_and_other_seed_differs():
    _, _, a = _boxes(7)
    _, _, b = _boxes(7)
    _, _, c = _boxes(8)
    assert a == b and a != c and len(a) == 8


def test_boxes_keep_clear_of_places_and_each_other():
    _, _, boxes = _boxes(3)
    for i, box in enumerate(boxes):
        assert all(math.hypot(box["x"] - x, box["y"] - y) >= 1.5 for x, y in PLACES.values())
        assert all(math.hypot(box["x"] - o["x"], box["y"] - o["y"]) >= 1.5 for o in boxes[:i])


def test_every_open_department_is_still_reachable_with_the_boxes_in_place():
    import numpy as np
    from robot_workshop.grid_tools import world_to_grid
    grid, info, boxes = _boxes(11, 10)
    cluttered = grid.copy()
    for b in boxes:
        r, c = world_to_grid(b["x"], b["y"], info)
        half = int(math.ceil((0.5 * math.hypot(b["sx"], b["sy"]) + ro.LIVE_MARGIN_M) / info.resolution))
        cluttered[r - half:r + half + 1, c - half:c + half + 1] = 100
    names = [n for n in PLACES if n not in ("ICU", "Operating_Theatre")]
    for a in names:
        for b in names:
            if a != b:
                assert plan_route(cluttered, info, PLACES[a], PLACES[b], 0.40, True,
                                  authorization=1, smooth=False, algorithm="astar")["ok"], (a, b)
