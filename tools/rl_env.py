#!/usr/bin/env python3
"""Fast offline hospital RL environment for training Double DQN and PPO.

Reuses the exact saved hospital map, ground-truth collision geometry, walking staff,
restricted zones, and A* global routes from run_scenarios.py, with a fast vectorised
raycaster and Gaussian LiDAR noise for sim-to-real.
"""

from __future__ import annotations

import math
import os
import sys

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
for p in (os.path.join(ROOT, "src", "robot_workshop"), os.path.join(ROOT, "src", "hospital_obstacles"), HERE):
    if p not in sys.path:
        sys.path.insert(0, p)

import run_scenarios as rs  # noqa: E402
from robot_workshop.controllers import find_lookahead  # noqa: E402
from robot_workshop.hospital_nav_core import DEFAULT_ALGORITHM, PLACES, plan_route  # noqa: E402
from robot_workshop.motion import Pose, slew, step as motion_step  # noqa: E402
from robot_workshop.rl_policy import (  # noqa: E402
    FRONT_FOV,
    MAX_LIDAR_RANGE,
    REAR_FOV,
    RL_LOOKAHEAD,
    RL_MAX_SPEED,
    build_observation,
)
from robot_workshop.scenario_core import LASER_X, REAR_LASER_X, Scan  # noqa: E402

TRAIN_PLACES = ("Pharmacy", "Ward", "Laboratory", "Reception", "Emergency")
ROUTE_ALGORITHM = DEFAULT_ALGORITHM   # the shipped models were trained on "astar" routes (see retrain_035/train_shipped.py)


class HospitalRLEnv:
    """Gym-style single-robot local-navigation environment over A* hospital routes."""

    def __init__(
        self,
        speed: float = RL_MAX_SPEED,
        dt: float = 0.10,
        lookahead: float = RL_LOOKAHEAD,
        max_steps: int = 450,
        lidar_noise_std: float | None = None,
        seed: int = 42,
        proximity_penalty: bool = True,
        front_sectors: int = 12,
    ):
        self.speed = float(speed)
        self.dt = float(dt)
        self.lookahead = float(lookahead)
        self.max_steps = int(max_steps)
        self._randomize_lidar_noise = lidar_noise_std is None
        self._base_lidar_noise_std = 0.015 if lidar_noise_std is None else float(lidar_noise_std)
        self.lidar_noise_std = self._base_lidar_noise_std
        self.proximity_penalty = bool(proximity_penalty)
        self.front_sectors = int(front_sectors)
        self.rng = np.random.default_rng(seed)
        self.obs_dim = self.front_sectors + 6

        self.grid, self.info = rs.read_map(rs.MAP_YAML)
        self.worlds = {
            "static": rs.World("static"),
            "dynamic": rs.World("dynamic"),
            "high_traffic": rs.World("high_traffic"),
        }
        # Pre-compute ray arrays (180 front rays = 15/sector matching run_scenarios.py, 12 rear rays)
        self._front_rays = np.linspace(-FRONT_FOV, FRONT_FOV, 180, dtype=np.float32)
        self._rear_rays = np.linspace(-REAR_FOV, REAR_FOV, 12, dtype=np.float32)
        self._samples = np.arange(0.14, MAX_LIDAR_RANGE + 0.06, 0.06, dtype=np.float32)

        # Pre-plan all room-to-room A* routes once (eliminates planning overhead during RL training)
        self._routes: list[tuple[str, str, np.ndarray, np.ndarray]] = []
        for src in TRAIN_PLACES:
            for dst in TRAIN_PLACES:
                if src == dst:
                    continue
                res = plan_route(
                    self.grid,
                    self.info,
                    PLACES[src],
                    PLACES[dst],
                    0.40,
                    True,
                    authorization=1,
                    smooth=False,
                    algorithm=ROUTE_ALGORITHM,
                )
                if res["ok"] and len(res["path_xy"]) >= 5:
                    path = np.asarray(res["path_xy"], dtype=np.float64)
                    seg = np.hypot(*np.diff(path, axis=0).T)
                    rem = np.zeros(len(path), dtype=np.float64)
                    rem[:-1] = np.cumsum(seg[::-1])[::-1]
                    self._routes.append((src, dst, path, rem))
        if not self._routes:
            raise RuntimeError("Failed to pre-plan any training routes on hospital_map.yaml")

        self.world = self.worlds["dynamic"]
        self.path = self._routes[0][2]
        self.path_rem = self._routes[0][3]
        self.index = 0
        self.pose = Pose(0.0, 0.0, 0.0)
        self.t = 0.0
        self.step_count = 0
        self.prev_v = 0.0
        self.cur_v = 0.0
        self.cur_w = 0.0
        self.prev_rem_dist = 0.0
        self.last_rear_ok = True

    def _fast_scan(self, t: float, pose: Pose, rays: np.ndarray, sensor_x: float, sensor_yaw: float) -> Scan:
        lx = pose.x + sensor_x * math.cos(pose.theta)
        ly = pose.y + sensor_x * math.sin(pose.theta)
        ang = rays + pose.theta + sensor_yaw
        pts_x = lx + self._samples[None, :] * np.cos(ang)[:, None]
        pts_y = ly + self._samples[None, :] * np.sin(ang)[:, None]

        r = self.world.info.resolution
        c = np.floor((pts_x - self.world.info.origin_x) / r).astype(np.int32)
        rw = np.floor((pts_y - self.world.info.origin_y) / r).astype(np.int32)
        ok = (rw >= 0) & (rw < self.world.occ.shape[0]) & (c >= 0) & (c < self.world.occ.shape[1])
        hit = np.ones(pts_x.shape, dtype=bool)
        hit[ok] = self.world.occ[rw[ok], c[ok]]

        ppl = self.world.people(t)
        if len(ppl):
            pr2 = rs.PERSON_R * rs.PERSON_R
            for px, py in ppl:
                if abs(px - lx) > MAX_LIDAR_RANGE + 0.5 or abs(py - ly) > MAX_LIDAR_RANGE + 0.5:
                    continue
                hit |= ((pts_x - px) ** 2 + (pts_y - py) ** 2) < pr2

        any_hit = hit.any(axis=1)
        first = np.where(any_hit, hit.argmax(axis=1), -1)
        ranges = np.where(first >= 0, self._samples[np.maximum(first, 0)], np.inf)
        return Scan(rays, ranges, stamp=t)

    def _remaining_distance(self, pose: Pose, idx: int) -> float:
        idx = min(idx, len(self.path) - 1)
        return float(self.path_rem[idx] + math.hypot(self.path[idx, 0] - pose.x, self.path[idx, 1] - pose.y))

    def _observe(self) -> tuple[np.ndarray, bool]:
        target, self.index = find_lookahead(self.path, self.pose, self.lookahead, self.index)
        scan = self._fast_scan(self.t, self.pose, self._front_rays, LASER_X, 0.0)
        rear_scan = self._fast_scan(self.t, self.pose, self._rear_rays, REAR_LASER_X, math.pi)
        rear_min = float(np.min(rear_scan.ranges)) if len(rear_scan.ranges) else float("inf")
        rear_ok = rear_min > 0.50
        self.last_rear_ok = rear_ok
        obs = build_observation(
            self.pose,
            target,
            scan,
            rear_scan=rear_scan,
            prev_v=self.prev_v,
            max_speed=self.speed,
            rng=self.rng,
            noise_std=self.lidar_noise_std,
            front_sectors=self.front_sectors,
        )
        return obs, rear_ok

    def reset(self, scenario_mode: str | None = None) -> np.ndarray:
        if scenario_mode is None:
            scenario_mode = str(self.rng.choice(("static", "dynamic", "high_traffic"), p=(0.2, 0.45, 0.35)))
        self.world = self.worlds[scenario_mode]
        _, _, self.path, self.path_rem = self._routes[int(self.rng.integers(len(self._routes)))]

        # Start either at route beginning or a random safe interior waypoint for rich state coverage
        start_idx = 0 if self.rng.random() < 0.6 else int(self.rng.integers(0, max(1, len(self.path) - 8)))
        self.index = start_idx
        p0 = self.path[start_idx]
        p1 = self.path[min(start_idx + 3, len(self.path) - 1)]
        base_yaw = math.atan2(p1[1] - p0[1], p1[0] - p0[0])
        # Full [-pi, pi] yaw randomization on 50% of resets (matches Lab 8 FastNavEnv) so agents learn 180-deg room U-turns
        if self.rng.random() < 0.5:
            yaw = float(self.rng.uniform(-math.pi, math.pi))
        else:
            yaw = base_yaw + float(self.rng.uniform(-0.5, 0.5))
        # Lab 8/10 domain randomization: vary LiDAR noise std in [0.005, 0.04] m per episode
        # unless the caller passed an explicit lidar_noise_std (e.g. 0.0 for noise-free eval).
        if self._randomize_lidar_noise:
            self.lidar_noise_std = float(self.rng.uniform(0.005, 0.04))
        else:
            self.lidar_noise_std = self._base_lidar_noise_std
        self.pose = Pose(float(p0[0]), float(p0[1]), yaw)
        self.t = float(self.rng.uniform(0.0, 120.0))

        # Avoid spawning directly on top of a walking person
        for _ in range(8):
            if self.world.clearance(self.t, self.pose) >= rs.ROBOT_R + 0.25:
                break
            self.t += 4.0

        self.step_count = 0
        self.prev_v = 0.0
        self.cur_v = 0.0
        self.cur_w = 0.0
        self.prev_rem_dist = self._remaining_distance(self.pose, self.index)
        obs, _ = self._observe()
        return obs

    def step(self, v: float, w: float) -> tuple[np.ndarray, float, bool, dict]:
        # Two 0.05 s physics sub-steps per 0.10 s RL decision (matches Gazebo 20 Hz + delivery_manager slew)
        sub_dt = 0.5 * self.dt
        min_clear = float("inf")
        collided = False
        for _ in range(2):
            self.cur_v, self.cur_w = slew(self.cur_v, self.cur_w, v, w, sub_dt)
            self.pose = motion_step(self.pose, self.cur_v, self.cur_w, sub_dt)
            self.t += sub_dt
            c = float(self.world.clearance(self.t, self.pose))
            if c < min_clear:
                min_clear = c
            if c < rs.ROBOT_R:
                collided = True
                break

        self.prev_v = float(v)
        self.step_count += 1

        target, self.index = find_lookahead(self.path, self.pose, self.lookahead, self.index)
        curr_rem = self._remaining_distance(self.pose, self.index)
        progress = self.prev_rem_dist - curr_rem
        self.prev_rem_dist = curr_rem

        goal = self.path[-1]
        goal_dist = math.hypot(goal[0] - self.pose.x, goal[1] - self.pose.y)
        reached = goal_dist <= 0.18

        # Lab 8 dense_progress-aligned reward: stronger goal/collision signal (+60/-60),
        # gentler angular penalty so 180-deg U-turns aren't penalized, and doorway-friendly proximity (< 0.48 m).
        reward = 3.0 * progress - 0.01 - 0.005 * abs(w)
        if self.proximity_penalty and min_clear < 0.48:
            reward -= 0.40 * (0.48 - min_clear)
        if rs.in_forbidden_zone(self.pose, authorization=1):
            reward -= 10.0

        terminated = False
        truncated = False
        outcome = "running"
        if collided:
            reward -= 60.0
            terminated = True
            outcome = "collision"
        elif reached:
            reward += 60.0
            terminated = True
            outcome = "success"
        elif self.step_count >= self.max_steps:
            truncated = True
            outcome = "timeout"

        done = terminated or truncated
        obs, rear_ok = self._observe()
        info = {
            "outcome": outcome,
            "terminated": terminated,
            "truncated": truncated,
            "clearance": min_clear,
            "goal_dist": goal_dist,
            "rear_ok": rear_ok,
        }
        return obs, float(reward), done, info
