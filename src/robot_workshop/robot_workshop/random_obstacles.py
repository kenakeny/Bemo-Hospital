"""Random fixed obstacles for the Static and Dynamic scenarios.  No ROS in this file.

AI-ASSISTED (Claude).  Student: read it and be ready to explain it.

BEMO's saved map shows an EMPTY hospital.  This module picks random positions for boxes (crates,
carts) that Gazebo then spawns.  BEMO's LiDAR sees them as things the map cannot explain, so the
mission controller treats them as new fixed obstacles and replans around them.

A random layout must stay fair, so a candidate position is rejected when

  * it is closer than ``wall_clear`` to a wall (the box would seal a doorway or squeeze a corner),
  * it is closer than ``place_clear`` to the dock or a department pickup spot,
  * it is inside a restricted room (the robot may not go there, so it could never interfere),
  * it lies on a person's walking route (the person would walk through it),
  * it is closer than ``spacing`` to another box,
  * or, together with the boxes already chosen, it cuts any department off from the dock
    (checked by flood fill on the map inflated by the robot radius, for ordinary access and
    for full access).

The same seed always gives the same layout, so a run can be repeated.
"""

from __future__ import annotations

import math
import random
import re
from pathlib import Path

import numpy as np

from .grid_tools import GridInfo, to_binary_obstacle_map, world_to_grid
from .hospital_nav_core import PLACES, despeckle, fast_inflate as inflate, fill_small_gaps, nearest_free, plan_route
from .restricted_zones import RESTRICTED_ZONES, apply_restricted_zones

# Map frame = Gazebo world frame - (1.5, 7.0): BEMO spawns on the dock at world (1.5, 7.0).
WORLD_OFFSET = (1.5, 7.0)

BOX_SDF = """<sdf version='1.9'><model name='{name}'><static>true</static>
<link name='l'><collision name='c'><geometry><box><size>{sx:.2f} {sy:.2f} {sz:.2f}</size></box></geometry></collision>
<visual name='v'><geometry><box><size>{sx:.2f} {sy:.2f} {sz:.2f}</size></box></geometry>
<material><ambient>{r:.2f} {g:.2f} {b:.2f} 1</ambient><diffuse>{r:.2f} {g:.2f} {b:.2f} 1</diffuse></material></visual>
</link></model></sdf>"""

# While BEMO drives, the mission controller also puts a 0.25 m safety ring around every LiDAR point of
# an unknown obstacle (scenario_core.DynamicLayer.mask).  The generator therefore keeps a route open
# even with that ring (plus 5 cm), so a layout can never make a normal route impossible.
LIVE_MARGIN_M = 0.30

COLOURS = ((0.85, 0.45, 0.10), (0.55, 0.40, 0.25), (0.30, 0.45, 0.65), (0.60, 0.60, 0.60))


def read_map_yaml(yaml_file):
    """Load a saved map (.yaml + .pgm) as (occupancy int8 grid, GridInfo)."""
    yaml_file = Path(yaml_file)
    text = yaml_file.read_text()
    res = float(re.search(r"resolution:\s*([\d.]+)", text).group(1))
    ox, oy = [float(v) for v in re.search(r"origin:\s*\[([^\]]+)\]", text).group(1).split(",")[:2]]
    image = re.search(r"image:\s*(\S+)", text).group(1)
    raw = (yaml_file.parent / image).read_bytes()
    m = re.match(rb"P5\s+(?:#[^\n]*\n\s*)*(\d+)\s+(\d+)\s+(\d+)\s", raw)
    w, h = int(m.group(1)), int(m.group(2))
    pix = np.frombuffer(raw[m.end():], dtype=np.uint8).reshape(h, w)[::-1]
    grid = np.full((h, w), -1, dtype=np.int8)
    grid[pix >= 250] = 0
    grid[pix <= 5] = 100
    return grid, GridInfo(res, ox, oy, w, h)


def _components(blocked):
    from scipy import ndimage
    labels, _ = ndimage.label(~blocked)          # 4-connected free regions
    return labels


def _connected(blocked, info, dock_xy, places):
    """True when every place can be reached from the dock on the free cells of ``blocked``.

    Start and goal cells are found exactly like plan_route does (nearest free cell within 1.0 m
    of the dock and 1.5 m of a place), so "connected here" means "plan_route will find a route".
    """
    labels = _components(blocked)
    h, w = blocked.shape

    def label_near(xy, reach_m):
        row, col = world_to_grid(xy[0], xy[1], info)
        if not (0 <= row < h and 0 <= col < w):
            return 0
        free = nearest_free(blocked, (row, col), int(reach_m / info.resolution))
        return int(labels[free]) if free is not None else 0

    base = label_near(dock_xy, 1.0)
    return base != 0 and all(label_near(p, 1.5) == base for p in places)


def _segment_distance(px, py, ax, ay, bx, by):
    dx, dy = bx - ax, by - ay
    t = 0.0 if dx == dy == 0 else max(0.0, min(1.0, ((px - ax) * dx + (py - ay) * dy) / (dx * dx + dy * dy)))
    return math.hypot(px - (ax + t * dx), py - (ay + t * dy))


def traffic_cells(grid, info, step=4):
    """Cells within reach of the routes BEMO normally drives (between the open departments).

    Half of the random boxes are placed here so that they really get in the robot's way.
    """
    names = [n for n in PLACES if n not in ("ICU", "Operating_Theatre")]
    near = np.zeros(grid.shape, dtype=bool)
    for a in names:
        for b in names:
            if a >= b:
                continue
            route = plan_route(grid, info, PLACES[a], PLACES[b], 0.40, True, authorization=1,
                               smooth=False, algorithm="astar")
            if not route["ok"]:
                continue
            for x, y in route["path_xy"][::step]:
                r, c = world_to_grid(x, y, info)
                near[max(0, r - 6):r + 7, max(0, c - 6):c + 7] = True       # about 0.3 m around the route
    return near


def generate(grid, info, count, seed, avoid_paths=(), radius_m=0.40, wall_clear=1.0,
             place_clear=1.5, spacing=1.5, path_clear=0.9, max_tries=6000, on_route=0.5):
    """Return up to ``count`` boxes as dicts (map frame, metres): x, y, sx, sy.

    ``avoid_paths`` is a list of polylines [(x, y), ...] in the map frame (people's routes).
    ``on_route`` is the share of boxes put on routes the robot normally drives (0 = fully random).
    Fewer boxes than asked are returned only when no more fair positions exist.
    """
    from scipy import ndimage
    rng = random.Random(seed)
    clean = fill_small_gaps(despeckle(grid))
    solid = to_binary_obstacle_map(clean, 65, True)
    dist = ndimage.distance_transform_edt(~solid) * info.resolution     # metres to the nearest wall
    rad_cells = int(math.ceil(radius_m / info.resolution))
    open_places = [xy for name, xy in PLACES.items()
                   if name not in ("ICU", "Operating_Theatre", "Dock")]
    all_places = [xy for name, xy in PLACES.items() if name != "Dock"]
    dock = PLACES["Dock"]
    spots = [dock] + list(PLACES.values())
    allowed = (dist >= wall_clear) & ~solid
    free_rows, free_cols = np.nonzero(allowed)
    route_rows, route_cols = np.nonzero(allowed & traffic_cells(clean, info)) if on_route > 0 else ([], [])
    want_on_route = int(math.ceil(count * on_route)) if len(route_rows) else 0
    boxes, route_tries = [], 0
    for _ in range(max_tries):
        if len(boxes) >= count or len(free_rows) == 0:
            break
        if len(boxes) < want_on_route and route_tries < 2000:
            route_tries += 1                      # then give up on routes (e.g. people fill the corridor)
            k = rng.randrange(len(route_rows))
            row, col = route_rows[k], route_cols[k]
        else:
            k = rng.randrange(len(free_rows))
            row, col = free_rows[k], free_cols[k]
        x = info.origin_x + (col + 0.5) * info.resolution
        y = info.origin_y + (row + 0.5) * info.resolution
        if any(z.contains(x, y) or z.contains(x - 0.6, y) or z.contains(x + 0.6, y)
               or z.contains(x, y - 0.6) or z.contains(x, y + 0.6) for z in RESTRICTED_ZONES):
            continue
        if any(math.hypot(x - px, y - py) < place_clear for px, py in spots):
            continue
        if any(math.hypot(x - b["x"], y - b["y"]) < spacing for b in boxes):
            continue
        if any(_segment_distance(x, y, a[0], a[1], b[0], b[1]) < path_clear
               for path in avoid_paths for a, b in zip(path[:-1], path[1:])):
            continue
        sx, sy = rng.uniform(0.35, 0.60), rng.uniform(0.35, 0.60)
        # Put the boxes on a copy of the map and run the SAME preparation as plan_route
        # (despeckle, fill small gaps, restricted zones, inflate), so "connected here" means
        # "plan_route will find a route".
        trial = grid.copy()
        for bx in boxes + [{"x": x, "y": y, "sx": sx, "sy": sy}]:
            r0, c0 = world_to_grid(bx["x"], bx["y"], info)
            half = int(math.ceil((0.5 * math.hypot(bx["sx"], bx["sy"]) + LIVE_MARGIN_M) / info.resolution))
            trial[max(0, r0 - half):r0 + half + 1, max(0, c0 - half):c0 + half + 1] = 100
        obstacles = to_binary_obstacle_map(fill_small_gaps(despeckle(trial)), 65, True)
        ordinary = inflate(apply_restricted_zones(obstacles, info, 1), rad_cells)
        everything = inflate(apply_restricted_zones(obstacles, info, 3), rad_cells)
        if not (_connected(ordinary, info, dock, open_places)
                and _connected(everything, info, dock, all_places)):
            continue
        boxes.append({"x": float(x), "y": float(y), "sx": sx, "sy": sy})
    return boxes


def to_world(box):
    """Gazebo world position of a box from :func:`generate`."""
    return box["x"] + WORLD_OFFSET[0], box["y"] + WORLD_OFFSET[1]


BOX_HEIGHT = 0.8        # metres; spawn the box centre at BOX_HEIGHT / 2 so it stands on the floor


def sdf_for(index, box, seed_rng=None):
    rng = seed_rng or random.Random(index)
    r, g, b = COLOURS[rng.randrange(len(COLOURS))]
    return BOX_SDF.format(name="static_obs_%d" % index, sx=box["sx"], sy=box["sy"],
                          sz=BOX_HEIGHT, r=r, g=g, b=b)
