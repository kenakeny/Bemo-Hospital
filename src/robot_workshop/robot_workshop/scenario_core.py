"""Mission logic for BEMO: task queue, A* planning, live obstacles, replanning.  No ROS in this file.

The ROS node (delivery_manager.py) and the offline simulator
(tools/run_scenarios.py) both drive this one class, so what you measure offline is what runs
in Gazebo.

One control cycle is ``MissionController.step(t, pose, scan) -> (v, w)``:

  1. the LiDAR scan is turned into map-frame points; points the saved map cannot explain
     (people, a trolley left in the corridor) go into a DynamicLayer;
  2. if no task is active, the highest-priority queued task starts (an urgent task submitted
     meanwhile preempts the active one, which resumes later from its current stage);
  3. the route is planned with plan_route() on the SLAM/saved map plus the live obstacles,
     with the restricted rooms blocked unless the task is authorized;
  4. the Navigator follows the route; the robot slows down and stops in front of obstacles;
  5. if the route ahead is blocked, the route is replanned: at once when the obstacle has
     not moved for a couple of seconds (a blocked corridor), after a short wait when it is
     moving (a person crossing).
"""

from __future__ import annotations

import math
import os
from dataclasses import dataclass

import numpy as np

from .hospital_nav_core import DEFAULT_ALGORITHM, Navigator, despeckle, find_place, plan_route
from .motion import ROBOT
from .restricted_zones import access_denial, zones_containing
from .task_queue import DeliveryTask, PriorityTaskQueue, should_preempt

LASER_X = 0.30                  # front laser_link sits 0.30 m ahead of base_footprint (bemo.urdf.xacro)
REAR_LASER_X = -0.30            # rear laser_link sits 0.30 m behind base_footprint
SCAN_FOV = 2.0                  # use only +-2.0 rad: wider rays hit BEMO's own shell and look like obstacles
DEFAULT_MAX_SCAN_AGE_S = 0.6


@dataclass
class Scan:
    angles: np.ndarray
    ranges: np.ndarray
    range_min: float = 0.12
    range_max: float = 10.0
    stamp: float | None = None


def scan_from_msg(msg, stamp=None):
    """sensor_msgs/LaserScan -> Scan."""
    ranges = np.asarray(msg.ranges, dtype=float)
    angles = msg.angle_min + np.arange(len(ranges)) * msg.angle_increment
    if stamp is None and hasattr(msg, "header"):
        s = float(msg.header.stamp.sec) + float(msg.header.stamp.nanosec) * 1e-9
        stamp = s if s > 0.0 else None
    return Scan(angles, ranges, float(msg.range_min), float(msg.range_max), stamp=stamp)


def scan_is_valid(scan, now=None, max_age_s=DEFAULT_MAX_SCAN_AGE_S) -> bool:
    """Return True when ``scan`` has valid bounds, freshness, and >= 50% valid rays."""
    if scan is None or len(scan.ranges) == 0 or len(scan.angles) != len(scan.ranges):
        return False
    if not (scan.range_min > 0.0) or not (scan.range_max > scan.range_min):
        return False
    if now is not None and scan.stamp is not None:
        age = now - scan.stamp
        if age > max_age_s or age < -0.5:
            return False
    ranges = np.asarray(scan.ranges, dtype=float)
    valid = np.isposinf(ranges) | (
        np.isfinite(ranges) & (ranges >= scan.range_min) & (ranges <= scan.range_max)
    )
    return bool(valid.any() and (valid.mean() >= 0.5))


def front_distance(scan, half_angle=0.4):
    """Closest return straight ahead (what the Navigator uses to stop)."""
    ok = (np.abs(scan.angles) <= half_angle) & np.isfinite(scan.ranges) & (scan.ranges >= scan.range_min)
    return float(scan.ranges[ok].min()) if ok.any() else float("inf")


def scan_points_map(scan, pose, fov=SCAN_FOV, min_range=0.2, sensor_x=LASER_X, sensor_yaw=0.0):
    """Laser hits as an (N, 2) array of map-frame points."""
    angles = np.asarray(scan.angles, dtype=float)
    ranges = np.asarray(scan.ranges, dtype=float)
    ok = (np.abs(angles) <= fov) & np.isfinite(ranges)
    ok &= (ranges >= max(min_range, scan.range_min)) & (ranges < scan.range_max - 0.05)
    r, a = ranges[ok], angles[ok] + pose.theta + sensor_yaw
    lx = pose.x + sensor_x * math.cos(pose.theta)
    ly = pose.y + sensor_x * math.sin(pose.theta)
    return np.column_stack([lx + r * np.cos(a), ly + r * np.sin(a)])


def _filter_peer_points(pts, peer_xys, radius=ROBOT.footprint_radius + 0.28):
    """Drop map-frame hits belonging to fresh peer robots handled by PeerSafetyGuard."""
    if not len(pts) or not peer_xys:
        return pts
    peers = np.asarray(peer_xys, dtype=float)
    d = np.hypot(pts[:, None, 0] - peers[None, :, 0], pts[:, None, 1] - peers[None, :, 1])
    return pts[(d > radius).all(axis=1)]


class DynamicLayer:
    """Obstacles the saved map does not explain, remembered for a short time.

    A hit that is further than ``explained_tol`` from every occupied cell of the saved map is a
    new obstacle.  Hits are kept on a 0.10 m grid.  A cell that is seen continuously for
    ``persist_after`` seconds is treated as a *static* new obstacle (a parked trolley, a person
    standing still) and kept for ``ttl_persistent`` seconds; anything else expires after
    ``ttl_moving`` seconds, so a walking person leaves no trail.
    """

    CELL = 0.10

    def __init__(self, grid, info, explained_tol=0.25, persist_after=2.0, ttl_moving=1.5,
                 ttl_persistent=60.0, gap_s=0.8):
        from scipy import ndimage
        self._ndimage = ndimage
        occupied = despeckle(grid) >= 65
        self.dist = ndimage.distance_transform_edt(~occupied) * info.resolution
        self.info = info
        self.shape = grid.shape
        self.tol = explained_tol
        self.persist_after = persist_after
        self.ttl_moving = ttl_moving
        self.ttl_persistent = ttl_persistent
        self.gap_s = gap_s
        self.cells = {}
        self._clear_hits = {}
        self._last_stamps = {}

    def _explained(self, pts):
        cols = np.floor((pts[:, 0] - self.info.origin_x) / self.info.resolution).astype(int)
        rows = np.floor((pts[:, 1] - self.info.origin_y) / self.info.resolution).astype(int)
        inside = (rows >= 0) & (rows < self.shape[0]) & (cols >= 0) & (cols < self.shape[1])
        out = np.ones(len(pts), dtype=bool)         # outside the map: ignore
        out[inside] = self.dist[rows[inside], cols[inside]] <= self.tol
        return out

    def _expire(self, t):
        expired = [
            k for k, (first, last) in self.cells.items()
            if t - last > (self.ttl_persistent if last - first >= self.persist_after else self.ttl_moving)
        ]
        for key in expired:
            del self.cells[key]
            self._clear_hits.pop(key, None)

    def update(self, t, pts):
        if len(pts):
            for x, y in pts[~self._explained(pts)]:
                key = (int(math.floor(x / self.CELL)), int(math.floor(y / self.CELL)))
                rec = self.cells.get(key)
                if rec is None or t - rec[1] > self.gap_s:
                    self.cells[key] = [t, t]
                else:
                    rec[1] = t
                self._clear_hits.pop(key, None)
        self._expire(t)

    def clear_rays(self, t, pose, scan, sensor_x=LASER_X, sensor_yaw=0.0,
                   clear_margin=0.20, hits_to_clear=2):
        """Remove dynamic cells when consecutive valid rays travel cleanly beyond them."""
        if not self.cells:
            return
        angles = np.asarray(scan.angles, dtype=float)
        ranges = np.asarray(scan.ranges, dtype=float)
        n = len(angles)
        if n == 0 or len(ranges) != n:
            return
        lx = pose.x + sensor_x * math.cos(pose.theta)
        ly = pose.y + sensor_x * math.sin(pose.theta)
        theta_s = pose.theta + sensor_yaw
        ang_min, ang_max = float(angles.min()), float(angles.max())
        for key in list(self.cells):
            kx, ky = key
            cx = (kx + 0.5) * self.CELL
            cy = (ky + 0.5) * self.CELL
            dx, dy = cx - lx, cy - ly
            dist_c = math.hypot(dx, dy)
            if not (scan.range_min < dist_c < scan.range_max - 0.10):
                continue
            rel = math.atan2(dy, dx) - theta_s
            ang_c = math.atan2(math.sin(rel), math.cos(rel))
            if abs(ang_c) > SCAN_FOV or ang_c < ang_min - 0.05 or ang_c > ang_max + 0.05:
                continue
            idx = int(np.argmin(np.abs(angles - ang_c)))
            r_win = ranges[max(0, idx - 1) : min(n, idx + 2)]
            valid = np.isposinf(r_win) | (
                np.isfinite(r_win) & (r_win >= scan.range_min) & (r_win <= scan.range_max)
            )
            if valid.all() and (r_win > dist_c + clear_margin).all():
                hits = self._clear_hits.get(key, 0) + 1
                if hits >= hits_to_clear:
                    del self.cells[key]
                    self._clear_hits.pop(key, None)
                else:
                    self._clear_hits[key] = hits
            else:
                self._clear_hits.pop(key, None)

    def update_from_scan(self, t, pose, scan, sensor_key="front",
                         sensor_x=LASER_X, sensor_yaw=0.0, peer_xys=None):
        """Expire old cells, add unexplained scan hits once per unique stamp, and ray-clear."""
        self._expire(t)
        if scan.stamp is not None and self._last_stamps.get(sensor_key) == scan.stamp:
            return
        self._last_stamps[sensor_key] = scan.stamp
        pts = scan_points_map(scan, pose, sensor_x=sensor_x, sensor_yaw=sensor_yaw)
        self.update(t, _filter_peer_points(pts, peer_xys))
        self.clear_rays(t, pose, scan, sensor_x=sensor_x, sensor_yaw=sensor_yaw)

    def points(self, persistent_only=False):
        keys = [k for k, (first, last) in self.cells.items()
                if not persistent_only or last - first >= self.persist_after]
        if not keys:
            return np.zeros((0, 2))
        return (np.array(keys, dtype=float) + 0.5) * self.CELL

    def mask(self, radius=0.25, persistent_only=False):
        """Boolean grid (same shape as the map) with a disc of ``radius`` around every point."""
        out = np.zeros(self.shape, dtype=bool)
        pts = self.points(persistent_only)
        if not len(pts):
            return out
        cols = np.floor((pts[:, 0] - self.info.origin_x) / self.info.resolution).astype(int)
        rows = np.floor((pts[:, 1] - self.info.origin_y) / self.info.resolution).astype(int)
        keep = (rows >= 0) & (rows < self.shape[0]) & (cols >= 0) & (cols < self.shape[1])
        out[rows[keep], cols[keep]] = True
        n = max(1, int(round(radius / self.info.resolution)))
        yy, xx = np.ogrid[-n:n + 1, -n:n + 1]
        return self._ndimage.binary_dilation(out, structure=(xx * xx + yy * yy) <= n * n)


def first_conflict(path, index, pts, clearance, look_m=3.0, skip_m=0.6):
    """Index (into ``path``) of the first route point within ``clearance`` of an obstacle, or None.

    The first ``skip_m`` of the route is ignored: an obstacle that close cannot be planned around
    any more (the robot is already beside it), and counting it would trigger endless replans."""
    if path is None or len(pts) == 0 or index >= len(path):
        return None
    seg = path[index:]
    steps = np.hypot(*np.diff(seg, axis=0).T) if len(seg) > 1 else np.zeros(0)
    cum = np.concatenate([[0.0], np.cumsum(steps)])
    keep = (cum <= look_m) & (cum >= skip_m)
    if not keep.any():
        return None
    offset = int(np.nonzero(keep)[0][0])
    seg, cum = seg[keep], cum[keep]
    d = np.hypot(seg[:, None, 0] - pts[None, :, 0], seg[:, None, 1] - pts[None, :, 1]).min(axis=1)
    hit = np.nonzero(d < clearance)[0]
    return int(index + offset + hit[0]) if len(hit) else None


class MissionController:
    """Runs delivery tasks.  See the module docstring for one control cycle."""

    def __init__(self, grid, info, algorithm=DEFAULT_ALGORITHM, smooth=True,
             radius=0.40, speed=0.35,
             lookahead=0.45, tolerance=0.20,
             stop_distance=0.60, slow_distance=1.20,
             controller="pursuit", dt=0.05,
             dwell_pickup_s=2.0, dwell_drop_s=1.0,
             wait_before_replan_s=2.0,
             blocked_limit_s=6.0,
             max_replans=12,
             no_route_give_up_s=40.0,
             person_radius=0.25,
             dynamic_margin=0.50,
             task_timeout_s=900.0,
             detour_factor=1.5,
             tight_radius=0.40,
             on_event=None,
             max_scan_age_s=DEFAULT_MAX_SCAN_AGE_S,
             rear_stop_distance=0.45, turn_gain=None):
        self.grid, self.info = grid, info
        self.algorithm, self.smooth, self.radius = algorithm, smooth, radius
        self.speed, self.lookahead, self.tolerance = speed, lookahead, tolerance
        self.stop_distance, self.slow_distance = stop_distance, slow_distance
        self.controller, self.dt = controller, dt
        self.dwell_pickup_s, self.dwell_drop_s = dwell_pickup_s, dwell_drop_s
        self.wait_before_replan_s, self.blocked_limit_s = wait_before_replan_s, blocked_limit_s
        self.max_replans, self.no_route_give_up_s = max_replans, no_route_give_up_s
        self.person_radius = person_radius
        self.dynamic_margin, self.task_timeout_s, self.detour_factor = dynamic_margin, task_timeout_s, detour_factor
        self.tight_radius = tight_radius
        self.max_scan_age_s = max_scan_age_s
        self.rear_stop_distance = rear_stop_distance
        self.front_cone = 0.4
        self.normal_clearance = radius + person_radius
        self.conflict_clearance = self.normal_clearance       # route point to obstacle point (set per plan)
        self._stop0, self._slow0, self._look0 = stop_distance, slow_distance, lookahead
        self.max_angular = 0.8
        self.last_plan_message = ""
        self.next_no_route_log = 0.0
        self._apply_speed(speed)                              # a high start speed also needs the longer stop distance
        self.on_event = on_event
        self.layer = DynamicLayer(grid, info)
        self.queue = PriorityTaskQueue()
        self.active = None
        self.nav = None
        self.state = "idle"
        self.t = 0.0
        self.pose = None
        self.front = float("inf")
        self.rear = 0.0
        self.known_ids = set()
        self.completed, self.failed, self.denied = [], [], []
        self.events = []
        self.metrics = {}
        self.next_plan_t = 0.0
        self.next_replan_t = 0.0
        self.conflict_since = None
        self.dwell_until = 0.0
        self.recover_until = 0.0
        self.no_route_since = None
        self._no_route_flushed = False
        self.last_pose = None
        self.progress_pose, self.progress_t = None, 0.0
        self.extra_penalty = None
        self.turn_gain = turn_gain
        self.guard_stops = self.nav_ticks = self.fallback_ticks = 0

    # ------------------------------------------------------------------ bookkeeping
    def log(self, event, task=None, detail=""):
        self.events.append((round(self.t, 2), event, task.task_id if task else "-", detail))
        if self.on_event:
            self.on_event(self.t, event, task, detail)

    def _m(self, task):
        return self.metrics[task.task_id]

    def busy(self):
        return self.active is not None or len(self.queue) > 0

    def set_speed(self, speed):
        """Change BEMO's cruising speed (m/s) at any time, also in the middle of a route.

        Called by the control panel through the ``/bemo_speed`` topic.
        Clamped to 0.05 .. 1.00 m/s.  A faster robot needs more room to stop, a longer lookahead
        and a higher turn-rate limit, so those scale with speed (they stay at their normal values
        up to 0.30 m/s).
        """
        self._apply_speed(speed)
        if self.nav is not None:
            self.nav.set_speed(self.speed, self.stop_distance, self.slow_distance, self.lookahead,
                               self.max_angular)
        self.log("SPEED", self.active, "cruising speed set to %.2f m/s" % self.speed)

    def _apply_speed(self, speed):
        self.speed = max(0.05, min(1.0, float(speed)))
        extra = max(0.0, self.speed - 0.30)                   # faster = a little more room, NOT a multiple:
        self.stop_distance = self._stop0 + 0.35 * extra       # (0.8 m/s -> 0.67 m; a big stop distance
        self.slow_distance = self._slow0 + 2.0 * extra        #  froze BEMO next to walls and goals)
        k = max(1.0, self.speed / 0.30)
        self.lookahead = min(0.85, self._look0 * math.sqrt(k))
        self.max_angular = min(1.6, max(0.8, 1.5 * self.speed))

    # ------------------------------------------------------------------ tasks
    def submit(self, task, t=None):
        """Accept a DeliveryTask (or a dict).  Returns True when it was queued."""
        if t is not None:
            self.t = t
        if isinstance(task, dict):
            task = DeliveryTask.from_dict(task)
        try:
            for place in (task.pickup, task.destination):
                if place and find_place(place) is None:
                    raise ValueError("unknown hospital place '%s'" % place)
            if task.task_id in self.known_ids:
                raise ValueError("task id '%s' already exists" % task.task_id)
        except ValueError as exc:
            self.log("REJECTED", task, str(exc))
            return False
        if task.task_id in self.metrics:
            self.metrics[task.task_id]["status"] = "QUEUED"
        else:
            self.metrics[task.task_id] = {
                "task": task.task_id, "priority": task.priority, "authorization": task.authorization,
                "pickup": task.pickup or "", "destination": task.destination, "status": "QUEUED",
                "t_submit": round(self.t, 2), "t_start": None, "t_end": None, "distance_m": 0.0,
                "replans": 0, "wait_s": 0.0, "preemptions": 0, "planned_m": 0.0,
                "expanded": 0, "plan_ms": 0.0, "plans": 0}
        for place in (task.pickup, task.destination):
            denial = access_denial(place, task.authorization) if place else None
            if denial:
                self.known_ids.add(task.task_id)
                self._m(task)["status"] = "ACCESS_DENIED"
                self.denied.append(task.task_id)
                self.log("ACCESS_DENIED", task, denial)
                return False
        self.known_ids.add(task.task_id)
        self.log("ACCEPTED", task, "priority %d, authorization %d" % (task.priority, task.authorization))
        if should_preempt(self.active, task):
            interrupted = self.active
            self._m(interrupted)["preemptions"] += 1
            self._m(interrupted)["status"] = "PREEMPTED"
            self._m(interrupted)["t_paused"] = self.t
            self.queue.push(interrupted, front=True)
            self.log("PREEMPTED", interrupted,
                     "interrupted by %s (priority %d)" % (task.task_id, task.priority))
            self.active, self.nav, self.state = None, None, "idle"
        self.queue.push(task)
        return True

    def _start_next(self):
        task = self.queue.pop()
        if task is None:
            return
        self.active = task
        m = self._m(task)
        event = "RESUMED" if task.started else "STARTED"
        task.started = True
        m["status"] = "ACTIVE"
        if m["t_start"] is None:
            m["t_start"] = round(self.t, 2)
        elif m.get("t_paused") is not None:
            m["t_start"] = round(m["t_start"] + max(0.0, self.t - m.pop("t_paused")), 2)
        self.nav, self.state = None, "idle"
        self.next_plan_t = self.t
        self.no_route_since = None
        self._no_route_flushed = False
        self.log(event, task, "%s stage; target %s" % (task.stage, task.target))

    def _corridor_clearance(self, scan, sensor_x, forward, live_margin, peer_xys=None):
        """Footprint-aware clearance along the robot's forward or rear corridor."""
        angles = np.asarray(scan.angles, dtype=float)
        ranges = np.asarray(scan.ranges, dtype=float)
        ok = (
            (np.abs(angles) <= SCAN_FOV)
            & np.isfinite(ranges)
            & (ranges >= scan.range_min)
            & (ranges <= scan.range_max)
        )
        if not ok.any():
            return float("inf")
        r = ranges[ok]
        a_rel = angles[ok]
        sign = 1.0 if forward else -1.0
        rx = sensor_x + sign * r * np.cos(a_rel)
        ry = sign * r * np.sin(a_rel)
        c_th, s_th = math.cos(self.pose.theta), math.sin(self.pose.theta)
        pts = np.column_stack([
            self.pose.x + rx * c_th - ry * s_th,
            self.pose.y + rx * s_th + ry * c_th,
        ])
        known = self.layer._explained(pts)
        is_peer = np.zeros(len(pts), dtype=bool)
        if peer_xys:
            peers = np.asarray(peer_xys, dtype=float)
            d_peer = np.hypot(pts[:, None, 0] - peers[None, :, 0], pts[:, None, 1] - peers[None, :, 1])
            is_peer = (d_peer <= ROBOT.footprint_radius + 0.28).any(axis=1)
        along = sign * (rx - sensor_x)
        static_keep = known & (along > -0.05) & (np.abs(ry) <= ROBOT.footprint_radius + 0.04)
        live_keep = (~known) & (~is_peer) & (sign * rx > -0.10) & (np.abs(ry) <= ROBOT.footprint_radius + 0.16)
        dists = []
        if static_keep.any():
            dists.append(float(np.min(along[static_keep])))
        if live_keep.any():
            dists.append(float(np.min(along[live_keep] - live_margin)))
        return min(dists) if dists else float("inf")

    def _front(self, scan, peer_xys=None):
        """Distance used to stop.  A hit the map explains (wall) counts as measured; a hit it does
        not explain (a person) counts ``dynamic_margin`` shorter, so BEMO stops earlier for people."""
        return self._corridor_clearance(scan, LASER_X, forward=True,
                                        live_margin=self.dynamic_margin, peer_xys=peer_xys)

    def _rear(self, rear_scan, peer_xys=None):
        """Footprint-aware rear clearance used to gate reversing maneuvers."""
        if rear_scan is None:
            return 0.0
        return self._corridor_clearance(rear_scan, REAR_LASER_X, forward=False,
                                        live_margin=0.25, peer_xys=peer_xys)

    def _exit_exempt_zones(self, task):
        """Zones containing the robot's current pose so it can exit a restricted room safely."""
        inside = zones_containing(self.pose.x, self.pose.y, margin=0.05)
        return tuple(sorted(inside))

    # ------------------------------------------------------------------ planning
    def _plan(self, reason):
        task = self.active
        target = find_place(task.target)
        pose = self.pose
        exempt = self._exit_exempt_zones(task)
        m = self._m(task)

        def attempt(persistent_only, mask_radius=None, radius=None):
            mask = self.layer.mask(
                self.person_radius if mask_radius is None else mask_radius,
                persistent_only,
            )
            has_live = bool(mask.any())
            res = plan_route(
                self.grid, self.info, (pose.x, pose.y), target,
                self.radius if radius is None else radius, True,
                authorization=task.authorization, exempt_zones=exempt,
                smooth=self.smooth, algorithm=self.algorithm,
                extra_blocked=mask if has_live else None,
                extra_penalty=self.extra_penalty,
            )
            m["plans"] += 1
            m["expanded"] += int(res.get("expanded", 0))
            m["plan_ms"] += float(res.get("plan_ms", 0.0))
            return res, has_live

        def length_of(res):
            p = res["path_xy"]
            return float(np.sum(np.hypot(*np.diff(p, axis=0).T))) if len(p) > 1 else 0.0

        clearance, note = self.normal_clearance, ""
        result, has_obstacles = attempt(False)
        if has_obstacles:
            fixed_only, _ = attempt(True)       # same map, moving people left out
            if not result["ok"] and fixed_only["ok"]:
                result = fixed_only             # no way round a person: wait for them to pass
            elif (result["ok"] and fixed_only["ok"]
                  and length_of(result) > self.detour_factor * length_of(fixed_only) + 2.0):
                result = fixed_only             # the detour is much longer than waiting
        if not result["ok"]:
            # Squeeze: BEMO's footprint clearance + thinner margin around persistent obstacles.
            squeeze_radius = max(self.tight_radius, ROBOT.footprint_radius + 0.04)
            squeezed, _ = attempt(True, mask_radius=0.15, radius=squeeze_radius)
            if squeezed["ok"]:
                result, clearance, note = squeezed, squeeze_radius + 0.03, " (squeezing between obstacles)"
            else:
                result["message"] = result.get("message") or squeezed.get("message", "")
        self.last_plan_message = result.get("message", "")
        if not result["ok"]:
            return result
        self.conflict_clearance = clearance
        self.front_cone = 0.4
        path = result["path_xy"]
        length = float(np.sum(np.hypot(*np.diff(path, axis=0).T))) if len(path) > 1 else 0.0
        self._m(task)["planned_m"] += length
        if self.nav is None:
            self.nav = Navigator(speed=self.speed, lookahead=self.lookahead, controller=self.controller,
                                 tolerance=self.tolerance,
                                 stop_distance=self.stop_distance,
                                 max_angular=self.max_angular,
                                 blocked_limit_s=self.blocked_limit_s, dt=self.dt,
                                 slow_distance=self.slow_distance,
                                 turn_gain=self.turn_gain)
        self.nav.set_path(path)
        self.conflict_since = None
        self.no_route_since = None
        self._no_route_flushed = False
        self.log("ROUTE_PLANNED" if reason == "initial" else "REPLANNED", task,
                 "%s: %.1f m to %s (%s, %d cells expanded)%s"
                 % (reason, length, task.target, result["algorithm"], result["expanded"], note))
        return result

    def _replan(self, reason, static=False):
        task = self.active
        m = self._m(task)
        m["replans"] += 1
        if static:
            if self.t - m.get("last_static_t", -99.0) > 4.0:      # a quiet spell: it is not thrashing
                m["static_replans"] = 0
            m["last_static_t"] = self.t
            m["static_replans"] = m.get("static_replans", 0) + 1
            if m["static_replans"] > self.max_replans:
                m["static_replans"] = 0         # stop thrashing: pause, then try again fresh
                self.log("WAITING_FOR_ROUTE", task, "%d replans in a row: pausing 2 s" % self.max_replans)
                m["pauses"] = m.get("pauses", 0) + 1
                self.nav, self.state = None, "idle"
                self.next_plan_t = self.t + 2.0
                return
        self.next_replan_t = self.t + 2.0
        if not self._plan(reason).get("ok"):
            self.log("NO_ROUTE", task, "no route around the obstacle yet; waiting")
            self.no_route_since = self.no_route_since or self.t
            self.nav, self.state = None, "idle"
            self.next_plan_t = self.t + 1.0

    def _fail(self, why):
        task = self.active
        self._m(task)["status"] = "FAILED"
        self._m(task)["t_end"] = round(self.t, 2)
        self.failed.append(task.task_id)
        self.log("FAILED", task, why)
        self.active, self.nav, self.state = None, None, "idle"

    def _arrive(self):
        task = self.active
        self.nav = None
        if task.stage == "pickup":
            self.log("PICKED_UP", task, "%s collected at %s" % (task.payload, task.pickup))
            task.stage = "delivery"
            self.state, self.dwell_until = "dwell", self.t + self.dwell_pickup_s
            return
        m = self._m(task)
        m["status"], m["t_end"] = "COMPLETED", round(self.t, 2)
        self.completed.append(task.task_id)
        self.log("COMPLETED", task, "%s delivered to %s" % (task.payload, task.destination))
        self.active = None
        self.state, self.dwell_until = "dwell", self.t + self.dwell_drop_s

    # ------------------------------------------------------------------ one control cycle
    GUARD_RADIUS = 0.64      # m from the robot centre (footprint_radius 0.31): nothing live may come closer
    YIELD_SPEED = 0.35       # m/s forward escape (faster than 0.30 m/s walkers)
    YIELD_REV_SPEED = -0.30  # m/s reverse escape (matches controller min_velocity)

    def _rollout_safe(self, pose, v, w, live, horizon_s=0.5):
        """Simulate a short escape arc and check wall clearance and distance to live obstacles."""
        x, y, th = pose.x, pose.y, pose.theta
        r = self.info.resolution
        h_grid, w_grid = self.layer.shape
        wall_limit = ROBOT.footprint_radius + 0.05
        min_wall = float("inf")
        min_live = float("inf")
        steps = max(1, int(round(horizon_s / self.dt)))
        for _ in range(steps):
            x += v * math.cos(th) * self.dt
            y += v * math.sin(th) * self.dt
            th += w * self.dt
            c = int(math.floor((x - self.info.origin_x) / r))
            rw = int(math.floor((y - self.info.origin_y) / r))
            if not (0 <= rw < h_grid and 0 <= c < w_grid):
                return None
            wd = float(self.layer.dist[rw, c])
            if wd <= wall_limit:
                return None
            min_wall = min(min_wall, wd)
            ld = float(np.hypot(live[:, 0] - x, live[:, 1] - y).min())
            if ld <= ROBOT.footprint_radius + 0.03:
                return None
            min_live = min(min_live, ld)
        end_live = float(np.hypot(live[:, 0] - x, live[:, 1] - y).min())
        return end_live, min_live, min_wall

    def _personal_space(self, t, pose, scan, rear_scan=None, rear_ok=False, peer_xys=None):
        """Last line of defence, in every state (also when parked or waiting): if a live obstacle
        the saved map does not explain (a person, a box) comes within GUARD_RADIUS of BEMO,
        choose a collision-free escape arc away from it. Returns (v, w) or None."""
        pts_list = [scan_points_map(scan, pose, min_range=0.05)]
        if rear_ok and rear_scan is not None:
            pts_list.append(
                scan_points_map(
                    rear_scan, pose, min_range=0.05,
                    sensor_x=REAR_LASER_X, sensor_yaw=math.pi,
                )
            )
        pts_list = [p for p in pts_list if len(p)]
        if not pts_list:
            return None
        pts = np.vstack(pts_list)
        live = _filter_peer_points(pts[~self.layer._explained(pts)], peer_xys)
        if not len(live):
            return None
        d = np.hypot(live[:, 0] - pose.x, live[:, 1] - pose.y)
        # Things that have been there for a while (boxes, a parked trolley) are the PLANNER's business:
        # it routes around them with its own margin.  Only moving things get the full guard radius.
        fixed = self.layer.points(True)
        if len(fixed):
            near_fixed = (np.hypot(live[:, None, 0] - fixed[None, :, 0],
                                   live[:, None, 1] - fixed[None, :, 1]) < 0.20).any(axis=1)
            d = np.where(near_fixed, np.where(d < ROBOT.footprint_radius + 0.07, d, np.inf), d)
        i = int(d.argmin())
        if d[i] > self.GUARD_RADIUS:
            return None

        start_d = float(d[i])
        candidates = []
        if self.front > 0.10:
            candidates.extend([
                (self.YIELD_SPEED, 0.0),
                (0.32, 0.95),
                (0.32, -0.95),
                (0.24, 1.35),
                (0.24, -1.35),
            ])
        if rear_ok and self.rear > 0.10:
            candidates.extend([
                (self.YIELD_REV_SPEED, 0.0),
                (-0.28, 0.90),
                (-0.28, -0.90),
                (-0.22, 1.30),
                (-0.22, -1.30),
            ])

        best = None
        best_score = -1e9
        for v_cand, w_cand in candidates:
            outcome = self._rollout_safe(pose, v_cand, w_cand, live)
            if outcome is None:
                continue
            end_live, min_live, min_wall = outcome
            if end_live <= start_d + 0.01:
                continue
            # Prefer larger final/minimum clearance from live obstacles, gentle tie-break for wall margin
            score = end_live + 0.5 * min_live + 0.1 * min(min_wall, 1.0) - 0.02 * abs(w_cand)
            if score > best_score:
                best_score = score
                best = (v_cand, w_cand)

        if t >= getattr(self, "next_yield_log", 0.0):
            self.log("YIELD", self.active, "something came within %.2f m: %s" %
                     (d[i], "stepping away" if best is not None else "no room to step away, holding still"))
            self.next_yield_log = t + 5.0
        if best is None:
            return 0.0, 0.0
        return best

    def _rear_safe_to_reverse(self, pose, rear_ok):
        """True only when reversing ~0.45 m is clear in both rear LiDAR and saved map."""
        if not rear_ok or self.rear <= self.rear_stop_distance:
            return False
        bx = pose.x - 0.45 * math.cos(pose.theta)
        by = pose.y - 0.45 * math.sin(pose.theta)
        r = self.info.resolution
        c = int(math.floor((bx - self.info.origin_x) / r))
        rw = int(math.floor((by - self.info.origin_y) / r))
        if not (0 <= rw < self.layer.shape[0] and 0 <= c < self.layer.shape[1]):
            return False
        return bool(self.layer.dist[rw, c] > ROBOT.footprint_radius + 0.07)

    def wall_guard(self, pose, v, w, horizon_s=0.6):
        """Drop the forward speed when the next arc would put BEMO's body on a mapped wall.
        Turning stays allowed: the footprint is a circle, so rotating cannot hit anything."""
        # shortcut: trusts pose estimate and saved map; add a side laser check if AMCL drifts
        def clearance(x, y):
            r = self.info.resolution
            c = int(math.floor((x - self.info.origin_x) / r))
            rw = int(math.floor((y - self.info.origin_y) / r))
            h, wd = self.layer.shape
            return float(self.layer.dist[rw, c]) if 0 <= rw < h and 0 <= c < wd else 0.0

        if v == 0.0:
            return v, w
        x, y, th = pose.x, pose.y, pose.theta
        now = clearance(x, y)
        for _ in range(max(1, int(round(horizon_s / self.dt)))):
            x += v * math.cos(th) * self.dt
            y += v * math.sin(th) * self.dt
            th += w * self.dt
            d = clearance(x, y)
            if d <= ROBOT.footprint_radius and d < now:
                self.guard_stops += 1
                return 0.0, w
        return v, w

    def step(self, t, pose, scan=None, rear_scan=None, peer_xys=None):
        self.t, self.pose = t, pose
        if self.active is not None and self.last_pose is not None:
            self._m(self.active)["distance_m"] += math.hypot(pose.x - self.last_pose.x,
                                                              pose.y - self.last_pose.y)
        self.last_pose = pose

        if (self.active is not None and self._m(self.active)["t_start"] is not None
                and t - self._m(self.active)["t_start"] > self.task_timeout_s):
            self._fail("task took longer than %.0f s" % self.task_timeout_s)
        if self.state == "dwell" and t >= self.dwell_until:
            self.state = "idle"
        if self.active is None and self.state != "dwell":
            self._start_next()

        # never drive blind: missing/stale front scan stops immediately
        front_ok = scan_is_valid(scan, now=t, max_age_s=self.max_scan_age_s)
        rear_ok = scan_is_valid(rear_scan, now=t, max_age_s=self.max_scan_age_s)
        if not front_ok:
            self.front = 0.0
            self.rear = 0.0
            if self.active is not None and t >= getattr(self, "next_scan_invalid_log", 0.0):
                self.log("SCAN_INVALID", self.active, "front scan missing, invalid, or stale")
                self.next_scan_invalid_log = t + 2.0
            return 0.0, 0.0

        # filter out peer robots before updating DynamicLayer so parked/passing peers
        # dont get promoted into 60s static ghost walls
        self.layer.update_from_scan(t, pose, scan, "front", LASER_X, 0.0, peer_xys=peer_xys)
        if rear_ok:
            self.layer.update_from_scan(t, pose, rear_scan, "rear", REAR_LASER_X, math.pi, peer_xys=peer_xys)
        self.front = self._front(scan, peer_xys=peer_xys)
        self.rear = self._rear(rear_scan, peer_xys=peer_xys) if rear_ok else 0.0

        # check personal space before task state so even a parked/idle robot backs off from staff
        yielded = self._personal_space(t, pose, scan, rear_scan, rear_ok, peer_xys=peer_xys)
        if yielded is not None:
            if self.progress_pose is not None:
                self.progress_t += self.dt  # yielding to a person shouldnt trip the stuck timer
            return yielded

        if self.state == "dwell":
            return 0.0, 0.0
        if self.state == "recover":
            if not self._rear_safe_to_reverse(pose, rear_ok):
                if self.active is not None and t >= getattr(self, "next_recover_log", 0.0):
                    self.log("RECOVER_STOPPED", self.active,
                             "rear blocked or rear scan unavailable during recovery")
                    self.next_recover_log = t + 2.0
                self.state = "idle"
                if self.active is not None:
                    self._replan("rear blocked or rear scan unavailable during recovery")
                return 0.0, 0.0
            if t < self.recover_until:
                return -0.08, 0.0
            self.state = "idle"
            if self.active is not None:
                self._replan("recovered from a blocked stop")
            return 0.0, 0.0
        if self.active is None:
            return 0.0, 0.0
        if self.nav is None:
            if t < self.next_plan_t:
                return 0.0, 0.0
            if not self._plan("initial").get("ok"):
                if self.no_route_since is None:
                    self.no_route_since = t
                waited = t - self.no_route_since
                # moving people sometimes got promoted into 60s memory and sealed a doorway;
                # flush DynamicLayer once after 10s of NO_ROUTE (trade-off: also forgets real
                # out-of-view blockers, which live lidar re-adds when the robot gets close)
                if waited >= 10.0 and not self._no_route_flushed:
                    self.layer.cells.clear()
                    self.layer._clear_hits.clear()
                    self._no_route_flushed = True
                # emergencies never give up bec dropping a priority-5 ICU delivery isnt acceptable
                limit = float("inf") if self.active.priority >= 5 else self.no_route_give_up_s
                if waited > limit:
                    self._fail("no route for %.0f s: %s" % (waited, self.last_plan_message))
                elif t >= self.next_no_route_log:
                    self.log("WAITING_FOR_ROUTE", self.active, "no route for %.0f s: %s"
                             % (waited, self.last_plan_message or "blocked by obstacles"))
                    self.next_no_route_log = t + 10.0
                self.next_plan_t = t + 2.0
                return 0.0, 0.0
            self.progress_pose, self.progress_t = pose, t

        # route ahead blocked?
        conflict = first_conflict(self.nav.path, self.nav.index, self.layer.points(), self.conflict_clearance)
        if conflict is not None and t >= self.next_replan_t:
            fixed = first_conflict(self.nav.path, self.nav.index, self.layer.points(True),
                                   self.conflict_clearance)
            if fixed is not None:
                self._replan("route blocked by a static obstacle", static=True)
            else:
                self.conflict_since = self.conflict_since if self.conflict_since is not None else t
                if t - self.conflict_since >= self.wait_before_replan_s:
                    self._replan("a moving obstacle stays on the route")
            if self.nav is None:
                return 0.0, 0.0
        elif conflict is None:
            self.conflict_since = None

        v, w, status = self.nav.step(
            pose, self.front, scan=scan, rear_scan=rear_scan,
            rear_ok=self._rear_safe_to_reverse(pose, rear_ok),
        )
        self.nav_ticks += 1
        self.fallback_ticks += self.nav.in_fallback
        if status == "arrived":
            self._arrive()
            return 0.0, 0.0
        if status == "waiting_blocked":
            self._m(self.active)["wait_s"] += self.dt
        elif status == "failed_blocked":
            if self._rear_safe_to_reverse(pose, rear_ok):
                self.log("BLOCKED", self.active, "obstacle in front for %.0f s: backing up and replanning"
                         % self.blocked_limit_s)
                self.state, self.recover_until = "recover", t + 2.5
            else:
                self.log("BLOCKED", self.active,
                         "obstacle in front for %.0f s (rear blocked or unavailable): replanning in place"
                         % self.blocked_limit_s)
                self.progress_pose, self.progress_t = pose, t
                self._replan("blocked ahead with rear blocked or unavailable")
            return 0.0, 0.0
        # watchdog: not getting anywhere for 8 s while the way ahead looks free
        if math.hypot(pose.x - self.progress_pose.x, pose.y - self.progress_pose.y) > 0.3:
            self.progress_pose, self.progress_t = pose, t
        elif t - self.progress_t > 8.0 and status in ("moving", "waiting_blocked"):
            self.progress_pose, self.progress_t = pose, t
            if self._rear_safe_to_reverse(pose, rear_ok):
                self.log("STUCK", self.active, "no progress for 8 s: backing up and replanning")
                self.state, self.recover_until = "recover", t + 2.5
            else:
                self.log("STUCK", self.active,
                         "no progress for 8 s (rear blocked or unavailable): replanning in place")
                self._replan("no progress for 8 s with rear blocked or unavailable")
            return 0.0, 0.0
        if self.controller in ("ddqn", "ppo") and os.environ.get("BEMO_RL_SHIELD", "1") == "0":
            return v, w   # raw-policy ablation: the switch only turns off the RL safety layer
        return self.wall_guard(pose, v, w)
