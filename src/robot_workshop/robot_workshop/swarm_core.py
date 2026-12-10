"""Multi-robot Swarm Intelligence, Comms Schemas, and Peer Safety for BEMO.

100% ROS-free so unit tests, offline benchmarks, and ``fleet_node.py`` run the exact same code:
1. Comms protocol schemas (``FleetBeacon``, ``CorridorReservation``, ``TaskAssignment``)
2. Task allocators: ``DiscretePSOScheduler`` (Lectures 8 & 9) and ``GreedyDistanceScheduler``
3. 3-layer peer coordination (``DoorwayRegistry`` + ``PeerSafetyGuard``)
4. Fleet orchestrator (``SwarmFleet``) wrapping per-robot ``MissionController`` instances
"""

from __future__ import annotations

import heapq
import json
import math
import os
from dataclasses import asdict, dataclass, field
from typing import Any, Callable

import numpy as np

from .hospital_nav_core import DEFAULT_ALGORITHM, find_place
from .motion import ROBOT, Pose
from .restricted_zones import access_denial
from .scenario_core import MissionController, Scan
from .task_queue import DeliveryTask, should_preempt

DEFAULT_ROBOT_IDS: tuple[str, ...] = ("bemo_1", "bemo_2", "bemo_3")
ALLOCATORS: tuple[str, ...] = ("pso", "priority_distance")

# Map-frame dock poses matching multi_spawn.launch.py (map = world - (1.5, 7.0)).
DEFAULT_DOCK_POSES: dict[str, Pose] = {
    "bemo_1": Pose(0.0, 0.0, 0.0),
    "bemo_2": Pose(1.3, 0.7, 0.0),
    "bemo_3": Pose(1.3, -0.7, 0.0),
}

ROBOT_COLORS: dict[str, tuple[float, float, float]] = {
    "bemo_1": (0.05, 0.75, 0.75),  # Teal
    "bemo_2": (0.95, 0.55, 0.10),  # Orange
    "bemo_3": (0.65, 0.30, 0.85),  # Purple
}

# Doorway centers in map frame from arc_hospital.sdf.
HOSPITAL_DOORWAYS: dict[str, tuple[float, float]] = {
    "door_pharmacy": (1.5, -1.5),
    "door_laboratory": (7.5, -1.5),
    "door_emergency": (13.5, -1.5),
    "door_icu": (19.5, -1.5),
    "door_ward": (2.5, 1.5),
    "door_reception": (9.5, 1.5),
    "door_operating_theatre": (17.5, 1.5),
    "door_pharmacy_lab": (4.5, -4.0),
    "door_lab_emergency": (10.5, -4.0),
    "door_emergency_icu": (16.5, -3.6),
    "door_ward_reception": (6.5, 4.0),
    "door_reception_ot": (12.5, 4.0),
}


# ---------------------------------------------------------------------------
# 1. Shared Swarm Comms Protocol (/fleet/*)
# ---------------------------------------------------------------------------

@dataclass
class FleetBeacon:
    robot_id: str
    stamp: float
    x: float
    y: float
    theta: float
    v: float = 0.0
    w: float = 0.0
    state: str = "idle"
    task_id: str = ""
    priority: int = 0
    authorization: int = 1
    target: str = ""
    queue_len: int = 0

    def is_fresh(self, now: float, max_age_s: float = 1.0) -> bool:
        return -0.5 <= (now - self.stamp) <= max_age_s

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), separators=(",", ":"))

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> FleetBeacon:
        return cls(
            robot_id=str(data["robot_id"]),
            stamp=float(data["stamp"]),
            x=float(data["x"]),
            y=float(data["y"]),
            theta=float(data["theta"]),
            v=float(data.get("v", 0.0)),
            w=float(data.get("w", 0.0)),
            state=str(data.get("state", "idle")),
            task_id=str(data.get("task_id", "")),
            priority=int(data.get("priority", 0)),
            authorization=int(data.get("authorization", 1)),
            target=str(data.get("target", "")),
            queue_len=int(data.get("queue_len", 0)),
        )

    @classmethod
    def from_json(cls, raw: str) -> FleetBeacon:
        return cls.from_dict(json.loads(raw))


@dataclass
class CorridorReservation:
    robot_id: str
    priority: int
    stamp: float
    ttl_s: float = 1.5
    doorways: list[str] = field(default_factory=list)
    lookahead_xy: list[tuple[float, float]] = field(default_factory=list)

    def is_active(self, now: float) -> bool:
        return -0.5 <= (now - self.stamp) <= self.ttl_s

    def to_dict(self) -> dict[str, Any]:
        return {
            "robot_id": self.robot_id,
            "priority": int(self.priority),
            "stamp": float(self.stamp),
            "ttl_s": float(self.ttl_s),
            "doorways": list(self.doorways),
            "lookahead_xy": [[round(float(x), 3), round(float(y), 3)] for x, y in self.lookahead_xy],
        }

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), separators=(",", ":"))

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> CorridorReservation:
        pts = [(float(p[0]), float(p[1])) for p in data.get("lookahead_xy", [])]
        return cls(
            robot_id=str(data["robot_id"]),
            priority=int(data["priority"]),
            stamp=float(data["stamp"]),
            ttl_s=float(data.get("ttl_s", 1.5)),
            doorways=[str(d) for d in data.get("doorways", [])],
            lookahead_xy=pts,
        )

    @classmethod
    def from_json(cls, raw: str) -> CorridorReservation:
        return cls.from_dict(json.loads(raw))


@dataclass
class TaskAssignment:
    task_id: str
    robot_id: str
    priority: int
    fitness: float
    iteration_count: int
    stamp: float
    allocator: str = "pso"

    def to_dict(self) -> dict[str, Any]:
        return asdict(self)

    def to_json(self) -> str:
        return json.dumps(self.to_dict(), separators=(",", ":"))

    @classmethod
    def from_dict(cls, data: dict[str, Any]) -> TaskAssignment:
        return cls(
            task_id=str(data["task_id"]),
            robot_id=str(data["robot_id"]),
            priority=int(data["priority"]),
            fitness=float(data["fitness"]),
            iteration_count=int(data["iteration_count"]),
            stamp=float(data["stamp"]),
            allocator=str(data.get("allocator", "pso")),
        )

    @classmethod
    def from_json(cls, raw: str) -> TaskAssignment:
        return cls.from_dict(json.loads(raw))


# ---------------------------------------------------------------------------
# 2. Task Allocators: Discrete PSO (Lectures 8-9) & Priority+Distance
# ---------------------------------------------------------------------------

def task_access_denial(task: DeliveryTask) -> str | None:
    """Return refusal reason if pickup or destination lacks required authorization."""
    for place in (task.pickup, task.destination):
        if place:
            if find_place(place) is None:
                return f"unknown place '{place}'"
            denial = access_denial(place, task.authorization)
            if denial:
                return denial
    return None


def decode_assignment(x_vec: np.ndarray, num_robots: int) -> list[int]:
    """Map continuous particle coordinates in [0, 1]^N to robot indices {0..M-1}."""
    return [min(num_robots - 1, max(0, int(float(v) * num_robots))) for v in x_vec]


def encode_assignment(indices: list[int], num_robots: int) -> np.ndarray:
    """Inverse of decode_assignment placing each index at its bin center."""
    return np.clip((np.asarray(indices, dtype=float) + 0.5) / max(1, num_robots), 0.0, 1.0 - 1e-6)


def estimate_travel_distance(a_xy: tuple[float, float], b_xy: tuple[float, float]) -> float:
    """Corridor-aware travel distance (routes through central corridor y=0 when crossing rooms)."""
    # PSO evaluates hundreds of candidate allocations per call; running A* for every
    # particle would be way too slow, so this approximates walking distance instead.
    # doesnt need to be exact since PSO only uses it to rank allocations.
    ax, ay = float(a_xy[0]), float(a_xy[1])
    bx, by = float(b_xy[0]), float(b_xy[1])
    if (ay > 1.5 and by < -1.5) or (ay < -1.5 and by > 1.5) or abs(ay - by) > 3.0:
        return abs(ay) + abs(bx - ax) + abs(by)  # force path through central corridor y=0
    return 0.7 * math.hypot(bx - ax, by - ay) + 0.3 * (abs(bx - ax) + abs(by - ay))


def estimate_task_duration(
    start_xy: tuple[float, float],
    task: DeliveryTask,
    nominal_speed: float = 0.35,
    dwell_pickup_s: float = 2.0,
    dwell_drop_s: float = 1.0,
) -> tuple[float, tuple[float, float]]:
    """Estimated seconds from ``start_xy`` to finish ``task``, plus final (x, y)."""
    speed = max(0.05, float(nominal_speed))
    pos = (float(start_xy[0]), float(start_xy[1]))
    sec = 0.0
    if task.pickup and task.stage == "pickup":
        p_xy = find_place(task.pickup) or pos
        sec += estimate_travel_distance(pos, p_xy) / speed + dwell_pickup_s
        pos = (float(p_xy[0]), float(p_xy[1]))
    d_xy = find_place(task.destination) or pos
    sec += estimate_travel_distance(pos, d_xy) / speed + dwell_drop_s
    return sec, (float(d_xy[0]), float(d_xy[1]))


def _extract_robot_init(
    robot_ids: list[str], robot_states: dict[str, dict[str, Any]]
) -> list[tuple[tuple[float, float], float]]:
    out = []
    for rid in robot_ids:
        st = robot_states.get(rid, {})
        pose = st.get("pose", DEFAULT_DOCK_POSES.get(rid, Pose(0.0, 0.0, 0.0)))
        xy = (float(pose.x), float(pose.y)) if hasattr(pose, "x") else (float(pose[0]), float(pose[1]))
        out.append((xy, max(0.0, float(st.get("remaining_s", 0.0)))))
    return out


def _evaluate_assignment(
    indices: list[int],
    tasks: list[DeliveryTask],
    robot_ids: list[str],
    robot_init: list[tuple[tuple[float, float], float]],
    nominal_speed: float,
    dwell_pickup_s: float,
    dwell_drop_s: float,
) -> tuple[float, float]:
    """Return ``(fitness, makespan_s)`` following Lecture 9 makespan + urgency."""
    num_robots = len(robot_ids)
    buckets: list[list[tuple[int, DeliveryTask]]] = [[] for _ in range(num_robots)]
    for t_idx, r_idx in enumerate(indices):
        buckets[r_idx].append((t_idx, tasks[t_idx]))

    c_robots = [0.0] * num_robots
    urgent_sum = 0.0
    for r_idx, assigned in enumerate(buckets):
        # emergencies go first so routine orders dont delay them
        assigned.sort(key=lambda pair: (-pair[1].priority, pair[0]))
        pos, clk = robot_init[r_idx]
        for _, task in assigned:
            dur, pos = estimate_task_duration(pos, task, nominal_speed, dwell_pickup_s, dwell_drop_s)
            clk += dur
            if task.priority >= 5:  # emergency threshold
                urgent_sum += clk
        c_robots[r_idx] = clk

    makespan = max(c_robots) if c_robots else 0.0
    # makespan is the main objective; small 0.15 weight breaks ties toward balanced load
    # while 2.5 keeps urgent deliveries finishing as early as possible
    fitness = makespan + 0.15 * sum(c_robots) + 2.5 * urgent_sum
    return float(fitness), float(makespan)


def _greedy_priority_distance(
    tasks: list[DeliveryTask],
    robot_ids: list[str],
    robot_init: list[tuple[tuple[float, float], float]],
    nominal_speed: float,
    dwell_pickup_s: float,
    dwell_drop_s: float,
    load_weight: float = 1.0,
) -> list[int]:
    """Assign tasks in priority-queue order to the nearest/earliest robot."""
    heap: list[tuple[int, int]] = []
    for idx, task in enumerate(tasks):
        heapq.heappush(heap, (-int(task.priority), idx))

    r_pos = [xy for xy, _ in robot_init]
    r_time = [rem for _, rem in robot_init]
    speed = max(0.05, float(nominal_speed))
    indices = [0] * len(tasks)

    while heap:
        _, idx = heapq.heappop(heap)
        task = tasks[idx]
        first_xy = find_place(task.pickup) if (task.pickup and task.stage == "pickup") else find_place(task.destination)
        best_r, best_cost = 0, float("inf")
        for r_idx in range(len(robot_ids)):
            target = first_xy or r_pos[r_idx]
            cost = load_weight * r_time[r_idx] + estimate_travel_distance(r_pos[r_idx], target) / speed
            if cost < best_cost:
                best_cost, best_r = cost, r_idx
        dur, end_xy = estimate_task_duration(r_pos[best_r], task, speed, dwell_pickup_s, dwell_drop_s)
        r_time[best_r] += dur
        r_pos[best_r] = end_xy
        indices[idx] = best_r
    return indices


@dataclass
class PSOResult:
    assignments: dict[str, str]
    best_fitness: float
    makespan_s: float
    convergence_history: list[float]
    iterations: int
    rejected: list[tuple[str, str]]
    allocator: str = "pso"


AllocationResult = PSOResult


class _BaseScheduler:
    """Shared filtering and state extraction for fleet task schedulers."""

    name: str = "base"

    def __init__(self, nominal_speed: float = 0.35, dwell_pickup_s: float = 2.0, dwell_drop_s: float = 1.0):
        self.nominal_speed = float(nominal_speed)
        self.dwell_pickup_s = float(dwell_pickup_s)
        self.dwell_drop_s = float(dwell_drop_s)

    @staticmethod
    def _split_valid(tasks: list[DeliveryTask]) -> tuple[list[DeliveryTask], list[tuple[str, str]]]:
        valid, rejected = [], []
        for task in tasks:
            denial = task_access_denial(task)
            if denial:
                rejected.append((task.task_id, denial))
            else:
                valid.append(task)
        return valid, rejected


class GreedyDistanceScheduler(_BaseScheduler):
    """Priority-queue + nearest/earliest robot allocator."""

    name: str = "priority_distance"

    def __init__(self, nominal_speed: float = 0.35, dwell_pickup_s: float = 2.0,
                 dwell_drop_s: float = 1.0, load_weight: float = 1.0):
        super().__init__(nominal_speed, dwell_pickup_s, dwell_drop_s)
        self.load_weight = float(load_weight)

    def allocate(self, tasks: list[DeliveryTask], robot_states: dict[str, dict[str, Any]],
                 seed: int | None = None) -> PSOResult:
        del seed
        valid, rejected = self._split_valid(tasks)
        robot_ids = sorted(robot_states.keys()) if robot_states else list(DEFAULT_ROBOT_IDS)
        if not valid or not robot_ids:
            return PSOResult({}, 0.0, 0.0, [], 1, rejected, allocator=self.name)

        init = _extract_robot_init(robot_ids, robot_states)
        idx_vec = _greedy_priority_distance(
            valid, robot_ids, init, self.nominal_speed, self.dwell_pickup_s, self.dwell_drop_s, self.load_weight
        )
        fit, mk = _evaluate_assignment(
            idx_vec, valid, robot_ids, init, self.nominal_speed, self.dwell_pickup_s, self.dwell_drop_s
        )
        assignments = {valid[k].task_id: robot_ids[idx_vec[k]] for k in range(len(valid))}
        return PSOResult(assignments, fit, mk, [fit], 1, rejected, allocator=self.name)


class DiscretePSOScheduler(_BaseScheduler):
    """Discrete PSO task scheduler matching Dr. Gehad's Lectures 8 & 9."""

    name: str = "pso"

    def __init__(self, swarm_size: int = 24, max_iter: int = 35, w_max: float = 0.9,
                 w_min: float = 0.4, c1: float = 1.5, c2: float = 1.5, v_max: float = 0.35,
                 nominal_speed: float = 0.35, dwell_pickup_s: float = 2.0,
                 dwell_drop_s: float = 1.0, seed: int = 42):
        super().__init__(nominal_speed, dwell_pickup_s, dwell_drop_s)
        self.swarm_size = max(2, int(swarm_size))
        self.max_iter = max(1, int(max_iter))
        self.w_max, self.w_min = float(w_max), float(w_min)
        self.c1, self.c2, self.v_max = float(c1), float(c2), float(v_max)
        self.seed = int(seed)

    def allocate(self, tasks: list[DeliveryTask], robot_states: dict[str, dict[str, Any]],
                 seed: int | None = None) -> PSOResult:
        valid, rejected = self._split_valid(tasks)
        robot_ids = sorted(robot_states.keys()) if robot_states else list(DEFAULT_ROBOT_IDS)
        if not valid or not robot_ids:
            return PSOResult({}, 0.0, 0.0, [], self.max_iter, rejected, allocator=self.name)

        n_tasks, n_robots = len(valid), len(robot_ids)
        init = _extract_robot_init(robot_ids, robot_states)
        rng = np.random.default_rng(self.seed if seed is None else int(seed))

        # seed particle 0 with greedy priority+distance so PSO is guaranteed to be
        # at least as good as the greedy baseline even with a small 24x35 budget
        pos = rng.uniform(0.0, 1.0, size=(self.swarm_size, n_tasks))
        pos[0] = encode_assignment(
            _greedy_priority_distance(valid, robot_ids, init, self.nominal_speed, self.dwell_pickup_s, self.dwell_drop_s),
            n_robots,
        )
        vel = rng.uniform(-self.v_max, self.v_max, size=(self.swarm_size, n_tasks))

        p_best = pos.copy()
        p_best_fit = np.full(self.swarm_size, float("inf"))
        g_best = pos[0].copy()
        g_best_idx = [0] * n_tasks
        g_best_fit, g_best_mk = float("inf"), 0.0
        history: list[float] = []

        for it in range(self.max_iter):
            for i in range(self.swarm_size):
                idx_vec = decode_assignment(pos[i], n_robots)
                fit, mk = _evaluate_assignment(
                    idx_vec, valid, robot_ids, init, self.nominal_speed, self.dwell_pickup_s, self.dwell_drop_s
                )
                if fit < p_best_fit[i]:
                    p_best_fit[i] = fit
                    p_best[i] = pos[i].copy()
                if fit < g_best_fit:
                    g_best_fit, g_best_mk = fit, mk
                    g_best = pos[i].copy()
                    g_best_idx = list(idx_vec)
            history.append(float(g_best_fit))

            w = self.w_max - (self.w_max - self.w_min) * (it / max(1, self.max_iter - 1))
            r1 = rng.uniform(0.0, 1.0, size=pos.shape)
            r2 = rng.uniform(0.0, 1.0, size=pos.shape)
            vel = np.clip(w * vel + self.c1 * r1 * (p_best - pos) + self.c2 * r2 * (g_best - pos), -self.v_max, self.v_max)
            pos = np.clip(pos + vel, 0.0, 1.0 - 1e-6)

        assignments = {valid[k].task_id: robot_ids[g_best_idx[k]] for k in range(n_tasks)}
        return PSOResult(assignments, float(g_best_fit), float(g_best_mk), history, self.max_iter, rejected, allocator=self.name)


def make_scheduler(
    allocator: str = "pso",
    *,
    nominal_speed: float = 0.35,
    swarm_size: int = 24,
    max_iter: int = 35,
    seed: int = 42,
) -> _BaseScheduler:
    """Build either the Discrete PSO or Priority+Distance scheduler."""
    key = str(allocator).strip().lower()
    if key == "priority_distance":
        return GreedyDistanceScheduler(nominal_speed=nominal_speed)
    if key == "pso":
        return DiscretePSOScheduler(swarm_size=swarm_size, max_iter=max_iter, nominal_speed=nominal_speed, seed=seed)
    raise ValueError(f"allocator must be one of {ALLOCATORS}, got '{allocator}'")


# ---------------------------------------------------------------------------
# 3. Prioritized Path-Penalty Planning & Peer Safety Control
# ---------------------------------------------------------------------------

def build_peer_path_penalty(
    shape: tuple[int, int],
    info: Any,
    peer_paths: list[tuple[np.ndarray, int]],
    peer_poses: list[tuple[float, float]] = (),
    base_weight: float = 6.0,
    decay_m: float = 4.0,
    radius_m: float = 0.55,
    max_dist_m: float = 12.0,
) -> np.ndarray | None:
    """Build a soft traversal-cost grid along higher-priority peers' remaining paths.

    Slices each peer's path at ``nav.index`` (ignoring already-traveled cells) and
    decays cost exponentially by distance (``base_weight * exp(-cum_dist / decay_m)``)
    so near-term conflicts weigh most. Works identically with A* and Dijkstra.
    """
    if not peer_paths and not peer_poses:
        return None
    h, w = shape
    res = float(info.resolution)
    rad_cells = max(1, int(math.ceil(radius_m / res)))
    yy, xx = np.ogrid[-rad_cells:rad_cells + 1, -rad_cells:rad_cells + 1]
    dr, dc = np.nonzero(yy * yy + xx * xx <= rad_cells * rad_cells)
    dr, dc = dr - rad_cells, dc - rad_cells

    pen = np.zeros((h, w), dtype=np.float32)
    any_stamped = False

    def stamp(px: float, py: float, weight: float) -> None:
        nonlocal any_stamped
        c0 = int(math.floor((px - info.origin_x) / res))
        r0 = int(math.floor((py - info.origin_y) / res))
        rr, cc = r0 + dr, c0 + dc
        ok = (rr >= 0) & (rr < h) & (cc >= 0) & (cc < w)
        if ok.any():
            r_idx, c_idx = rr[ok], cc[ok]
            pen[r_idx, c_idx] = np.maximum(pen[r_idx, c_idx], weight)
            any_stamped = True

    for px, py in peer_poses:
        stamp(px, py, base_weight)

    for path, idx in peer_paths:
        if path is None or len(path) == 0:
            continue
        start = max(0, min(int(idx), len(path) - 1))
        seg = np.asarray(path[start:], dtype=float)
        cum_d = 0.0
        last_stamped = -1.0
        for k in range(len(seg)):
            if k > 0:
                cum_d += math.hypot(seg[k, 0] - seg[k - 1, 0], seg[k, 1] - seg[k - 1, 1])
            if cum_d > max_dist_m:
                break
            if cum_d - last_stamped >= 0.25 or k == 0:
                stamp(float(seg[k, 0]), float(seg[k, 1]), base_weight * math.exp(-cum_d / decay_m))
                last_stamped = cum_d

    return pen if any_stamped else None


class DoorwayRegistry:
    """Claims nearby doorways and a short lookahead ribbon along each robot's route."""

    def __init__(self, doorways: dict[str, tuple[float, float]] | None = None):
        self.doorways = dict(HOSPITAL_DOORWAYS if doorways is None else doorways)

    def doorway_distance(self, name: str, xy: tuple[float, float]) -> float:
        center = self.doorways.get(name)
        return float("inf") if center is None else math.hypot(float(xy[0]) - center[0], float(xy[1]) - center[1])

    def doorways_near_points(self, points: list[tuple[float, float]], radius_m: float = 1.15) -> list[str]:
        return [
            name for name, (dx, dy) in self.doorways.items()
            if any(math.hypot(px - dx, py - dy) <= radius_m for px, py in points)
        ]

    def build_reservation(
        self, robot_id: str, pose: Pose, path: np.ndarray | None, path_index: int,
        priority: int, stamp: float, ttl_s: float = 1.5, lookahead_m: float = 1.7,
        doorway_radius_m: float = 1.15, sample_step_m: float = 0.4,
    ) -> CorridorReservation:
        lookahead_xy: list[tuple[float, float]] = [(float(pose.x), float(pose.y))]
        if path is not None and len(path) > 0:
            idx = max(0, min(int(path_index), len(path) - 1))
            seg = np.asarray(path[idx:], dtype=float)
            cum, last_pt, prev = 0.0, lookahead_xy[0], (float(seg[0, 0]), float(seg[0, 1]))
            for k in range(len(seg)):
                pt = (float(seg[k, 0]), float(seg[k, 1]))
                if k > 0:
                    cum += math.hypot(pt[0] - prev[0], pt[1] - prev[1])
                prev = pt
                if cum > lookahead_m:
                    break
                if math.hypot(pt[0] - last_pt[0], pt[1] - last_pt[1]) >= sample_step_m:
                    lookahead_xy.append(pt)
                    last_pt = pt
            if math.hypot(prev[0] - last_pt[0], prev[1] - last_pt[1]) > 0.05 and cum <= lookahead_m + 0.5:
                lookahead_xy.append(prev)
        doors = self.doorways_near_points(lookahead_xy, radius_m=doorway_radius_m)
        return CorridorReservation(robot_id, int(priority), float(stamp), float(ttl_s), doors, lookahead_xy)


class PeerSafetyGuard:
    """Layer 1: doorway right-of-way; Layer 2: peer separation; Layer 3: deadlock sidestep."""

    HARD_PEER_DIST = 0.72
    SOFT_PEER_DIST = 1.05
    CONFLICT_LOOKAHEAD_DIST = 0.82
    PATH_CLEAR_DIST = 2.0 * ROBOT.footprint_radius + 0.25
    MAX_YIELD_PEER_DIST = 2.40
    MAX_EQUAL_YIELD_S = 4.0
    DEADLOCK_DIST = 2.40
    DEADLOCK_TRIGGER_S = 3.0
    SIDESTEP_DURATION_S = 2.5
    BEACON_TTL_S = 1.0

    def __init__(self, doorways: DoorwayRegistry | None = None,
                 dist_grid: np.ndarray | None = None, info: Any = None):
        self.doorways = doorways or DoorwayRegistry()
        self.dist_grid = dist_grid
        self.info = info
        self.yield_count = 0
        self.deadlock_breaks = 0
        self.evasion_count = 0
        self._block_timers: dict[str, float] = {}
        self._yield_timers: dict[str, float] = {}
        self._yield_cooldown_until: dict[str, float] = {}
        self._sidestep_until: dict[str, float] = {}
        self._replan_needed: dict[str, bool] = {}

    @staticmethod
    def _fresh_peers(robot_id: str, peer_beacons: dict[str, FleetBeacon], now: float) -> list[FleetBeacon]:
        return [b for pid, b in peer_beacons.items() if pid != robot_id and b.is_fresh(now, PeerSafetyGuard.BEACON_TTL_S)]

    def _peer_is_ahead(self, pose: Pose, peer_xy: tuple[float, float], min_cos: float = -0.15) -> bool:
        dx, dy = peer_xy[0] - pose.x, peer_xy[1] - pose.y
        dist = math.hypot(dx, dy)
        return dist < 1e-6 or ((dx * math.cos(pose.theta) + dy * math.sin(pose.theta)) / dist) > min_cos

    def _find_reservation_conflict(
        self, my_res: CorridorReservation | None, my_pose: Pose,
        peer_reservations: dict[str, CorridorReservation], peer_beacons: dict[str, FleetBeacon], now: float,
    ) -> tuple[str | None, str]:
        if my_res is None or not my_res.is_active(now) or my_res.priority <= 0:
            return None, ""
        my_id, my_prio = my_res.robot_id, my_res.priority

        for pid, peer_res in peer_reservations.items():
            if pid == my_id or not peer_res.is_active(now):
                continue
            beacon = peer_beacons.get(pid)
            if beacon is not None and not beacon.is_fresh(now, self.BEACON_TTL_S):
                continue
            if beacon is not None and math.hypot(beacon.x - my_pose.x, beacon.y - my_pose.y) > self.MAX_YIELD_PEER_DIST:
                continue
            if my_prio >= 5 and peer_res.priority < 5:
                continue  # Emergency tasks never yield to routine tasks.

            shared_doors = set(my_res.doorways) & set(peer_res.doorways)
            look_dist = min(
                (math.hypot(ax - bx, ay - by) for ax, ay in my_res.lookahead_xy for bx, by in peer_res.lookahead_xy),
                default=float("inf"),
            )
            if not shared_doors and look_dist >= self.CONFLICT_LOOKAHEAD_DIST:
                continue
            if not shared_doors and beacon is not None and not self._peer_is_ahead(my_pose, (beacon.x, beacon.y)):
                continue  # Never brake in front of a peer trailing behind us.

            if peer_res.priority > my_prio:
                return pid, f"yield doorway/corridor to higher-priority peer {pid} (P{peer_res.priority} > P{my_prio})"
            if peer_res.priority == my_prio and shared_doors:
                door = sorted(shared_doors)[0]
                my_d = self.doorways.doorway_distance(door, (my_pose.x, my_pose.y))
                peer_d = self.doorways.doorway_distance(door, (beacon.x, beacon.y)) if beacon else float("inf")
                if peer_d + 0.05 < my_d or (abs(peer_d - my_d) <= 0.05 and my_id > pid):
                    return pid, f"yield {door} to {pid} (closer or lower id)"
            elif peer_res.priority == my_prio and my_id > pid and look_dist < self.CONFLICT_LOOKAHEAD_DIST:
                return pid, f"yield lookahead to {pid}"
        return None, ""

    def check_reservation_yield(
        self, my_res: CorridorReservation | None, my_pose: Pose,
        peer_reservations: dict[str, CorridorReservation], peer_beacons: dict[str, FleetBeacon], now: float,
    ) -> tuple[bool, str]:
        pid, reason = self._find_reservation_conflict(my_res, my_pose, peer_reservations, peer_beacons, now)
        return (pid is not None), reason

    def update_deadlock(
        self, robot_id: str, pose: Pose, cmd_v: float, my_priority: int,
        peer_beacons: dict[str, FleetBeacon], now: float, dt: float = 0.05, my_state: str = "moving",
    ) -> bool:
        if my_priority <= 0 or my_state == "dwell" or now < self._sidestep_until.get(robot_id, -1.0):
            self._block_timers[robot_id] = 0.0
            return False

        blocking: list[FleetBeacon] = []
        if cmd_v < 0.10:
            for b in self._fresh_peers(robot_id, peer_beacons, now):
                d = math.hypot(b.x - pose.x, b.y - pose.y)
                if d <= self.DEADLOCK_DIST and b.v < 0.10 and (b.priority > 0 or d < 0.90):
                    blocking.append(b)

        must_break = any(
            (b.priority == 0)
            or (b.priority > my_priority)
            or (b.priority == my_priority and robot_id > b.robot_id)
            for b in blocking
        )
        if not must_break:
            self._block_timers[robot_id] = max(0.0, self._block_timers.get(robot_id, 0.0) - dt)
            return False

        timer = self._block_timers.get(robot_id, 0.0) + dt
        self._block_timers[robot_id] = timer
        if timer >= self.DEADLOCK_TRIGGER_S:
            self._block_timers[robot_id] = 0.0
            self._sidestep_until[robot_id] = now + self.SIDESTEP_DURATION_S
            self._replan_needed[robot_id] = True
            self.deadlock_breaks += 1
            return True
        return False

    def consume_replan_request(self, robot_id: str) -> bool:
        return bool(self._replan_needed.pop(robot_id, False))

    def _safe_escape_arc(
        self, pose: Pose, peers: list[FleetBeacon], rear_clear: float,
        avoid_path: list[tuple[float, float]] | None = None,
    ) -> tuple[float, float]:
        """Pick a wall-checked maneuver away from nearby peers and (optionally) a peer's path."""
        cands = [(0.25, 0.0), (0.24, 0.95), (0.24, -0.95), (0.0, 1.0), (0.0, -1.0)]
        if rear_clear > 0.35:
            cands.extend([(-0.22, 0.0), (-0.20, 0.90), (-0.20, -0.90)])

        cur_path_d = (
            min((math.hypot(pose.x - px, pose.y - py) for px, py in avoid_path), default=0.0)
            if avoid_path else 0.0
        )
        best, best_score = (0.0, 0.0), -1e9
        for v_c, w_c in cands:
            x, y, th = pose.x, pose.y, pose.theta
            min_wall, min_peer, ok = 1.0, float("inf"), True
            for _ in range(10):
                x += v_c * math.cos(th) * 0.05
                y += v_c * math.sin(th) * 0.05
                th += w_c * 0.05
                if self.dist_grid is not None and self.info is not None:
                    c = int(math.floor((x - self.info.origin_x) / self.info.resolution))
                    r = int(math.floor((y - self.info.origin_y) / self.info.resolution))
                    if not (0 <= r < self.dist_grid.shape[0] and 0 <= c < self.dist_grid.shape[1]):
                        ok = False
                        break
                    wd = float(self.dist_grid[r, c])
                    if wd <= ROBOT.footprint_radius + 0.16:
                        ok = False
                        break
                    min_wall = min(min_wall, wd)
                min_peer = min(min_peer, min(math.hypot(x - b.x, y - b.y) for b in peers))
            if not ok or min_peer <= 2.0 * ROBOT.footprint_radius + 0.02:
                continue
            if avoid_path:
                end_path_d = min((math.hypot(x - px, y - py) for px, py in avoid_path), default=0.0)
                if end_path_d <= cur_path_d + 0.02:
                    continue
                score = end_path_d + 0.5 * min_peer + 0.45 * min(min_wall, 1.0) - 0.02 * abs(w_c)
            else:
                score = min_peer + 0.45 * min(min_wall, 1.0) - 0.02 * abs(w_c)
            if score > best_score:
                best_score, best = score, (v_c, w_c)
        return best

    def filter_cmd_for_peers(
        self, robot_id: str, pose: Pose, cmd_v: float, cmd_w: float, my_priority: int,
        my_res: CorridorReservation | None, peer_reservations: dict[str, CorridorReservation],
        peer_beacons: dict[str, FleetBeacon], now: float, dt: float = 0.05,
        rear_clear: float = 0.0, my_state: str = "moving",
    ) -> tuple[float, float, str]:
        peers = self._fresh_peers(robot_id, peer_beacons, now)
        if not peers:
            return cmd_v, cmd_w, "pass"

        closest = min(peers, key=lambda b: math.hypot(b.x - pose.x, b.y - pose.y))
        closest_d = math.hypot(closest.x - pose.x, closest.y - pose.y)
        if my_priority <= 0 and my_state == "idle" and closest_d >= self.HARD_PEER_DIST:
            self._block_timers[robot_id] = 0.0
            return 0.0, 0.0, "idle"

        yield_pid, reason = self._find_reservation_conflict(my_res, pose, peer_reservations, peer_beacons, now)
        should_yield = yield_pid is not None
        if should_yield and "higher-priority" not in reason:
            if now < self._yield_cooldown_until.get(robot_id, -1.0):
                should_yield = False
            else:
                yt = self._yield_timers.get(robot_id, 0.0) + dt
                if yt >= self.MAX_EQUAL_YIELD_S - 1e-6:
                    self._yield_timers[robot_id] = 0.0
                    self._yield_cooldown_until[robot_id] = now + 3.0
                    should_yield = False
                    self._replan_needed[robot_id] = True
                else:
                    self._yield_timers[robot_id] = yt
        else:
            self._yield_timers[robot_id] = 0.0

        # check hard_stop before update_deadlock so nose-to-nose stops pass v_eff=0;
        # passing raw cmd_v (0.35 m/s) hid the freeze from the <0.10 m/s deadlock detector
        is_hard_stop = closest_d < self.HARD_PEER_DIST and self._peer_is_ahead(pose, (closest.x, closest.y))
        v_eff = 0.0 if (should_yield or is_hard_stop) else cmd_v
        self.update_deadlock(robot_id, pose, v_eff, my_priority, peer_beacons, now, dt=dt, my_state=my_state)

        # Union nearby peers' lookahead paths so a yielding robot avoids all nearby paths in a 3-robot cluster.
        avoid_path: list[tuple[float, float]] = []
        if yield_pid is not None and yield_pid in peer_reservations:
            avoid_path.extend(peer_reservations[yield_pid].lookahead_xy)
        for b in peers:
            if b.robot_id == yield_pid:
                continue
            if math.hypot(b.x - pose.x, b.y - pose.y) <= self.MAX_YIELD_PEER_DIST:
                pres = peer_reservations.get(b.robot_id)
                if pres is not None and pres.is_active(now) and pres.lookahead_xy:
                    avoid_path.extend(pres.lookahead_xy)
        avoid_arg = avoid_path if avoid_path else None

        if now < self._sidestep_until.get(robot_id, -1.0):
            return (*self._safe_escape_arc(pose, peers, rear_clear, avoid_path=avoid_arg), "yield_sidestep")

        if closest_d < self.HARD_PEER_DIST and self._peer_is_ahead(pose, (closest.x, closest.y)):
            self.evasion_count += 1
            if closest_d < 2.0 * ROBOT.footprint_radius + 0.04:
                return (*self._safe_escape_arc(pose, peers, rear_clear), "hard_evade")
            return 0.0, 0.0, "hard_stop"

        if should_yield:
            self.yield_count += 1
            if avoid_arg:
                dist_to_path = min(math.hypot(pose.x - px, pose.y - py) for px, py in avoid_arg)
                if dist_to_path < self.PATH_CLEAR_DIST:
                    v_pull, w_pull = self._safe_escape_arc(pose, peers, rear_clear, avoid_path=avoid_arg)
                    if v_pull != 0.0 or w_pull != 0.0:
                        return v_pull, w_pull, "yield_pull_aside"
            return 0.0, 0.0, "yield_reservation"

        # Soft passing zone: slow down and nudge away from peer's lateral offset.
        if closest_d < self.SOFT_PEER_DIST and self._peer_is_ahead(pose, (closest.x, closest.y), min_cos=0.15):
            dx, dy = closest.x - pose.x, closest.y - pose.y
            ry = -dx * math.sin(pose.theta) + dy * math.cos(pose.theta)
            scale = max(0.35, min(1.0, (closest_d - self.HARD_PEER_DIST) / (self.SOFT_PEER_DIST - self.HARD_PEER_DIST)))
            steer = -0.35 if abs(ry) < 0.08 or ry > 0 else 0.35
            return cmd_v * scale, max(-ROBOT.max_angular_velocity, min(ROBOT.max_angular_velocity, cmd_w + steer)), "right_hand_bias"

        return cmd_v, cmd_w, "pass"


# ---------------------------------------------------------------------------
# 4. Unified Multi-Robot Fleet Orchestrator
# ---------------------------------------------------------------------------

class SwarmFleet:
    """Runs N BEMO ``MissionController``s + scheduler + /fleet/* comms + 3-layer guard."""

    def __init__(
        self,
        grid: np.ndarray,
        info: Any,
        robot_ids: tuple[str, ...] = DEFAULT_ROBOT_IDS,
        dock_poses: dict[str, Pose] | None = None,
        scheduler: _BaseScheduler | None = None,
        allocator: str = "pso",
        safety_guard: PeerSafetyGuard | None = None,
        doorway_registry: DoorwayRegistry | None = None,
        controller_kwargs: dict[str, Any] | None = None,
        on_event: Callable[[float, str, str, str], None] | None = None,
    ):
        self.grid, self.info = grid, info
        self.robot_ids = tuple(robot_ids)
        self.on_event = on_event
        base_docks = DEFAULT_DOCK_POSES if dock_poses is None else dock_poses
        self.dock_poses = {rid: base_docks[rid] for rid in self.robot_ids}

        kwargs = dict(controller_kwargs or {})
        kwargs.setdefault("algorithm", DEFAULT_ALGORITHM)
        kwargs.setdefault("speed", 0.35)
        self.speed = float(kwargs["speed"])
        self.scheduler = scheduler or make_scheduler(allocator, nominal_speed=self.speed)
        self.doorways = doorway_registry or DoorwayRegistry()

        self.controllers: dict[str, MissionController] = {}
        self.poses: dict[str, Pose] = {}
        self.beacons: dict[str, FleetBeacon] = {}
        self.reservations: dict[str, CorridorReservation] = {}
        self.assigned_queues: dict[str, list[DeliveryTask]] = {rid: [] for rid in self.robot_ids}
        self._task_specs: dict[str, DeliveryTask] = {}
        self._retried_tasks: set[str] = set()
        self._carried_by: dict[str, str] = {}
        self.pending_tasks: list[DeliveryTask] = []
        self.assignments_log: list[TaskAssignment] = []
        self.rejected: list[tuple[str, str]] = []
        self.known_ids: set[str] = set()
        self.events: list[tuple[float, str, str, str]] = []
        self.last_pso_result: PSOResult | None = None
        self.pso_runs = 0
        self.preemptions = 0
        self.t = 0.0

        for rid in self.robot_ids:
            # faster turns cost a task and 3x the time in the 3-robot run with people: keep 1.5
            kwargs.setdefault("turn_gain", 1.5)
            self.controllers[rid] = MissionController(
                grid, info, on_event=lambda t, ev, tk, dt, r=rid: self._on_ctrl_event(t, ev, r, tk, dt), **kwargs
            )
            p = self.dock_poses[rid]
            self.poses[rid] = Pose(p.x, p.y, p.theta)
            self.beacons[rid] = FleetBeacon(rid, 0.0, p.x, p.y, p.theta)

        sample_layer = self.controllers[self.robot_ids[0]].layer
        self.safety = safety_guard or PeerSafetyGuard(self.doorways, sample_layer.dist, info)

    def _emit(self, t: float, event: str, entity: str, detail: str) -> None:
        self.events.append((round(t, 2), event, entity, detail))
        if self.on_event:
            self.on_event(t, event, entity, detail)

    def _on_ctrl_event(self, t: float, event: str, rid: str, task: DeliveryTask | None, detail: str) -> None:
        msg = f"{task.task_id}: {detail}" if task else detail
        self._emit(t, event, rid, msg)

    def set_speed(self, speed: float) -> None:
        self.speed = max(0.05, min(1.0, float(speed)))
        self.scheduler.nominal_speed = self.speed
        for ctrl in self.controllers.values():
            ctrl.set_speed(self.speed)
        self._emit(self.t, "SPEED", "fleet", f"fleet speed set to {self.speed:.2f} m/s")

    def _robot_schedule_states(self) -> dict[str, dict[str, Any]]:
        states = {}
        for rid, ctrl in self.controllers.items():
            pose = self.poses[rid]
            rem_s, end_xy = 0.0, (pose.x, pose.y)
            if ctrl.active is not None:
                rem_s, end_xy = estimate_task_duration(end_xy, ctrl.active, self.speed)
            for qt in ctrl.queue.snapshot():
                dur, end_xy = estimate_task_duration(end_xy, qt, self.speed)
                rem_s += dur
            for qt in self.assigned_queues[rid]:
                dur, end_xy = estimate_task_duration(end_xy, qt, self.speed)
                rem_s += dur
            states[rid] = {"pose": Pose(end_xy[0], end_xy[1], pose.theta), "remaining_s": rem_s}
        return states

    def _preempt_for_emergency(self, urgent_task: DeliveryTask, t: float) -> bool:
        """If all robots run lower-priority tasks, pause the closest one and assign the emergency directly."""
        if urgent_task.priority < 5 or any(ctrl.active is None for ctrl in self.controllers.values()):
            return False
        candidates = [(rid, ctrl) for rid, ctrl in self.controllers.items() if should_preempt(ctrl.active, urgent_task)]
        if not candidates:
            return False
        stop_xy = find_place(urgent_task.pickup) if (urgent_task.pickup and urgent_task.stage == "pickup") else find_place(urgent_task.destination)
        best_rid, best_ctrl = min(
            candidates,
            key=lambda item: (
                math.hypot(self.poses[item[0]].x - stop_xy[0], self.poses[item[0]].y - stop_xy[1]) if stop_xy else 0.0,
                item[1].active.priority,
            ),
        )
        interrupted = best_ctrl.active
        best_ctrl.log("PREEMPTED", interrupted, f"interrupted by {urgent_task.task_id} (priority {urgent_task.priority})")
        if interrupted.task_id in best_ctrl.metrics:
            best_ctrl.metrics[interrupted.task_id]["preemptions"] += 1
            best_ctrl.metrics[interrupted.task_id]["status"] = "PREEMPTED"
            best_ctrl.metrics[interrupted.task_id]["t_paused"] = t
        best_ctrl.active, best_ctrl.nav, best_ctrl.state = None, None, "idle"
        if interrupted.pickup and interrupted.stage == "delivery":
            # Item is already physically on board best_rid: keep delivery pinned to its carrier.
            self._carried_by[interrupted.task_id] = best_rid
            self.assigned_queues[best_rid].append(interrupted)
        else:
            self.pending_tasks.append(interrupted)
        # submit directly to the preempted robot instead of pending_tasks, otherwise
        # reallocate() can hand the emergency to a busy peer while this robot resumes its old task
        best_ctrl.submit(urgent_task, t=t)
        self.preemptions += 1
        self._emit(t, "FLEET_PREEMPT", best_rid, f"preempted {interrupted.task_id} for {urgent_task.task_id}")
        return True

    def submit_task(self, task: DeliveryTask | dict[str, Any], t: float | None = None) -> tuple[bool, str]:
        return self.submit_tasks([task], t=t)[0][1:]

    def submit_tasks(self, tasks: list[DeliveryTask | dict[str, Any]], t: float | None = None) -> list[tuple[str, bool, str]]:
        if t is not None:
            self.t = float(t)
        outcomes: list[tuple[str, bool, str]] = []
        accepted = 0
        has_emergency = False
        for item in tasks:
            task = DeliveryTask.from_dict(item) if isinstance(item, dict) else item
            if task.task_id in self.known_ids:
                reason = f"task id '{task.task_id}' already exists"
                outcomes.append((task.task_id, False, reason))
                self._emit(self.t, "REJECTED", task.task_id, reason)
                continue
            denial = task_access_denial(task)
            if denial:
                self.known_ids.add(task.task_id)
                self.rejected.append((task.task_id, denial))
                outcomes.append((task.task_id, False, denial))
                self._emit(self.t, "ACCESS_DENIED", task.task_id, denial)
                continue
            self.known_ids.add(task.task_id)
            if task.priority >= 5:
                has_emergency = True
            if not self._preempt_for_emergency(task, self.t):
                self.pending_tasks.append(task)
            accepted += 1
            outcomes.append((task.task_id, True, "accepted"))
            self._emit(self.t, "ACCEPTED", task.task_id, f"priority {task.priority}, auth {task.authorization}")
        if accepted > 0:
            self.reallocate(self.t, reshuffle=has_emergency)
        return outcomes

    def _is_pinned_to_carrier(self, tk: DeliveryTask, rid: str) -> bool:
        return self._carried_by.get(tk.task_id) == rid or bool(tk.pickup and tk.stage == "delivery")

    def reallocate(self, t: float | None = None, reshuffle: bool = False) -> PSOResult | None:
        if t is not None:
            self.t = float(t)
        pool = list(self.pending_tasks)
        if reshuffle:
            for rid in self.robot_ids:
                pinned: list[DeliveryTask] = []
                for tk in self.assigned_queues[rid]:
                    if self._is_pinned_to_carrier(tk, rid):
                        self._carried_by[tk.task_id] = rid
                        pinned.append(tk)
                    else:
                        pool.append(tk)
                self.assigned_queues[rid] = pinned
        self.pending_tasks.clear()
        if not pool:
            return None

        res = self.scheduler.allocate(pool, self._robot_schedule_states())
        self.last_pso_result = res
        self.pso_runs += 1
        by_id = {tk.task_id: tk for tk in pool}
        for tid, rid in res.assignments.items():
            tk = by_id[tid]
            self._task_specs[tid] = DeliveryTask(
                task_id=tk.task_id, pickup=tk.pickup, destination=tk.destination,
                priority=tk.priority, authorization=tk.authorization,
                payload=tk.payload, stage="pickup" if tk.pickup else "delivery",
            )
            self.assigned_queues[rid].append(tk)
            self.assignments_log.append(TaskAssignment(tid, rid, tk.priority, res.best_fitness, res.iterations, self.t, res.allocator))
        for rid in self.robot_ids:
            self.assigned_queues[rid].sort(key=lambda tk: (-tk.priority, tk.task_id))
            self._dispatch_if_idle(rid, self.t)
        self._emit(self.t, "PSO_ALLOCATED" if res.allocator == "pso" else "ALLOCATED",
                   res.allocator, f"assigned {len(res.assignments)} tasks, fit={res.best_fitness:.1f}")
        return res

    def _reassign_failed_pickup(self, failed_rid: str, task_id: str, t: float) -> bool:
        """Give an idle peer one retry if a robot failed before picking up the item."""
        if task_id in self._retried_tasks or task_id not in self._task_specs:
            return False
        spec = self._task_specs[task_id]
        idle_peers = [
            pid for pid in self.robot_ids
            if pid != failed_rid
            and self.controllers[pid].active is None
            and self.controllers[pid].state != "dwell"
            and not len(self.controllers[pid].queue)
            and not self.assigned_queues[pid]
        ]
        if not idle_peers:
            return False
        best_peer = min(
            idle_peers,
            key=lambda pid: estimate_task_duration((self.poses[pid].x, self.poses[pid].y), spec, self.speed)[0],
        )
        self._retried_tasks.add(task_id)
        fctrl = self.controllers[failed_rid]
        if task_id in fctrl.failed:
            fctrl.failed.remove(task_id)
        fresh = DeliveryTask(
            task_id=spec.task_id, pickup=spec.pickup, destination=spec.destination,
            priority=spec.priority, authorization=spec.authorization,
            payload=spec.payload, stage="pickup" if spec.pickup else "delivery",
        )
        self.assigned_queues[best_peer].insert(0, fresh)
        self._dispatch_if_idle(best_peer, t)
        self._emit(t, "FAILOVER_RETRY", best_peer, f"reassigned pre-pickup failed {task_id} from {failed_rid}")
        return True

    def _dispatch_if_idle(self, rid: str, t: float) -> None:
        ctrl = self.controllers[rid]
        if ctrl.active is None and ctrl.state != "dwell" and not len(ctrl.queue) and self.assigned_queues[rid]:
            next_task = self.assigned_queues[rid].pop(0)
            ctrl.known_ids.discard(next_task.task_id)
            ctrl.submit(next_task, t=t)

    def _peer_penalty_for(self, robot_id: str, my_prio: int) -> np.ndarray | None:
        """Soft A*/Dijkstra cost along higher-priority peers' remaining future paths."""
        peer_paths: list[tuple[np.ndarray, int]] = []
        peer_poses: list[tuple[float, float]] = []
        for pid, pctrl in self.controllers.items():
            if pid == robot_id:
                continue
            pprio = pctrl.active.priority if pctrl.active is not None else 0
            higher = (pprio > my_prio) or (pprio == my_prio and pid < robot_id)
            if not higher:
                continue
            if pctrl.nav is not None and pctrl.nav.path is not None and len(pctrl.nav.path) > 0:
                peer_paths.append((pctrl.nav.path, pctrl.nav.index))
            p = self.poses.get(pid)
            if p is not None and pprio > 0:
                peer_poses.append((p.x, p.y))
        return build_peer_path_penalty(self.grid.shape, self.info, peer_paths, peer_poses)

    def step_robot(self, robot_id: str, t: float, pose: Pose, scan: Scan | None, rear_scan: Scan | None = None) -> tuple[float, float]:
        self.t = float(t)
        self.poses[robot_id] = pose
        ctrl = self.controllers[robot_id]
        self._dispatch_if_idle(robot_id, t)

        peer_xys = [
            (b.x, b.y) for pid, b in self.beacons.items()
            if pid != robot_id and (b.stamp == 0.0 or b.is_fresh(t, self.safety.BEACON_TTL_S))
        ]
        # Refresh prioritized path penalty right before planning or replanning.
        if ctrl.active is not None and (ctrl.nav is None or t >= ctrl.next_replan_t):
            ctrl.extra_penalty = self._peer_penalty_for(robot_id, ctrl.active.priority)
        prev_tid = ctrl.active.task_id if ctrl.active is not None else None
        prev_stage = ctrl.active.stage if ctrl.active is not None else None
        v_raw, w_raw = ctrl.step(t, pose, scan, rear_scan=rear_scan, peer_xys=peer_xys)
        if prev_tid is not None and prev_stage == "pickup" and prev_tid in ctrl.failed:
            self._reassign_failed_pickup(robot_id, prev_tid, t)

        prio = ctrl.active.priority if ctrl.active is not None else 0
        res = self.doorways.build_reservation(
            robot_id, pose, ctrl.nav.path if ctrl.nav is not None else None,
            ctrl.nav.index if ctrl.nav is not None else 0, prio, t,
        )
        self.reservations[robot_id] = res

        v_out, w_out, action = self.safety.filter_cmd_for_peers(
            robot_id, pose, v_raw, w_raw, prio, res, self.reservations, self.beacons,
            t, dt=ctrl.dt, rear_clear=ctrl.rear, my_state=ctrl.state,
        )
        if ctrl.controller not in ("ddqn", "ppo") or os.environ.get("BEMO_RL_SHIELD", "1") != "0":
            v_out, w_out = ctrl.wall_guard(pose, v_out, w_out)   # peer steering is not wall-checked
        # only pause the 8s stuck-progress timer during intentional yielding, not hard_stop,
        # so the stuck recovery backstop still fires if two robots stay nose-to-nose
        if action in ("yield_reservation", "yield_pull_aside") and ctrl.progress_pose is not None:
            ctrl.progress_t += ctrl.dt
        if self.safety.consume_replan_request(robot_id) and ctrl.active is not None:
            if peer_xys:
                # Seed temporary (1.5 s) peer footprints once so deadlock A* replans around peers.
                ring = np.array(
                    [(px + dx, py + dy) for px, py in peer_xys
                     for dx, dy in ((0.0, 0.0), (0.25, 0.0), (-0.25, 0.0), (0.0, 0.25), (0.0, -0.25))],
                    dtype=float,
                )
                ctrl.layer.update(t, ring)
            ctrl._replan("deadlock break")

        state_label = ctrl.state
        if ctrl.active is not None and ctrl.state == "idle":
            if action in ("yield_reservation", "yield_pull_aside"):
                state_label = "yielding"
            elif action in ("hard_stop", "hard_evade", "yield_sidestep"):
                state_label = "evading"
            else:
                state_label = "moving"

        self.beacons[robot_id] = FleetBeacon(
            robot_id=robot_id, stamp=t, x=pose.x, y=pose.y, theta=pose.theta, v=v_out, w=w_out,
            state=state_label, task_id=ctrl.active.task_id if ctrl.active else "",
            priority=prio, authorization=ctrl.active.authorization if ctrl.active else 1,
            target=ctrl.active.target if ctrl.active else "", queue_len=len(self.assigned_queues[robot_id]) + len(ctrl.queue),
        )
        return v_out, w_out

    def all_done(self) -> bool:
        return (
            not self.pending_tasks
            and all(not self.assigned_queues[rid] and not self.controllers[rid].busy() and self.controllers[rid].state != "dwell"
                    for rid in self.robot_ids)
        )

    def fleet_summary(self) -> dict[str, Any]:
        completed, failed = [], []
        total_dist, total_replans, total_wait = 0.0, 0, 0.0
        per_robot = {}
        for rid, ctrl in self.controllers.items():
            for tid in ctrl.completed:
                if tid not in completed:
                    completed.append(tid)
            for tid in ctrl.failed:
                if tid not in failed:
                    failed.append(tid)
            total_dist += sum(m["distance_m"] for m in ctrl.metrics.values())
            total_replans += sum(m["replans"] for m in ctrl.metrics.values())
            total_wait += sum(m["wait_s"] for m in ctrl.metrics.values())
            per_robot[rid] = {
                "completed": len(ctrl.completed), "failed": len(ctrl.failed),
                "active": ctrl.active.task_id if ctrl.active else "",
                "queued": len(self.assigned_queues[rid]) + len(ctrl.queue), "state": ctrl.state,
            }
        return {
            "allocator": getattr(self.scheduler, "name", "pso"),
            "speed": round(self.speed, 2),
            "completed": completed, "completed_count": len(completed),
            "failed": failed, "failed_count": len(failed),
            "rejected": list(self.rejected), "rejected_count": len(self.rejected),
            "preemptions": self.preemptions, "pso_runs": self.pso_runs,
            "last_pso_makespan_s": self.last_pso_result.makespan_s if self.last_pso_result else 0.0,
            "last_pso_fitness": self.last_pso_result.best_fitness if self.last_pso_result else 0.0,
            "convergence_history": list(self.last_pso_result.convergence_history) if self.last_pso_result else [],
            "yield_count": self.safety.yield_count, "deadlock_breaks": self.safety.deadlock_breaks,
            "evasion_count": self.safety.evasion_count,
            "distance_m": round(total_dist, 1), "replans": int(total_replans), "wait_s": round(total_wait, 1),
            "per_robot": per_robot,
        }
