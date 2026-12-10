"""Plan with your A*, drive with your controllers. No ROS in this file.

Keeping ROS out of here means the whole chain (map -> inflate -> A* ->
controller) can be tested on any machine, without Gazebo.
"""

from __future__ import annotations

import csv
import json
import math
import os
import time
from collections import deque
from pathlib import Path

import numpy as np

from .astar import search
from .controllers import (cross_track_error, find_lookahead,
                          make_heading_controller, make_pure_pursuit)
from .grid_tools import (grid_to_world, to_binary_obstacle_map,
                         world_to_grid)
from .motion import Pose
from .path_tools import (clearance_penalty, line_is_free, resample, search8, shorten_path)
from .restricted_zones import apply_restricted_zones
from .rl_policy import RL_LOOKAHEAD, RL_MAX_SPEED, RLPolicyController

# Department positions in the SLAM map frame, in metres. The SLAM map starts
# where BEMO starts (the dock), which is (1.5, 7.0) in the Gazebo world, so map = world - (1.5, 7.0).
# Start the simulation, start SLAM before the robot moves, and these stay valid.
PLACES = {
    "Dock": (0.0, 0.0),
    "Pharmacy": (1.5, -2.8),
    "Laboratory": (7.5, -2.8),
    "Emergency": (13.5, -2.8),
    "ICU": (19.5, -2.8),
    "Ward": (2.5, 2.8),
    "Reception": (9.5, 2.8),
    "Operating_Theatre": (17.5, 2.6),
}


def _clean(name):
    return name.strip().lower().replace(" ", "_").replace("-", "_")


def find_place(name):
    """Return the (x, y) of a department, or None if the name is unknown."""
    for place, xy in PLACES.items():
        if _clean(place) == _clean(name):
            return xy
    return None


def nearest_free(blocked, cell, max_cells, walls=None):
    """Closest free cell to `cell` within max_cells steps, or None.

    With ``walls`` the search never steps into a mapped wall, so it cannot cross to the far side.
    """
    height, width = blocked.shape
    seen = {cell}
    queue = deque([(cell, 0)])
    while queue:
        (row, col), steps = queue.popleft()
        if 0 <= row < height and 0 <= col < width and not blocked[row, col]:
            return (row, col)
        if steps >= max_cells:
            continue
        for dr, dc in ((-1, 0), (1, 0), (0, -1), (0, 1)):
            nb = (row + dr, col + dc)
            if walls is not None:
                if not (0 <= nb[0] < height and 0 <= nb[1] < width):
                    continue
                if walls[nb] and not walls[row, col]:
                    continue                # may leave a wall (bad pose estimate), never enter one
            if nb not in seen:
                seen.add(nb)
                queue.append((nb, steps + 1))
    return None


ALGORITHMS = ("astar", "dijkstra", "astar8", "dijkstra8")
CONTROLLERS = ("pursuit", "pid", "ddqn", "ppo", "hybrid_ddqn", "hybrid_ppo")   # hybrid_* = Lab 9 style
DEFAULT_ALGORITHM = "astar8"   # 8-connected A*: shortest and fastest for pursuit, DDQN and PPO; RL is trained on its routes


_DISCS = {}


def fast_inflate(obstacles, radius_cells):
    """Same result as grid_tools.inflate (a disc dy*dy + dx*dx <= r*r) about 40x faster.

    grid_tools.inflate is the lab's own loop and stays as it is; the planner
    uses this version because inflating the map was 60 % of the time spent on every route.
    """
    r = int(radius_cells)
    if r <= 0:
        return obstacles.copy()
    disc = _DISCS.get(r)
    if disc is None:
        yy, xx = np.ogrid[-r:r + 1, -r:r + 1]
        disc = _DISCS[r] = (yy * yy + xx * xx) <= r * r
    from scipy import ndimage
    return ndimage.binary_dilation(obstacles, structure=disc, border_value=0)


_PREP = {}


def _prepared(grid, info, authorization, unknown_is_obstacle, clean_map,
              exempt_zones=()):
    """despeckle -> fill_small_gaps -> binary obstacles -> restricted zones: it depends only on the
    saved map, so it is computed once per (map, authorization) and reused by every replan."""
    exempt_key = tuple(sorted({
        _clean(str(z))
        for z in (() if exempt_zones is None else exempt_zones)
    }))
    key = (id(grid), grid.shape, int(grid.sum()), int(authorization),
           bool(unknown_is_obstacle), bool(clean_map), exempt_key)
    hit = _PREP.get(key)
    if hit is None:
        g = despeckle(grid) if clean_map else grid
        obstacles = to_binary_obstacle_map(fill_small_gaps(g), 65, unknown_is_obstacle)
        obstacles = apply_restricted_zones(obstacles, info, authorization,
                                           exempt_zones=exempt_key)
        if len(_PREP) > 12:
            _PREP.clear()
        hit = _PREP[key] = (g, obstacles, {})
    return hit


def plan_route(grid, info, start_xy, goal_xy, radius_m, unknown_is_obstacle=True,
               start_reach_m=1.0, goal_reach_m=1.5, authorization=0,
               smooth=True, algorithm=None, extra_blocked=None, clean_map=True,
               exempt_zones=(), extra_penalty=None):
    """Prepare the map, find free start and goal cells, and run the chosen search.

    algorithm (None keeps the old behaviour: 8-direction A* when ``smooth`` else your astar.py)
        "astar"     your astar.py, 4-connected, Manhattan heuristic
        "dijkstra"  the same file with the heuristic switched off
        "astar8"    8-connected A* with a keep-off-the-walls penalty
        "dijkstra8" the same without the heuristic
    smooth      line-of-sight shortcuts that keep 0.15 m extra room, then resampling
    extra_blocked  optional bool array, same shape as ``grid``: live obstacles (people, a
                   blocked corridor) added before the robot radius is inflated
    clean_map   remove isolated occupied specks (see despeckle) before planning
    exempt_zones   optional iterable of restricted-zone names temporarily left unblocked

    If the exact start or goal spot is not usable, the nearest free cell within
    start_reach_m / goal_reach_m is used instead, and the move is reported.
    """
    algo = algorithm or ("astar8" if smooth else "astar")
    if algo not in ALGORITHMS:
        raise ValueError("algorithm must be one of %s" % (ALGORITHMS,))
    grid, base_obstacles, inflated_cache = _prepared(
        grid, info, authorization, unknown_is_obstacle, clean_map,
        exempt_zones=exempt_zones,
    )
    obstacles = base_obstacles if extra_blocked is None else (base_obstacles | extra_blocked)
    rad_cells = int(math.ceil(radius_m / info.resolution))
    if extra_blocked is None:                           # nothing live: reuse inflated map and clearance penalty
        cached = inflated_cache.get(rad_cells)
        if cached is None:
            blocked = fast_inflate(obstacles, rad_cells)
            penalty = clearance_penalty(blocked, info.resolution, margin_m=0.45, weight=2.0)
            cached = inflated_cache[rad_cells] = (blocked, penalty)
        blocked, penalty = cached
    else:
        blocked = fast_inflate(obstacles, rad_cells)
        penalty = clearance_penalty(blocked, info.resolution, margin_m=0.45, weight=2.0)
    height, width = blocked.shape
    explored = float(((grid >= 0) & (grid < 65)).sum()) * info.resolution ** 2
    facts = ("map %d x %d cells, lower-left corner (%.1f, %.1f), %.0f m2 of explored floor"
             % (width, height, info.origin_x, info.origin_y, explored))
    out = {"ok": False, "blocked": blocked, "message": "", "algorithm": algo,
           "expanded": 0, "plan_ms": 0.0}
    walls = grid >= 65
    cells = {}
    for label, (x, y), reach in (("start", start_xy, start_reach_m),
                                 ("goal", goal_xy, goal_reach_m)):
        row, col = world_to_grid(x, y, info)
        if not (0 <= row < height and 0 <= col < width):
            out["message"] = "the %s (%.2f, %.2f) is outside the map (%s)" % (label, x, y, facts)
            return out
        free = nearest_free(blocked, (row, col), int(reach / info.resolution),
                            walls)
        if free is None:
            out["message"] = (
                "the %s (%.2f, %.2f) has no free cell within %.1f m (%s). Explore that "
                "area with SLAM first"
                % (label, x, y, reach, facts))
            return out
        cells[label] = free
        out[label + "_snap_m"] = math.hypot(free[0] - row, free[1] - col) * info.resolution
    started = time.perf_counter()
    if penalty is None:
        raise RuntimeError("SciPy is required for wall-clearance penalties")
    if extra_penalty is not None:
        penalty = penalty + extra_penalty

    if algo in ("astar", "dijkstra"):
        path_cells, expanded = search(
            blocked,
            cells["start"],
            cells["goal"],
            algo,
            penalty=penalty
        )
    else:
        path_cells, expanded = search8(
            blocked,
            cells["start"],
            cells["goal"],
            penalty,
            heuristic=(algo == "astar8")
        )
    out["plan_ms"] = (time.perf_counter() - started) * 1000.0
    out["expanded"] = expanded
    if not path_cells:
        out["message"] = ("A* found no route: the goal is not connected to the start "
                          "through explored free space (%s)" % facts)
        return out
    if smooth:
        # shortcuts must also keep 0.15 m more room than the planning radius
        safe = fast_inflate(obstacles, int(math.ceil((radius_m + 0.15) / info.resolution)))
        path_cells = shorten_path(blocked, path_cells, safe)
    # fail safe: no segment, including robot -> first point, may cross a mapped wall
    here = world_to_grid(start_xy[0], start_xy[1], info)
    legs = ([] if walls[here] else [here]) + list(path_cells)
    if not all(line_is_free(walls, a, b) for a, b in zip(legs, legs[1:])):
        out["message"] = "route rejected: it crosses a mapped wall"
        return out
    path_xy = np.array([grid_to_world(r, c, info) for r, c in path_cells])
    out["path_xy"] = resample(path_xy, 0.05) if smooth else path_xy
    out["ok"] = True
    out["message"] = "route found"
    return out


class Navigator:
    TURN_GAIN = 0.5          # pursuit slow-down in turns; 1.5 cost 21 % sim time, same clearance
    RL_STALL_S, RL_FALLBACK_S = 4.0, 3.0   # RL without path progress -> pure pursuit takes over
    # Lab 9 hybrid (hybrid_ddqn / hybrid_ppo): pursuit drives; RL takes over for HANDOVER_S when the
    # robot moved < STALL_M in STALL_S and the front is tighter than TIGHT_M; at most MAX_HANDOVERS per route
    STALL_S, STALL_M, TIGHT_M, HANDOVER_S, MAX_HANDOVERS = 2.0, 0.12, 0.55, 3.0, 12
    """Follows a route with one of your two controllers."""

    def __init__(self, speed=0.20, lookahead=0.45, controller="pursuit",
                 tolerance=0.20, stop_distance=0.25, max_angular=0.8,
                 blocked_limit_s=10.0, dt=0.05, slow_distance=0.0,
                 rl_model_path=None, turn_gain=None):
        if turn_gain is not None:
            self.TURN_GAIN = turn_gain
        if controller not in CONTROLLERS:
            raise ValueError("controller must be one of %s" % ", ".join(CONTROLLERS))
        self.mode = controller
        self.speed = speed
        self.lookahead = lookahead
        self.tolerance = tolerance
        self.stop_distance = stop_distance
        self.slow_distance = slow_distance      # 0 = never slow down, otherwise ease off from here
        self.max_angular = max_angular
        self.blocked_limit_s = blocked_limit_s
        self.dt = dt
        self.blocked_for = 0.0
        self.index = 0
        self.path = None
        self.goal = None
        self.in_fallback = False
        self.fallback_for = 0.0
        self.handover_for, self.handovers = 0.0, 0
        self._rl_hold = 0
        self._rl_vw = (0.0, 0.0)
        if controller == "pid":
            self.controller = make_heading_controller(speed=speed)
        elif controller in ("ddqn", "ppo"):
            self.controller = RLPolicyController(
                controller, speed=min(speed, RL_MAX_SPEED), model_path=rl_model_path
            )
        elif controller.startswith("hybrid_"):
            self.controller = RLPolicyController(
                controller[len("hybrid_"):], speed=min(speed, RL_MAX_SPEED), model_path=rl_model_path
            )
            self.pursuit = make_pure_pursuit(lookahead=lookahead, speed=speed, turn_gain=self.TURN_GAIN)
        else:
            self.controller = make_pure_pursuit(lookahead=lookahead, speed=speed,
                                                turn_gain=self.TURN_GAIN)

    def set_speed(self, speed, stop_distance=None, slow_distance=None, lookahead=None, max_angular=None):
        """Change the cruising speed while driving (used by the control panel).

        Rebuilds the controller closure; the path index is kept in
        ``self.index`` so the robot does not jump back to the start of the route.  A faster
        robot needs more room to stop and a longer lookahead, so the caller (MissionController)
        passes the scaled values along.
        """
        self.speed = float(speed)
        if stop_distance is not None:
            self.stop_distance = float(stop_distance)
        if slow_distance is not None:
            self.slow_distance = float(slow_distance)
        if lookahead is not None:
            self.lookahead = float(lookahead)
        if max_angular is not None:
            self.max_angular = float(max_angular)
        if self.mode == "pid":
            self.controller = make_heading_controller(speed=self.speed)
        elif self.mode in ("ddqn", "ppo") or self.mode.startswith("hybrid_"):
            self.controller.speed = min(self.speed, RL_MAX_SPEED)
            self._rl_hold = 0
            if self.mode.startswith("hybrid_"):
                self.pursuit = make_pure_pursuit(lookahead=self.lookahead, speed=self.speed,
                                                 turn_gain=self.TURN_GAIN)
        else:
            self.controller = make_pure_pursuit(lookahead=self.lookahead, speed=self.speed,
                                                turn_gain=self.TURN_GAIN)

    def _rl_act(self, pose, target, scan, rear_scan, rear_ok):
        # shortcut: fixed 2-tick hold assumes 20 Hz control (dt=0.05 s); derive from dt if rate changes
        if self._rl_hold > 0:
            self._rl_hold -= 1
            return self._rl_vw
        self._rl_vw = self.controller(pose, target, scan, rear_scan=rear_scan, rear_ok=rear_ok)
        self._rl_hold = 1
        return self._rl_vw

    def set_path(self, path_xy):
        self.path = path_xy
        self.goal = path_xy[-1]
        self.index = 0
        self.blocked_for = 0.0
        self.best_index, self.stall_for = 0, 0.0
        self.fallback_for, self.in_fallback = 0.0, False
        self._rl_hold, self._rl_vw = 0, (0.0, 0.0)
        self.handover_for, self.handovers = 0.0, 0
        self._recent = deque(maxlen=int(round(self.STALL_S / self.dt)) + 1)

    def step(self, pose, front_min=None, scan=None, rear_scan=None, rear_ok=False):
        """One control cycle. Returns (v, w, status)."""
        if math.hypot(self.goal[0] - pose.x, self.goal[1] - pose.y) <= self.tolerance:
            return 0.0, 0.0, "arrived"
        if self.mode == "pursuit":
            v, w, self.index = self.controller(pose, self.path, self.index)
            w = max(-self.max_angular, min(self.max_angular, w))
        elif self.mode in ("ddqn", "ppo"):
            # keep RL on its 0.60m training lookahead; only switch to self.lookahead during fallback
            la = self.lookahead if self.fallback_for > 0.0 else RL_LOOKAHEAD
            target, self.index = find_lookahead(self.path, pose, la, self.index)
            if self.index > self.best_index:
                self.best_index, self.stall_for = self.index, 0.0
            else:
                self.stall_for += self.dt
            # if RL oscillates in a doorway for RL_STALL_S, hand off to pure pursuit briefly
            # (BEMO_RL_SHIELD=0 disables this for raw policy ablation benchmarks)
            if self.stall_for >= self.RL_STALL_S and os.environ.get("BEMO_RL_SHIELD", "1") != "0":
                self.fallback_for, self.stall_for = self.RL_FALLBACK_S, 0.0
            self.in_fallback = self.fallback_for > 0.0
            if self.in_fallback:
                self.fallback_for -= self.dt
                self._rl_hold = 0
                pursuit = make_pure_pursuit(self.lookahead, self.speed, turn_gain=self.TURN_GAIN)
                v, w, self.index = pursuit(pose, self.path, self.index)
                self.controller.prev_v = v   # the policy's next observation sees the speed pursuit drove at
                w_lim = self.max_angular
            else:
                v, w = self._rl_act(pose, target, scan, rear_scan, rear_ok)
                w_lim = max(self.max_angular, 1.5)
            w = max(-w_lim, min(w_lim, w))
        elif self.mode.startswith("hybrid_"):
            self._recent.append((pose.x, pose.y))
            stalled = (len(self._recent) == self._recent.maxlen and math.hypot(
                pose.x - self._recent[0][0], pose.y - self._recent[0][1]) < self.STALL_M)
            if (self.handover_for <= 0.0 and stalled and self.handovers < self.MAX_HANDOVERS
                    and front_min is not None and front_min < self.TIGHT_M):
                self.handover_for, self._rl_hold = self.HANDOVER_S, 0
                self.handovers += 1
                self._recent.clear()                     # do not re-trigger on the same history
            self.in_fallback = self.handover_for > 0.0   # here: the RL policy is driving
            if self.in_fallback:
                self.handover_for -= self.dt
                target, self.index = find_lookahead(self.path, pose, RL_LOOKAHEAD, self.index)
                v, w = self._rl_act(pose, target, scan, rear_scan, rear_ok)
                w = max(-1.5, min(1.5, w))
            else:
                v, w, self.index = self.pursuit(pose, self.path, self.index)
                self.controller.prev_v = v
                w = max(-self.max_angular, min(self.max_angular, w))
        else:
            target, self.index = find_lookahead(self.path, pose, self.lookahead, self.index)
            v, w = self.controller(pose, target)
            w = max(-self.max_angular, min(self.max_angular, w))
        if front_min is not None:
            # Something BEHIND the goal (the wall of the room we are driving to) must not stop us:
            # the laser sits 0.30 m ahead of the robot centre.
            remaining = math.hypot(self.goal[0] - pose.x, self.goal[1] - pose.y)
            if front_min + 0.30 > remaining + 0.20:
                front_min = float("inf")
        if (self.stop_distance > 0 and front_min is not None
                and front_min < self.stop_distance and v > 0.0):
            # Do not penalize RL stall timer while legally waiting for a front obstacle
            if self.mode in ("ddqn", "ppo") and self.stall_for > 0.0:
                self.stall_for = max(0.0, self.stall_for - self.dt)
            self.blocked_for += self.dt
            if self.blocked_for >= self.blocked_limit_s:
                return 0.0, 0.0, "failed_blocked"
            return 0.0, 0.0, "waiting_blocked"
        self.blocked_for = 0.0
        if (self.slow_distance > self.stop_distance and front_min is not None
                and front_min < self.slow_distance and v > 0.0):
            # ease off between slow_distance and stop_distance (never below 25 % speed)
            share = (front_min - self.stop_distance) / (self.slow_distance - self.stop_distance)
            v *= max(0.25, min(1.0, share))
        return v, w, "moving"


def summarize(path_xy, trajectory, status, seconds, settings):
    """Numbers for the report. trajectory rows are (t, x, y, theta)."""
    poses = [Pose(x, y, th) for (_, x, y, th) in trajectory]
    thin_poses = poses[::5] + poses[-1:]
    thin_path = np.vstack([path_xy[::4], path_xy[-1:]])
    errors = cross_track_error(thin_path, thin_poses)
    driven = sum(math.hypot(b.x - a.x, b.y - a.y) for a, b in zip(poses, poses[1:]))
    route = float(np.sum(np.hypot(*np.diff(path_xy, axis=0).T))) if len(path_xy) > 1 else 0.0
    goal = path_xy[-1]
    report = {
        "status": status,
        "arrived": status == "arrived",
        "goal_error_m": round(math.hypot(goal[0] - poses[-1].x, goal[1] - poses[-1].y), 3),
        "planned_route_m": round(route, 2),
        "driven_distance_m": round(driven, 2),
        "duration_s": round(seconds, 1),
        "mean_cross_track_error_m": round(float(errors.mean()), 3),
        "max_cross_track_error_m": round(float(errors.max()), 3),
    }
    report.update(settings)
    return report


def save_plot(file, grid, info, blocked, path_xy, trajectory, title):
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    known = np.argwhere(grid != -1)
    if len(known) == 0:
        known = np.array([[0, 0], [grid.shape[0] - 1, grid.shape[1] - 1]])
    r0, c0 = np.maximum(known.min(axis=0) - 20, 0)
    r1, c1 = np.minimum(known.max(axis=0) + 21, grid.shape)
    free = (grid >= 0) & (grid < 65)
    picture = np.full(grid.shape + (3,), 0.72)
    picture[free] = (1.0, 1.0, 1.0)
    picture[free & blocked] = (1.0, 0.86, 0.86)
    picture[grid >= 65] = (0.0, 0.0, 0.0)
    res = info.resolution
    extent = (info.origin_x + c0 * res, info.origin_x + c1 * res,
              info.origin_y + r0 * res, info.origin_y + r1 * res)
    fig, ax = plt.subplots(figsize=(10, 6))
    ax.imshow(picture[r0:r1, c0:c1], origin="lower", extent=extent,
              interpolation="nearest")
    ax.plot(path_xy[:, 0], path_xy[:, 1], color="tab:blue", lw=2, label="A* route")
    drive = np.array([[row[1], row[2]] for row in trajectory])
    ax.plot(drive[:, 0], drive[:, 1], color="tab:red", lw=1.5, label="driven path")
    ax.plot(*path_xy[0], "o", color="tab:green", ms=9, label="start")
    ax.plot(*path_xy[-1], "*", color="gold", mec="black", ms=15, label="goal")
    ax.set_xlabel("x (m)")
    ax.set_ylabel("y (m)")
    ax.set_title(title)
    ax.legend(loc="upper right")
    ax.set_aspect("equal")
    fig.savefig(file, dpi=130, bbox_inches="tight")
    plt.close(fig)


def save_run(folder, grid, info, blocked, path_xy, trajectory, report, title):
    """Write path.csv, trajectory.csv, report.json and result.png."""
    folder = Path(folder)
    folder.mkdir(parents=True, exist_ok=True)
    with open(folder / "path.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["x", "y"])
        writer.writerows(([round(float(x), 3), round(float(y), 3)] for x, y in path_xy))
    with open(folder / "trajectory.csv", "w", newline="") as f:
        writer = csv.writer(f)
        writer.writerow(["t", "x", "y", "theta"])
        writer.writerows(([round(v, 3) for v in row] for row in trajectory))
    (folder / "report.json").write_text(json.dumps(report, indent=2))
    save_plot(folder / "result.png", grid, info, blocked, path_xy, trajectory, title)
    return folder


def fill_small_gaps(grid, radius_cells=4):
    """Fill tiny unknown gaps inside explored floor.

    A laser scan leaves unknown specks between its beams. If they were treated
    as walls and then grown by the robot's size, they would block all of the
    explored floor.
    """
    free = (grid >= 0) & (grid < 65)
    closed = ~fast_inflate(~fast_inflate(free, radius_cells), radius_cells)
    filled = grid.copy()
    filled[(grid == -1) & closed] = 0
    return filled


def despeckle(grid, min_cells=8):
    """Remove occupied specks that are not part of a wall or an object.

    SLAM sometimes leaves single occupied cells along the robot's own driving path (the LiDAR
    sees the robot's shell at its widest angles).  Inflated by the robot radius these dots
    close doorways.  Occupied cells whose 8-connected group, after a one-cell dilation, holds
    fewer than ``min_cells`` occupied cells are turned into free space.  The input is not changed.
    """
    try:
        from scipy import ndimage
    except ImportError:
        return grid
    occupied = grid >= 65
    if not occupied.any():
        return grid
    labels, count = ndimage.label(ndimage.binary_dilation(occupied, structure=np.ones((3, 3))),
                                  structure=np.ones((3, 3)))
    sizes = ndimage.sum(occupied, labels, index=np.arange(1, count + 1))
    small = np.isin(labels, np.nonzero(sizes < min_cells)[0] + 1) & occupied
    if not small.any():
        return grid
    cleaned = grid.copy()
    cleaned[small] = 0
    return cleaned
