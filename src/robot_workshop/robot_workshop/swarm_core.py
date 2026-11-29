"""Multi-robot Swarm Intelligence, Comms Protocol, and Collision/Deadlock Control.

100% ROS-free (pure Python + NumPy + existing pure-Python ``robot_workshop``
modules) so the exact same scheduler, comms schemas, safety guard, and fleet
orchestrator run in pytest, offline multi-robot benchmarks, and live ROS 2 nodes.

Architecture overview (for live Q&A):
1. **Fleet Defaults**: Map-frame dock spawns matching ``multi_spawn.launch.py``
   (``bemo_1``, ``bemo_2``, ``bemo_3``), RViz2 RGB colors, and the 12 exact
   hospital doorway centers derived from ``arc_hospital.sdf``.
2. **Comms Protocol Schemas**: JSON-serializable dataclasses for ``/fleet/*``
   topics — ``FleetBeacon`` (10 Hz state/pose/velocity/task), ``CorridorReservation``
   (doorway & lookahead claims with TTL), and ``TaskAssignment`` (PSO allocation).
3. **Discrete PSO Task Scheduler** (Lectures 8 & 9):
   - Filters unauthorized tasks via ``restricted_zones.access_denial``.
   - Continuous particle positions ``x in [0, 1]^N`` decoded to robot indices
     ``min(int(x_k * M), M - 1)``, seeded with a greedy earliest-finish-time
     particle so PSO always matches or improves on the greedy baseline.
   - Fitness ``F = max(C_r) + 0.15 * sum(C_r) + 2.5 * sum(C_urgent)`` minimizes
     makespan while balancing fleet load and prioritizing emergencies (p >= 5).
   - Linearly decreasing inertia weight ``w: 0.9 -> 0.4``, ``c1 = c2 = 1.5``.
4. **3-Layer Multi-Robot Collision & Deadlock Control**:
   - Layer 1 (``DoorwayRegistry`` + ``check_reservation_yield``): Corridor &
     doorway right-of-way. Emergencies (``priority >= 5``) NEVER yield to
     non-emergencies (``priority < 5``).
   - Layer 2 (``filter_cmd_for_peers``): Soft-zone right-hand traffic bias &
     speed scaling (``1.25 m``) plus hard-zone stop / wall-checked safe rollout
     evasion (``0.72 m``).
   - Layer 3 (``update_deadlock``): Mutual-block detector (within ``1.8 m`` at
     ``|v| < 0.05 m/s`` for ``> 3.0 s``) triggering a 3.0 s ``yield_sidestep``
     and local A* replan for the lower-priority (or lexicographically higher ID)
     robot.
5. **Unified Orchestrator (``SwarmFleet``)**:
   - Wraps one ``MissionController`` per robot, ``DiscretePSOScheduler``, and
     ``PeerSafetyGuard`` with emergency preemption and peer-aware replanning.
"""

from __future__ import annotations

import json
import math
from dataclasses import asdict, dataclass, field
from typing import Any, Callable

import numpy as np

from .grid_tools import GridInfo
from .hospital_nav_core import find_place
from .motion import ROBOT, Pose, wrap_angle
from .restricted_zones import access_denial
from .scenario_core import MissionController, Scan
from .task_queue import DeliveryTask

# ---------------------------------------------------------------------------
# 1. Multi-Robot Dock, Fleet Defaults & Hospital Doorways
# ---------------------------------------------------------------------------

DEFAULT_ROBOT_IDS: tuple[str, ...] = ("bemo_1", "bemo_2", "bemo_3")

# Map-frame spawn poses matching multi_spawn.launch.py (map = world - (1.5, 7.0)).
DEFAULT_DOCK_POSES: dict[str, Pose] = {
    "bemo_1": Pose(0.0, 0.0, 0.0),
    "bemo_2": Pose(1.3, 0.7, 0.0),
    "bemo_3": Pose(1.3, -0.7, 0.0),
}

# RViz2 RGB tuples (0.0..1.0) per robot.
ROBOT_COLORS: dict[str, tuple[float, float, float]] = {
    "bemo_1": (0.05, 0.75, 0.75),  # Teal
    "bemo_2": (0.95, 0.55, 0.10),  # Orange
    "bemo_3": (0.65, 0.30, 0.85),  # Purple
}

# Exact doorway centers in the SLAM map frame (world coordinates from
# arc_hospital.sdf doorway mats translated by (-1.5, -7.0)).
HOSPITAL_DOORWAYS: dict[str, tuple[float, float]] = {
    # Corridor <-> South rooms (y = -1.5)
    "door_pharmacy": (1.5, -1.5),
    "door_laboratory": (7.5, -1.5),
    "door_emergency": (13.5, -1.5),
    "door_icu": (19.5, -1.5),
    # Corridor <-> North rooms (y = +1.5)
    "door_ward": (2.5, 1.5),
    "door_reception": (9.5, 1.5),
    "door_operating_theatre": (17.5, 1.5),
    # Inter-room doorways
    "door_pharmacy_lab": (4.5, -4.0),
    "door_lab_emergency": (10.5, -4.0),
    "door_emergency_icu": (16.5, -3.6),
    "door_ward_reception": (6.5, 4.0),
    "door_reception_ot": (12.5, 4.0),
}


# ---------------------------------------------------------------------------
# 2. Comms Protocol Schemas (/fleet/* JSON dataclasses)
# ---------------------------------------------------------------------------

@dataclass
class FleetBeacon:
    """Periodic robot state broadcast on ``/fleet/beacons``."""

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
        age = now - self.stamp
        return -0.5 <= age <= max_age_s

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
    """Short-lived doorway and corridor lookahead claim on ``/fleet/reservations``."""

    robot_id: str
    priority: int
    stamp: float
    ttl_s: float = 1.5
    doorways: list[str] = field(default_factory=list)
    lookahead_xy: list[tuple[float, float]] = field(default_factory=list)

    def is_active(self, now: float) -> bool:
        age = now - self.stamp
        return -0.5 <= age <= self.ttl_s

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
    """PSO task allocation record published on ``/fleet/assignments``."""

    task_id: str
    robot_id: str
    priority: int
    fitness: float
    iteration_count: int
    stamp: float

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
        )

    @classmethod
    def from_json(cls, raw: str) -> TaskAssignment:
        return cls.from_dict(json.loads(raw))


# ---------------------------------------------------------------------------
# 3. Discrete PSO Task Scheduler (Lectures 8 & 9)
# ---------------------------------------------------------------------------

def task_access_denial(task: DeliveryTask) -> str | None:
    """Validate place existence and restricted-zone authorization for a task."""
    for place in (task.pickup, task.destination):
        if not place:
            continue
        if find_place(place) is None:
            return f"unknown hospital place '{place}'"
        denial = access_denial(place, task.authorization)
        if denial is not None:
            return denial
    return None


def decode_assignment(x_vec: np.ndarray, num_robots: int) -> list[int]:
    """Decode continuous particle vector ``x in [0, 1]^N`` to robot indices ``0..M-1``."""
    if num_robots <= 0:
        raise ValueError("num_robots must be positive")
    arr = np.asarray(x_vec, dtype=float)
    indices = np.floor(np.clip(arr, 0.0, 1.0) * num_robots).astype(int)
    indices = np.clip(indices, 0, num_robots - 1)
    return [int(i) for i in indices]


def encode_assignment(indices: list[int], num_robots: int) -> np.ndarray:
    """Encode discrete robot indices into bin centers in ``[0, 1]^N``."""
    if num_robots <= 0:
        raise ValueError("num_robots must be positive")
    return np.array([(int(i) + 0.5) / num_robots for i in indices], dtype=float)


def estimate_travel_distance(a_xy: tuple[float, float], b_xy: tuple[float, float]) -> float:
    """Fast corridor-aware Manhattan distance estimate in metres."""
    return abs(float(b_xy[0]) - float(a_xy[0])) + abs(float(b_xy[1]) - float(a_xy[1]))


def estimate_task_duration(
    start_xy: tuple[float, float],
    task: DeliveryTask,
    nominal_speed: float = 0.30,
    dwell_pickup_s: float = 2.0,
    dwell_drop_s: float = 1.0,
) -> tuple[float, tuple[float, float]]:
    """Estimate travel + dwell time (s) for ``task`` starting at ``start_xy``."""
    speed = max(0.05, float(nominal_speed))
    pos = start_xy
    total_s = 0.0
    if task.stage == "pickup" and task.pickup:
        p_xy = find_place(task.pickup) or pos
        total_s += estimate_travel_distance(pos, p_xy) / speed + dwell_pickup_s
        pos = p_xy
    d_xy = find_place(task.destination) or pos
    total_s += estimate_travel_distance(pos, d_xy) / speed + dwell_drop_s
    return total_s, d_xy


@dataclass
class PSOResult:
    """Output of ``DiscretePSOScheduler.allocate``."""

    assignments: dict[str, str]
    best_fitness: float
    makespan_s: float
    convergence_history: list[float]
    iterations: int
    rejected: list[tuple[str, str]]


class DiscretePSOScheduler:
    """Discrete Particle Swarm Optimization task allocator (Lectures 8 & 9).

    Encodes each candidate assignment of ``N`` pending tasks across ``M`` robots
    as a continuous vector ``x_i in [0, 1]^N``, decoded via ``decode_assignment``.
    Particle 0 is seeded with a greedy earliest-finish-time schedule so PSO is
    guaranteed to match or strictly improve upon the greedy heuristic.
    """

    def __init__(
        self,
        swarm_size: int = 24,
        max_iter: int = 35,
        w_max: float = 0.9,
        w_min: float = 0.4,
        c1: float = 1.5,
        c2: float = 1.5,
        v_max: float = 0.35,
        nominal_speed: float = 0.30,
        dwell_pickup_s: float = 2.0,
        dwell_drop_s: float = 1.0,
        seed: int = 42,
    ):
        self.swarm_size = max(2, int(swarm_size))
        self.max_iter = max(1, int(max_iter))
        self.w_max = float(w_max)
        self.w_min = float(w_min)
        self.c1 = float(c1)
        self.c2 = float(c2)
        self.v_max = float(v_max)
        self.nominal_speed = float(nominal_speed)
        self.dwell_pickup_s = float(dwell_pickup_s)
        self.dwell_drop_s = float(dwell_drop_s)
        self.seed = int(seed)

    @staticmethod
    def _extract_robot_init(
        robot_ids: list[str],
        robot_states: dict[str, dict[str, Any]],
    ) -> list[tuple[float, tuple[float, float]]]:
        init: list[tuple[float, tuple[float, float]]] = []
        for rid in robot_ids:
            st = robot_states.get(rid, {})
            rem = max(0.0, float(st.get("remaining_s", 0.0)))
            if "end_xy" in st and st["end_xy"] is not None:
                ex, ey = float(st["end_xy"][0]), float(st["end_xy"][1])
            elif "pose" in st and st["pose"] is not None:
                p = st["pose"]
                ex, ey = float(p.x), float(p.y)
            elif "x" in st and "y" in st:
                ex, ey = float(st["x"]), float(st["y"])
            elif rid in DEFAULT_DOCK_POSES:
                p = DEFAULT_DOCK_POSES[rid]
                ex, ey = float(p.x), float(p.y)
            else:
                ex, ey = 0.0, 0.0
            init.append((rem, (ex, ey)))
        return init

    def _evaluate(
        self,
        assign_indices: list[int],
        tasks: list[DeliveryTask],
        robot_init: list[tuple[float, tuple[float, float]]],
    ) -> tuple[float, float]:
        """Compute ``(fitness, makespan_s)`` for a discrete assignment."""
        num_robots = len(robot_init)
        buckets: list[list[tuple[int, DeliveryTask]]] = [[] for _ in range(num_robots)]
        for idx, (r_idx, task) in enumerate(zip(assign_indices, tasks)):
            buckets[r_idx].append((idx, task))

        completion_times = [0.0] * num_robots
        urgent_completion_sum = 0.0

        for r_idx in range(num_robots):
            t_cur, pos = robot_init[r_idx]
            # Higher-priority tasks run first; preserve FIFO order on ties.
            ordered = sorted(buckets[r_idx], key=lambda item: (-item[1].priority, item[0]))
            for _, task in ordered:
                dur, pos = estimate_task_duration(
                    pos,
                    task,
                    nominal_speed=self.nominal_speed,
                    dwell_pickup_s=self.dwell_pickup_s,
                    dwell_drop_s=self.dwell_drop_s,
                )
                t_cur += dur
                if task.priority >= 5:
                    urgent_completion_sum += t_cur
            completion_times[r_idx] = t_cur

        makespan = max(completion_times) if completion_times else 0.0
        total_time = sum(completion_times)
        fitness = makespan + 0.15 * total_time + 2.5 * urgent_completion_sum
        return fitness, makespan

    def _greedy_seed(
        self,
        tasks: list[DeliveryTask],
        robot_init: list[tuple[float, tuple[float, float]]],
    ) -> list[int]:
        """Earliest-finish-time greedy heuristic used to seed particle 0."""
        num_robots = len(robot_init)
        r_times = [t0 for t0, _ in robot_init]
        r_pos = [xy0 for _, xy0 in robot_init]
        assignment = [0] * len(tasks)

        order = sorted(range(len(tasks)), key=lambda i: (-tasks[i].priority, i))
        for k in order:
            task = tasks[k]
            best_r = 0
            best_finish = float("inf")
            best_end = r_pos[0]
            for r_idx in range(num_robots):
                dur, end_xy = estimate_task_duration(
                    r_pos[r_idx],
                    task,
                    nominal_speed=self.nominal_speed,
                    dwell_pickup_s=self.dwell_pickup_s,
                    dwell_drop_s=self.dwell_drop_s,
                )
                finish = r_times[r_idx] + dur
                if finish < best_finish:
                    best_finish = finish
                    best_r = r_idx
                    best_end = end_xy
            assignment[k] = best_r
            r_times[best_r] = best_finish
            r_pos[best_r] = best_end
        return assignment

    def allocate(
        self,
        tasks: list[DeliveryTask],
        robot_states: dict[str, dict[str, Any]],
        seed: int | None = None,
    ) -> PSOResult:
        """Allocate ``tasks`` across robots in ``robot_states`` via Discrete PSO."""
        if not robot_states:
            raise ValueError("robot_states must contain at least one robot")

        # Step 1: Access-control filter.
        valid_tasks: list[DeliveryTask] = []
        rejected: list[tuple[str, str]] = []
        for task in tasks:
            reason = task_access_denial(task)
            if reason is not None:
                rejected.append((task.task_id, reason))
            else:
                valid_tasks.append(task)

        if not valid_tasks:
            return PSOResult(
                assignments={},
                best_fitness=0.0,
                makespan_s=0.0,
                convergence_history=[0.0],
                iterations=0,
                rejected=rejected,
            )

        robot_ids = [
            rid for rid, st in robot_states.items() if st.get("available", True)
        ]
        if not robot_ids:
            robot_ids = list(robot_states.keys())

        robot_init = self._extract_robot_init(robot_ids, robot_states)
        num_tasks = len(valid_tasks)
        num_robots = len(robot_ids)

        if num_robots == 1:
            single_idx = [0] * num_tasks
            fit, mk = self._evaluate(single_idx, valid_tasks, robot_init)
            return PSOResult(
                assignments={t.task_id: robot_ids[0] for t in valid_tasks},
                best_fitness=float(fit),
                makespan_s=float(mk),
                convergence_history=[float(fit)],
                iterations=1,
                rejected=rejected,
            )

        # Step 2: Initialize swarm + greedy seed on particle 0.
        rng = np.random.default_rng(self.seed if seed is None else seed)
        s_size = self.swarm_size
        positions = rng.uniform(0.0, 1.0, size=(s_size, num_tasks))
        velocities = rng.uniform(-self.v_max, self.v_max, size=(s_size, num_tasks))

        greedy_idx = self._greedy_seed(valid_tasks, robot_init)
        positions[0] = encode_assignment(greedy_idx, num_robots)
        velocities[0] = 0.0

        p_best = positions.copy()
        p_best_fit = np.full(s_size, np.inf, dtype=float)
        g_best = positions[0].copy()
        g_best_fit = float("inf")
        g_best_makespan = float("inf")
        g_best_indices = list(greedy_idx)

        for i in range(s_size):
            decoded = decode_assignment(positions[i], num_robots)
            fit, mk = self._evaluate(decoded, valid_tasks, robot_init)
            p_best_fit[i] = fit
            if fit < g_best_fit:
                g_best_fit = fit
                g_best_makespan = mk
                g_best = positions[i].copy()
                g_best_indices = decoded

        # Step 4: PSO update loop with linearly decreasing inertia weight.
        convergence_history: list[float] = []
        denom = max(1, self.max_iter - 1)
        for it in range(self.max_iter):
            w = self.w_max - (self.w_max - self.w_min) * (it / denom)
            r1 = rng.uniform(0.0, 1.0, size=(s_size, num_tasks))
            r2 = rng.uniform(0.0, 1.0, size=(s_size, num_tasks))
            velocities = (
                w * velocities
                + self.c1 * r1 * (p_best - positions)
                + self.c2 * r2 * (g_best - positions)
            )
            velocities = np.clip(velocities, -self.v_max, self.v_max)
            positions = np.clip(positions + velocities, 0.0, 1.0)

            for i in range(s_size):
                decoded = decode_assignment(positions[i], num_robots)
                fit, mk = self._evaluate(decoded, valid_tasks, robot_init)
                if fit < p_best_fit[i]:
                    p_best_fit[i] = fit
                    p_best[i] = positions[i].copy()
                if fit < g_best_fit:
                    g_best_fit = fit
                    g_best_makespan = mk
                    g_best = positions[i].copy()
                    g_best_indices = decoded

            convergence_history.append(float(g_best_fit))

        assignments = {
            valid_tasks[k].task_id: robot_ids[g_best_indices[k]]
            for k in range(num_tasks)
        }
        return PSOResult(
            assignments=assignments,
            best_fitness=float(g_best_fit),
            makespan_s=float(g_best_makespan),
            convergence_history=convergence_history,
            iterations=self.max_iter,
            rejected=rejected,
        )


# ---------------------------------------------------------------------------
# 4. 3-Layer Multi-Robot Collision & Deadlock Control
# ---------------------------------------------------------------------------

class DoorwayRegistry:
    """Tracks named hospital doorways and builds corridor/doorway reservations."""

    def __init__(self, doorways: dict[str, tuple[float, float]] | None = None):
        self.doorways: dict[str, tuple[float, float]] = dict(
            HOSPITAL_DOORWAYS if doorways is None else doorways
        )

    def doorway_distance(self, name: str, xy: tuple[float, float]) -> float:
        center = self.doorways.get(name)
        if center is None:
            return float("inf")
        return math.hypot(float(xy[0]) - center[0], float(xy[1]) - center[1])

    def doorways_near_points(
        self,
        points: list[tuple[float, float]],
        radius_m: float = 2.2,
    ) -> list[str]:
        if not points:
            return []
        hits: list[str] = []
        for name, (dx, dy) in self.doorways.items():
            for px, py in points:
                if math.hypot(px - dx, py - dy) <= radius_m:
                    hits.append(name)
                    break
        return hits

    def build_reservation(
        self,
        robot_id: str,
        pose: Pose,
        path: np.ndarray | None,
        path_index: int,
        priority: int,
        stamp: float,
        ttl_s: float = 1.5,
        lookahead_m: float = 2.5,
        doorway_radius_m: float = 2.2,
        sample_step_m: float = 0.4,
    ) -> CorridorReservation:
        """Build a ``CorridorReservation`` covering the robot's next ``lookahead_m``."""
        lookahead_xy: list[tuple[float, float]] = [(float(pose.x), float(pose.y))]

        if path is not None and len(path) > 0:
            idx = max(0, min(int(path_index), len(path) - 1))
            seg = np.asarray(path[idx:], dtype=float)
            if len(seg) > 0:
                cum_dist = 0.0
                last_added = (float(pose.x), float(pose.y))
                prev = (float(seg[0, 0]), float(seg[0, 1]))
                for k in range(len(seg)):
                    pt = (float(seg[k, 0]), float(seg[k, 1]))
                    if k > 0:
                        cum_dist += math.hypot(pt[0] - prev[0], pt[1] - prev[1])
                    prev = pt
                    if cum_dist > lookahead_m:
                        break
                    if math.hypot(pt[0] - last_added[0], pt[1] - last_added[1]) >= sample_step_m:
                        lookahead_xy.append(pt)
                        last_added = pt
                # Ensure the tip of the lookahead horizon is represented.
                if math.hypot(prev[0] - last_added[0], prev[1] - last_added[1]) > 0.05 and cum_dist <= lookahead_m + 0.5:
                    lookahead_xy.append(prev)

        # Idle robots (priority <= 0) only reserve doorways if physically inside one.
        eff_radius = doorway_radius_m if priority > 0 else 0.75
        claimed_doors = self.doorways_near_points(lookahead_xy, radius_m=eff_radius)

        return CorridorReservation(
            robot_id=robot_id,
            priority=int(priority),
            stamp=float(stamp),
            ttl_s=float(ttl_s),
            doorways=claimed_doors,
            lookahead_xy=lookahead_xy,
        )


class PeerSafetyGuard:
    """3-Layer multi-robot safety guard: reservations, peer repulsion, deadlock breaker."""

    HARD_PEER_DIST: float = 0.72          # 2 * 0.31 + 0.10 m center-to-center
    SOFT_PEER_DIST: float = 1.25          # right-hand bias + speed scaling zone
    CONFLICT_LOOKAHEAD_DIST: float = 1.15 # lookahead corridor conflict radius
    DEADLOCK_DIST: float = 2.60           # mutual-block detection radius (covers doorway lookahead)
    DEADLOCK_SPEED_EPS: float = 0.05      # m/s considered stalled
    DEADLOCK_TRIGGER_S: float = 3.0       # s of mutual stall before sidestep
    SIDESTEP_DURATION_S: float = 3.0      # s spent in yield_sidestep
    BEACON_TTL_S: float = 1.0             # s before a peer beacon is stale

    def __init__(
        self,
        doorways: DoorwayRegistry | None = None,
        dist_grid: np.ndarray | None = None,
        info: GridInfo | None = None,
    ):
        self.doorways = doorways or DoorwayRegistry()
        self.dist_grid = dist_grid
        self.info = info

        self._deadlock_timers: dict[str, float] = {}
        self._sidestep_until: dict[str, float] = {}
        self._sidestep_peer: dict[str, str] = {}
        self._replan_requested: set[str] = set()

        self.yield_count: int = 0
        self.deadlock_breaks: int = 0
        self.evasion_count: int = 0

    def _wall_clearance(self, x: float, y: float) -> float:
        if self.dist_grid is None or self.info is None:
            return float("inf")
        col = int(math.floor((x - self.info.origin_x) / self.info.resolution))
        row = int(math.floor((y - self.info.origin_y) / self.info.resolution))
        h, w = self.dist_grid.shape
        if not (0 <= row < h and 0 <= col < w):
            return 0.0
        return float(self.dist_grid[row, col])

    @staticmethod
    def _min_lookahead_dist(
        pts_a: list[tuple[float, float]],
        pts_b: list[tuple[float, float]],
    ) -> float:
        if not pts_a or not pts_b:
            return float("inf")
        a = np.asarray(pts_a, dtype=float)
        b = np.asarray(pts_b, dtype=float)
        d = np.hypot(a[:, None, 0] - b[None, :, 0], a[:, None, 1] - b[None, :, 1])
        return float(d.min())

    def check_reservation_yield(
        self,
        my_res: CorridorReservation,
        my_pose: Pose,
        peer_reservations: dict[str, CorridorReservation],
        peer_beacons: dict[str, FleetBeacon],
        now: float,
    ) -> tuple[bool, str]:
        """Layer 1: Priority right-of-way over shared doorways and lookahead segments.

        Strict Emergency Rule: a robot with ``priority >= 5`` NEVER yields to a
        peer with ``priority < 5``.
        """
        my_id = my_res.robot_id
        my_prio = my_res.priority
        my_xy = (float(my_pose.x), float(my_pose.y))

        for peer_id, peer_res in peer_reservations.items():
            if peer_id == my_id or not peer_res.is_active(now):
                continue
            # Idle peers (priority <= 0) do not hold active corridor right-of-way.
            if peer_res.priority <= 0 and my_prio > 0:
                continue
            # Strict emergency rule.
            if my_prio >= 5 and peer_res.priority < 5:
                continue

            shared_doors = sorted(set(my_res.doorways) & set(peer_res.doorways))
            look_dist = self._min_lookahead_dist(my_res.lookahead_xy, peer_res.lookahead_xy)
            has_conflict = bool(shared_doors) or (look_dist < self.CONFLICT_LOOKAHEAD_DIST)
            if not has_conflict:
                continue

            if peer_res.priority > my_prio:
                return True, (
                    f"yielding to higher-priority {peer_id} "
                    f"(p={peer_res.priority} > {my_prio})"
                )

            if peer_res.priority == my_prio:
                if shared_doors:
                    door = shared_doors[0]
                    my_d = self.doorways.doorway_distance(door, my_xy)
                    peer_b = peer_beacons.get(peer_id)
                    if peer_b is not None and peer_b.is_fresh(now, self.BEACON_TTL_S):
                        peer_d = self.doorways.doorway_distance(door, (peer_b.x, peer_b.y))
                    elif peer_res.lookahead_xy:
                        peer_d = self.doorways.doorway_distance(door, peer_res.lookahead_xy[0])
                    else:
                        peer_d = float("inf")
                    # Robot closer to clearing the doorway proceeds; tie-break by robot_id.
                    if peer_d + 0.15 < my_d:
                        return True, f"yielding doorway {door} to closer peer {peer_id}"
                    if abs(peer_d - my_d) <= 0.15 and my_id > peer_id:
                        return True, f"yielding doorway {door} to {peer_id} (id tie-break)"
                else:
                    if my_id > peer_id:
                        return True, f"yielding corridor lookahead to {peer_id} (id tie-break)"

        return False, ""

    def update_deadlock(
        self,
        robot_id: str,
        pose: Pose,
        cmd_v: float,
        my_priority: int,
        peer_beacons: dict[str, FleetBeacon],
        now: float,
        dt: float = 0.05,
    ) -> bool:
        """Layer 3: Detect mutual stalls (> 3.0 s within 1.8 m) and trigger sidestep."""
        if now < self._sidestep_until.get(robot_id, -1.0):
            return True

        stalled_peer: FleetBeacon | None = None
        min_d = float("inf")
        if abs(cmd_v) < self.DEADLOCK_SPEED_EPS:
            for pid, beacon in peer_beacons.items():
                if pid == robot_id or not beacon.is_fresh(now, self.BEACON_TTL_S):
                    continue
                # A peer that is stopped, reversing in recovery (v < 0), or
                # creeping slowly (< 0.10 m/s) is not clearing the conflict.
                if beacon.v >= 0.10:
                    continue
                d = math.hypot(beacon.x - pose.x, beacon.y - pose.y)
                if d <= self.DEADLOCK_DIST and d < min_d:
                    min_d = d
                    stalled_peer = beacon

        if stalled_peer is not None:
            timer = self._deadlock_timers.get(robot_id, 0.0) + max(0.0, float(dt))
            self._deadlock_timers[robot_id] = timer
            if timer >= self.DEADLOCK_TRIGGER_S:
                # Lower-priority robot breaks deadlock; tie-break: higher robot_id.
                is_breaker = (
                    my_priority < stalled_peer.priority
                    or (my_priority == stalled_peer.priority and robot_id > stalled_peer.robot_id)
                )
                if is_breaker:
                    self._sidestep_until[robot_id] = now + self.SIDESTEP_DURATION_S
                    self._sidestep_peer[robot_id] = stalled_peer.robot_id
                    self._deadlock_timers[robot_id] = 0.0
                    self._replan_requested.add(robot_id)
                    self.deadlock_breaks += 1
                    return True
        else:
            prev = self._deadlock_timers.get(robot_id, 0.0)
            self._deadlock_timers[robot_id] = max(0.0, prev - 2.0 * max(0.0, float(dt)))

        return False

    def consume_replan_request(self, robot_id: str) -> bool:
        """Return True once if ``robot_id`` needs a local replan after deadlock break."""
        if robot_id in self._replan_requested:
            self._replan_requested.remove(robot_id)
            return True
        return False

    def _safe_escape_arc(
        self,
        pose: Pose,
        peer_xys: list[tuple[float, float]],
        rear_clear: float,
        dt: float = 0.05,
        horizon_s: float = 0.5,
    ) -> tuple[float, float]:
        """Evaluate short rollout arcs and pick the safest move away from peers and walls."""
        if not peer_xys:
            return 0.0, 0.0

        cur_min_peer = min(math.hypot(px - pose.x, py - pose.y) for px, py in peer_xys)
        wall_limit = ROBOT.footprint_radius + 0.05
        peer_limit = min(cur_min_peer - 0.02, self.HARD_PEER_DIST - 0.04)

        candidates: list[tuple[float, float]] = [
            (0.25, 0.0),
            (0.22, -0.95),
            (0.22, 0.95),
            (0.18, -1.30),
            (0.18, 1.30),
        ]
        if rear_clear > 0.40:
            candidates.extend([
                (-0.22, 0.0),
                (-0.20, 0.85),
                (-0.20, -0.85),
            ])

        steps = max(1, int(round(horizon_s / max(0.01, dt))))
        best_cmd = (0.0, 0.0)
        best_score = -1e9

        for v_c, w_c in candidates:
            x, y, th = pose.x, pose.y, pose.theta
            ok = True
            min_p = float("inf")
            min_w = float("inf")
            for _ in range(steps):
                x += v_c * math.cos(th) * dt
                y += v_c * math.sin(th) * dt
                th = wrap_angle(th + w_c * dt)
                wc = self._wall_clearance(x, y)
                if wc <= wall_limit:
                    ok = False
                    break
                min_w = min(min_w, wc)
                pd = min(math.hypot(px - x, py - y) for px, py in peer_xys)
                if pd <= peer_limit:
                    ok = False
                    break
                min_p = min(min_p, pd)
            if not ok:
                continue
            end_p = min(math.hypot(px - x, py - y) for px, py in peer_xys)
            if end_p <= cur_min_peer + 0.01:
                continue
            score = end_p + 0.5 * min_p + 0.1 * min(min_w, 1.0) - 0.02 * abs(w_c)
            if score > best_score:
                best_score = score
                best_cmd = (v_c, w_c)

        return best_cmd

    def filter_cmd_for_peers(
        self,
        robot_id: str,
        pose: Pose,
        cmd_v: float,
        cmd_w: float,
        my_priority: int,
        my_res: CorridorReservation | None,
        peer_reservations: dict[str, CorridorReservation],
        peer_beacons: dict[str, FleetBeacon],
        now: float,
        dt: float = 0.05,
        rear_clear: float = 0.0,
    ) -> tuple[float, float, str]:
        """Apply all 3 safety layers to ``(cmd_v, cmd_w)``.

        Returns ``(v_out, w_out, action)`` where ``action`` is one of:
        ``"pass"``, ``"yield_reservation"``, ``"right_hand_bias"``,
        ``"hard_stop"``, ``"evade_peer"``, or ``"yield_sidestep"``.
        """
        fresh_peers = [
            b for pid, b in peer_beacons.items()
            if pid != robot_id and b.is_fresh(now, self.BEACON_TTL_S)
        ]
        peer_xys = [(b.x, b.y) for b in fresh_peers]

        # Pre-compute closest peer for hard-zone override check.
        closest_peer: FleetBeacon | None = None
        closest_dist = float("inf")
        closest_rel = 0.0
        for b in fresh_peers:
            d = math.hypot(b.x - pose.x, b.y - pose.y)
            if d < closest_dist:
                closest_dist = d
                closest_peer = b
                closest_rel = wrap_angle(math.atan2(b.y - pose.y, b.x - pose.x) - pose.theta)

        # Evaluate Layer 1 reservation yield before deadlock check so a robot
        # held at v=0 by a reservation still detects mutual stalls with a peer.
        should_yield = False
        if my_res is not None and closest_dist >= self.HARD_PEER_DIST:
            should_yield, _ = self.check_reservation_yield(
                my_res, pose, peer_reservations, peer_beacons, now
            )

        # Layer 3: Deadlock detector & sidestep breaker.
        v_eff = 0.0 if should_yield else cmd_v
        in_sidestep = self.update_deadlock(
            robot_id, pose, v_eff, my_priority, peer_beacons, now, dt=dt
        )
        if in_sidestep:
            v_esc, w_esc = self._safe_escape_arc(pose, peer_xys, rear_clear, dt=dt)
            return v_esc, w_esc, "yield_sidestep"

        # Layer 1: Reservation right-of-way yield (unless already inside hard zone).
        if should_yield:
            self.yield_count += 1
            return 0.0, 0.0, "yield_reservation"

        # Layer 2: Peer repulsion & safe rollout evasion.
        if closest_peer is not None:
            closing = cmd_v * math.cos(closest_rel)
            ahead = abs(closest_rel) < 1.35

            if closest_dist < self.HARD_PEER_DIST and (ahead or closing > 0.01):
                self.evasion_count += 1
                if closest_dist < self.HARD_PEER_DIST - 0.04 or my_priority <= closest_peer.priority:
                    v_esc, w_esc = self._safe_escape_arc(pose, peer_xys, rear_clear, dt=dt)
                    if v_esc != 0.0 or w_esc != 0.0:
                        return v_esc, w_esc, "evade_peer"
                return 0.0, 0.0, "hard_stop"

            if closest_dist < self.SOFT_PEER_DIST and abs(closest_rel) < 1.15 and cmd_v > 0.0:
                span = max(1e-3, self.SOFT_PEER_DIST - self.HARD_PEER_DIST)
                scale = max(0.25, (closest_dist - self.HARD_PEER_DIST) / span)
                v_out = float(cmd_v) * scale
                w_out = float(cmd_w)
                # Gentle right-hand traffic bias (body-frame right = negative w ->
                # y < 0 when heading east, y > 0 when heading west) if wall is clear.
                right_x = pose.x + 0.45 * math.sin(pose.theta)
                right_y = pose.y - 0.45 * math.cos(pose.theta)
                if self._wall_clearance(right_x, right_y) > ROBOT.footprint_radius + 0.08:
                    w_out -= 0.35 * (1.0 - scale)
                v_out = float(np.clip(v_out, ROBOT.min_linear_velocity, ROBOT.max_linear_velocity))
                w_out = float(np.clip(w_out, -ROBOT.max_angular_velocity, ROBOT.max_angular_velocity))
                return v_out, w_out, "right_hand_bias"

        return float(cmd_v), float(cmd_w), "pass"


# ---------------------------------------------------------------------------
# 5. Unified Multi-Robot Orchestrator (SwarmFleet)
# ---------------------------------------------------------------------------

class SwarmFleet:
    """Coordinates multiple ``MissionController`` instances with PSO & PeerSafetyGuard."""

    def __init__(
        self,
        grid: np.ndarray,
        info: GridInfo,
        robot_ids: tuple[str, ...] = DEFAULT_ROBOT_IDS,
        dock_poses: dict[str, Pose] | None = None,
        scheduler: DiscretePSOScheduler | None = None,
        safety_guard: PeerSafetyGuard | None = None,
        doorway_registry: DoorwayRegistry | None = None,
        controller_kwargs: dict[str, Any] | None = None,
        on_event: Callable[[float, str, str, str], None] | None = None,
    ):
        self.grid = grid
        self.info = info
        self.robot_ids: tuple[str, ...] = tuple(robot_ids)
        self.on_event = on_event

        base_docks = dict(DEFAULT_DOCK_POSES)
        if dock_poses is not None:
            base_docks.update(dock_poses)
        self.dock_poses: dict[str, Pose] = {
            rid: base_docks.get(rid, Pose(0.0, 0.0, 0.0)) for rid in self.robot_ids
        }
        self.poses: dict[str, Pose] = {
            rid: Pose(p.x, p.y, p.theta) for rid, p in self.dock_poses.items()
        }

        ctrl_kw = dict(controller_kwargs or {})
        self.controllers: dict[str, MissionController] = {
            rid: MissionController(grid, info, **ctrl_kw) for rid in self.robot_ids
        }

        self.scheduler = scheduler or DiscretePSOScheduler()
        self.doorways = doorway_registry or DoorwayRegistry()
        first_layer = next(iter(self.controllers.values())).layer if self.controllers else None
        self.safety = safety_guard or PeerSafetyGuard(
            doorways=self.doorways,
            dist_grid=first_layer.dist if first_layer is not None else None,
            info=info,
        )

        self.pending_tasks: list[DeliveryTask] = []
        self.assigned_queues: dict[str, list[DeliveryTask]] = {rid: [] for rid in self.robot_ids}
        self.beacons: dict[str, FleetBeacon] = {}
        self.reservations: dict[str, CorridorReservation] = {}
        self.assignments_log: list[TaskAssignment] = []
        self.last_pso_result: PSOResult | None = None
        self.pso_runs: int = 0
        self.rejected: list[tuple[str, str]] = []
        self.known_ids: set[str] = set()
        self.events: list[tuple[float, str, str, str]] = []
        self.preemptions: int = 0
        self.t: float = 0.0

    def _log(self, event: str, entity: str, detail: str = "") -> None:
        self.events.append((round(self.t, 2), event, entity, detail))
        if self.on_event is not None:
            self.on_event(self.t, event, entity, detail)

    def _robot_states_for_pso(self) -> dict[str, dict[str, Any]]:
        states: dict[str, dict[str, Any]] = {}
        for rid in self.robot_ids:
            ctrl = self.controllers[rid]
            pose = self.poses[rid]
            if ctrl.active is not None:
                rem_s, end_xy = estimate_task_duration(
                    (pose.x, pose.y),
                    ctrl.active,
                    nominal_speed=self.scheduler.nominal_speed,
                    dwell_pickup_s=ctrl.dwell_pickup_s,
                    dwell_drop_s=ctrl.dwell_drop_s,
                )
            else:
                rem_s, end_xy = 0.0, (pose.x, pose.y)
            states[rid] = {
                "x": pose.x,
                "y": pose.y,
                "remaining_s": rem_s,
                "end_xy": end_xy,
                "active_priority": ctrl.active.priority if ctrl.active is not None else 0,
            }
        return states

    def _maybe_preempt_for_emergency(self, emergency: DeliveryTask) -> str | None:
        """If all robots are busy on lower-priority tasks, preempt the closest one."""
        if emergency.priority < 5:
            return None
        # If any robot is idle or already running an equal/higher priority task isn't blocking all,
        # no preemption is needed when an idle robot exists.
        if any(self.controllers[rid].active is None for rid in self.robot_ids):
            return None

        candidates = [
            rid for rid in self.robot_ids
            if self.controllers[rid].active is not None
            and self.controllers[rid].active.priority < emergency.priority
        ]
        if not candidates:
            return None

        target_xy = find_place(emergency.target) or (0.0, 0.0)
        victim_id = min(
            candidates,
            key=lambda rid: (
                self.controllers[rid].active.priority,
                estimate_travel_distance((self.poses[rid].x, self.poses[rid].y), target_xy),
            ),
        )
        ctrl = self.controllers[victim_id]
        interrupted = ctrl.active
        assert interrupted is not None
        if interrupted.task_id in ctrl.metrics:
            ctrl.metrics[interrupted.task_id]["preemptions"] += 1
            ctrl.metrics[interrupted.task_id]["status"] = "PREEMPTED"
        ctrl.known_ids.discard(interrupted.task_id)
        ctrl.active = None
        ctrl.nav = None
        ctrl.state = "idle"
        self.pending_tasks.append(interrupted)
        self.preemptions += 1
        self._log(
            "PREEMPTED",
            victim_id,
            f"interrupted {interrupted.task_id} (p={interrupted.priority}, stage={interrupted.stage}) "
            f"for emergency {emergency.task_id} (p={emergency.priority})",
        )
        return victim_id

    def _dispatch_idle_robots(self, t: float) -> None:
        for rid in self.robot_ids:
            ctrl = self.controllers[rid]
            if ctrl.active is None and len(ctrl.queue) == 0 and ctrl.state != "dwell":
                q = self.assigned_queues[rid]
                if q:
                    task = q.pop(0)
                    ctrl.known_ids.discard(task.task_id)
                    ctrl.submit(task, t=t)
                    self._log("DISPATCHED", rid, f"{task.task_id} -> {task.target} (p={task.priority})")

    def reallocate(self, t: float | None = None) -> PSOResult | None:
        """Run Discrete PSO over all pending + unassigned-queued tasks and dispatch."""
        if t is not None:
            self.t = max(self.t, float(t))

        pool: list[DeliveryTask] = list(self.pending_tasks)
        self.pending_tasks.clear()
        for rid in self.robot_ids:
            if self.assigned_queues[rid]:
                pool.extend(self.assigned_queues[rid])
                self.assigned_queues[rid].clear()

        if not pool:
            return None

        result = self.scheduler.allocate(pool, self._robot_states_for_pso())
        self.pso_runs += 1
        self.last_pso_result = result

        by_id = {task.task_id: task for task in pool}
        for tid, rid in result.assignments.items():
            task = by_id[tid]
            self.assigned_queues[rid].append(task)
            self.assignments_log.append(
                TaskAssignment(
                    task_id=tid,
                    robot_id=rid,
                    priority=task.priority,
                    fitness=result.best_fitness,
                    iteration_count=result.iterations,
                    stamp=self.t,
                )
            )
        for rid in self.robot_ids:
            self.assigned_queues[rid].sort(key=lambda tk: -tk.priority)

        self._log(
            "PSO_ALLOCATED",
            "fleet",
            f"{len(result.assignments)} tasks, makespan={result.makespan_s:.1f}s, "
            f"fitness={result.best_fitness:.1f}",
        )
        self._dispatch_idle_robots(self.t)
        return result

    def submit_task(
        self,
        task: DeliveryTask | dict[str, Any],
        t: float | None = None,
    ) -> tuple[bool, str]:
        """Validate, accept, and PSO-allocate a single task."""
        results = self.submit_tasks([task], t=t)
        _, ok, reason = results[0]
        return ok, reason

    def submit_tasks(
        self,
        tasks: list[DeliveryTask | dict[str, Any]],
        t: float | None = None,
    ) -> list[tuple[str, bool, str]]:
        """Validate a batch of tasks, handle emergency preemption, and run PSO once."""
        if t is not None:
            self.t = max(self.t, float(t))

        outcomes: list[tuple[str, bool, str]] = []
        accepted_batch: list[DeliveryTask] = []

        for raw in tasks:
            try:
                task = DeliveryTask.from_dict(raw) if isinstance(raw, dict) else raw
            except ValueError as exc:
                outcomes.append(("invalid", False, str(exc)))
                continue

            if task.task_id in self.known_ids:
                reason = f"task id '{task.task_id}' already exists"
                self._log("REJECTED", task.task_id, reason)
                outcomes.append((task.task_id, False, reason))
                continue

            denial = task_access_denial(task)
            if denial is not None:
                self.known_ids.add(task.task_id)
                self.rejected.append((task.task_id, denial))
                self._log("ACCESS_DENIED", task.task_id, denial)
                outcomes.append((task.task_id, False, denial))
                continue

            self.known_ids.add(task.task_id)
            self.pending_tasks.append(task)
            accepted_batch.append(task)
            self._log(
                "ACCEPTED",
                task.task_id,
                f"priority={task.priority}, auth={task.authorization}, dest={task.destination}",
            )
            outcomes.append((task.task_id, True, "accepted"))

        for task in sorted(accepted_batch, key=lambda tk: -tk.priority):
            if task.priority >= 5:
                self._maybe_preempt_for_emergency(task)

        if accepted_batch:
            self.reallocate(self.t)

        return outcomes

    def _inject_peer_obstacles(self, robot_id: str, t: float) -> None:
        """Inject fresh peer positions into ``robot_id``'s DynamicLayer for A* replanning."""
        ctrl = self.controllers[robot_id]
        pts: list[tuple[float, float]] = []
        r_foot = 0.20
        for pid, beacon in self.beacons.items():
            if pid == robot_id or not beacon.is_fresh(t, self.safety.BEACON_TTL_S):
                continue
            pts.extend([
                (beacon.x, beacon.y),
                (beacon.x + r_foot, beacon.y),
                (beacon.x - r_foot, beacon.y),
                (beacon.x, beacon.y + r_foot),
                (beacon.x, beacon.y - r_foot),
            ])
        if pts:
            ctrl.layer.update(t, np.asarray(pts, dtype=float))

    def step_robot(
        self,
        robot_id: str,
        t: float,
        pose: Pose,
        scan: Scan | None,
        rear_scan: Scan | None = None,
    ) -> tuple[float, float]:
        """Run one control cycle for ``robot_id`` with peer safety and comms updates."""
        self.t = max(self.t, float(t))
        self.poses[robot_id] = Pose(pose.x, pose.y, pose.theta)
        ctrl = self.controllers[robot_id]

        self._inject_peer_obstacles(robot_id, t)
        self._dispatch_idle_robots(t)

        v_raw, w_raw = ctrl.step(t, pose, scan=scan, rear_scan=rear_scan)

        my_prio = ctrl.active.priority if ctrl.active is not None else 0
        my_path = ctrl.nav.path if ctrl.nav is not None else None
        my_idx = ctrl.nav.index if ctrl.nav is not None else 0

        my_res = self.doorways.build_reservation(
            robot_id=robot_id,
            pose=pose,
            path=my_path,
            path_index=my_idx,
            priority=my_prio,
            stamp=t,
        )
        self.reservations[robot_id] = my_res

        v_out, w_out, action = self.safety.filter_cmd_for_peers(
            robot_id=robot_id,
            pose=pose,
            cmd_v=v_raw,
            cmd_w=w_raw,
            my_priority=my_prio,
            my_res=my_res,
            peer_reservations=self.reservations,
            peer_beacons=self.beacons,
            now=t,
            dt=ctrl.dt,
            rear_clear=ctrl.rear,
        )

        if self.safety.consume_replan_request(robot_id) and ctrl.active is not None:
            ctrl.nav = None
            ctrl.next_plan_t = t
            self._log("DEADLOCK_BREAK", robot_id, f"sidestepping and replanning {ctrl.active.task_id}")

        state_str = action if action != "pass" else ctrl.state
        self.beacons[robot_id] = FleetBeacon(
            robot_id=robot_id,
            stamp=t,
            x=pose.x,
            y=pose.y,
            theta=pose.theta,
            v=v_out,
            w=w_out,
            state=state_str,
            task_id=ctrl.active.task_id if ctrl.active is not None else "",
            priority=my_prio,
            authorization=ctrl.active.authorization if ctrl.active is not None else 1,
            target=ctrl.active.target if ctrl.active is not None else "",
            queue_len=len(self.assigned_queues[robot_id]) + len(ctrl.queue),
        )
        return v_out, w_out

    def all_done(self) -> bool:
        """True when all queues are empty and every robot is idle."""
        if self.pending_tasks:
            return False
        for rid in self.robot_ids:
            if self.assigned_queues[rid]:
                return False
            ctrl = self.controllers[rid]
            if ctrl.busy() or ctrl.state == "dwell":
                return False
        return True

    def fleet_summary(self) -> dict[str, Any]:
        """Aggregate fleet metrics for benchmarks, dashboards, and reports."""
        completed: list[str] = []
        failed: list[str] = []
        per_robot: dict[str, dict[str, Any]] = {}

        for rid in self.robot_ids:
            ctrl = self.controllers[rid]
            for tid in ctrl.completed:
                if tid not in completed:
                    completed.append(tid)
            for tid in ctrl.failed:
                if tid not in failed:
                    failed.append(tid)
            per_robot[rid] = {
                "completed": len(ctrl.completed),
                "failed": len(ctrl.failed),
                "active": ctrl.active.task_id if ctrl.active is not None else "",
                "queued": len(self.assigned_queues[rid]) + len(ctrl.queue),
                "state": ctrl.state,
            }

        return {
            "completed": completed,
            "completed_count": len(completed),
            "failed": failed,
            "failed_count": len(failed),
            "rejected": list(self.rejected),
            "rejected_count": len(self.rejected),
            "preemptions": self.preemptions,
            "pso_runs": self.pso_runs,
            "last_pso_makespan_s": (
                self.last_pso_result.makespan_s if self.last_pso_result is not None else 0.0
            ),
            "last_pso_fitness": (
                self.last_pso_result.best_fitness if self.last_pso_result is not None else 0.0
            ),
            "convergence_history": (
                list(self.last_pso_result.convergence_history)
                if self.last_pso_result is not None
                else []
            ),
            "yield_count": self.safety.yield_count,
            "deadlock_breaks": self.safety.deadlock_breaks,
            "evasion_count": self.safety.evasion_count,
            "per_robot": per_robot,
        }
