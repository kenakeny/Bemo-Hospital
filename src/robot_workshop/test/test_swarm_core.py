"""Unit and integration tests for multi-robot swarm_core (no ROS)."""

from __future__ import annotations

import math

import numpy as np
import pytest

from robot_workshop.grid_tools import GridInfo
from robot_workshop.motion import ROBOT, Pose, step as motion_step
from robot_workshop.scenario_core import Scan
from robot_workshop.swarm_core import (
    CorridorReservation,
    DEFAULT_DOCK_POSES,
    DEFAULT_ROBOT_IDS,
    DiscretePSOScheduler,
    DoorwayRegistry,
    FleetBeacon,
    GreedyDistanceScheduler,
    PeerSafetyGuard,
    SwarmFleet,
    TaskAssignment,
    build_peer_path_penalty,
    decode_assignment,
    encode_assignment,
)
from robot_workshop.task_queue import DeliveryTask


# ---------------------------------------------------------------------------
# Helpers
# ---------------------------------------------------------------------------

def _synthetic_hospital_map() -> tuple[np.ndarray, GridInfo]:
    """28 x 18 m open floor spanning all PLACES with outer boundary walls."""
    info = GridInfo(0.10, -2.0, -9.0, 280, 180)
    grid = np.zeros((180, 280), dtype=np.int8)
    grid[0, :] = grid[-1, :] = 100
    grid[:, 0] = grid[:, -1] = 100
    return grid, info


def _synthetic_corridor_map() -> tuple[np.ndarray, GridInfo]:
    """14 x 5 m corridor with walls at y = -2.5 and y = +2.5 and ends at x = -1, +13."""
    info = GridInfo(0.05, -1.0, -2.5, 280, 100)
    grid = np.zeros((100, 280), dtype=np.int8)
    grid[0:2, :] = 100
    grid[-2:, :] = 100
    grid[:, 0:2] = 100
    grid[:, -2:] = 100
    return grid, info


def _raycast_scan_with_peers(
    grid: np.ndarray,
    info: GridInfo,
    pose: Pose,
    peer_poses: list[Pose],
    stamp: float,
    sensor_x: float = 0.30,
    sensor_yaw: float = 0.0,
) -> Scan:
    """Simple raycast scan against static grid walls and circular peer robots."""
    rays = np.linspace(-2.0, 2.0, 90)
    samples = np.arange(0.12, 8.0, 0.05)
    lx = pose.x + sensor_x * math.cos(pose.theta)
    ly = pose.y + sensor_x * math.sin(pose.theta)
    ang = rays + pose.theta + sensor_yaw
    pts_x = lx + samples[None, :] * np.cos(ang)[:, None]
    pts_y = ly + samples[None, :] * np.sin(ang)[:, None]

    c = np.floor((pts_x - info.origin_x) / info.resolution).astype(int)
    rw = np.floor((pts_y - info.origin_y) / info.resolution).astype(int)
    ok = (rw >= 0) & (rw < grid.shape[0]) & (c >= 0) & (c < grid.shape[1])
    hit = np.zeros_like(ok)
    hit[ok] = grid[rw[ok], c[ok]] >= 65
    hit[~ok] = True

    for peer in peer_poses:
        hit |= np.hypot(pts_x - peer.x, pts_y - peer.y) < ROBOT.footprint_radius

    first = np.where(hit.any(axis=1), hit.argmax(axis=1), -1)
    ranges = np.where(first >= 0, samples[np.maximum(first, 0)], np.inf)
    return Scan(rays, ranges, range_min=0.12, range_max=10.0, stamp=stamp)


# ---------------------------------------------------------------------------
# 1. Comms protocol JSON round-trips & freshness / TTL checks
# ---------------------------------------------------------------------------

class TestCommsProtocol:
    def test_fleet_beacon_json_roundtrip_and_freshness(self):
        beacon = FleetBeacon(
            robot_id="bemo_2",
            stamp=12.5,
            x=4.25,
            y=-1.5,
            theta=0.75,
            v=0.28,
            w=-0.12,
            state="drive",
            task_id="T1",
            priority=3,
            authorization=2,
            target="ICU",
            queue_len=2,
        )
        raw = beacon.to_json()
        restored = FleetBeacon.from_json(raw)
        assert restored == beacon

        assert restored.is_fresh(now=12.5, max_age_s=1.0)
        assert restored.is_fresh(now=13.5, max_age_s=1.0)
        assert restored.is_fresh(now=12.1, max_age_s=1.0)
        assert not restored.is_fresh(now=13.51, max_age_s=1.0)
        assert not restored.is_fresh(now=11.9, max_age_s=1.0)

    def test_corridor_reservation_json_roundtrip_and_ttl(self):
        res = CorridorReservation(
            robot_id="bemo_1",
            priority=5,
            stamp=20.0,
            ttl_s=1.5,
            doorways=["door_pharmacy", "door_ward"],
            lookahead_xy=[(1.2345, -1.5), (2.0, -1.25)],
        )
        raw = res.to_json()
        restored = CorridorReservation.from_json(raw)
        assert restored.robot_id == "bemo_1"
        assert restored.priority == 5
        assert restored.stamp == pytest.approx(20.0)
        assert restored.ttl_s == pytest.approx(1.5)
        assert restored.doorways == ["door_pharmacy", "door_ward"]
        assert restored.lookahead_xy == [(1.234, -1.5), (2.0, -1.25)]

        assert restored.is_active(now=20.0)
        assert restored.is_active(now=21.5)
        assert not restored.is_active(now=21.51)
        assert not restored.is_active(now=19.4)

    def test_task_assignment_json_roundtrip(self):
        assign = TaskAssignment(
            task_id="E9",
            robot_id="bemo_3",
            priority=5,
            fitness=142.75,
            iteration_count=35,
            stamp=42.0,
        )
        restored = TaskAssignment.from_json(assign.to_json())
        assert restored == assign

    def test_encode_decode_assignment_roundtrip(self):
        indices = [0, 2, 1, 2, 0]
        encoded = encode_assignment(indices, num_robots=3)
        assert decode_assignment(encoded, num_robots=3) == indices


# ---------------------------------------------------------------------------
# 2. DiscretePSOScheduler
# ---------------------------------------------------------------------------

class TestDiscretePSOScheduler:
    @staticmethod
    def _three_robot_states() -> dict[str, dict]:
        return {
            rid: {"pose": DEFAULT_DOCK_POSES[rid], "remaining_s": 0.0}
            for rid in DEFAULT_ROBOT_IDS
        }

    def test_rejects_unauthorized_icu_and_ot_tasks(self):
        sched = DiscretePSOScheduler(seed=7)
        tasks = [
            DeliveryTask("bad_icu", "ICU", priority=2, authorization=1),
            DeliveryTask("bad_ot", "Operating_Theatre", priority=3, authorization=2),
            DeliveryTask("ok_icu", "ICU", priority=4, authorization=2),
            DeliveryTask("ok_ot", "Operating_Theatre", priority=5, authorization=3),
            DeliveryTask("ok_ward", "Ward", priority=1, authorization=1),
        ]
        res = sched.allocate(tasks, self._three_robot_states())
        rejected_ids = {tid for tid, _ in res.rejected}
        assert rejected_ids == {"bad_icu", "bad_ot"}
        assert set(res.assignments.keys()) == {"ok_icu", "ok_ot", "ok_ward"}

    def test_convergence_history_is_monotonic_non_increasing(self):
        sched = DiscretePSOScheduler(swarm_size=24, max_iter=35, seed=123)
        tasks = [
            DeliveryTask("T1", "Ward", pickup="Pharmacy", priority=2),
            DeliveryTask("T2", "Reception", pickup="Laboratory", priority=1),
            DeliveryTask("T3", "Emergency", pickup="Pharmacy", priority=2),
            DeliveryTask("T4", "ICU", pickup="Emergency", priority=5, authorization=2),
            DeliveryTask("T5", "Laboratory", pickup="Reception", priority=1),
            DeliveryTask("T6", "Operating_Theatre", pickup="Ward", priority=3, authorization=3),
        ]
        res = sched.allocate(tasks, self._three_robot_states())
        hist = res.convergence_history
        assert len(hist) == 35
        for prev, curr in zip(hist, hist[1:]):
            assert curr <= prev + 1e-12
        assert res.best_fitness == pytest.approx(hist[-1])

    def test_balances_across_three_robots_and_beats_single_robot_makespan(self):
        sched = DiscretePSOScheduler(swarm_size=24, max_iter=35, seed=42)
        tasks = [
            DeliveryTask("T1", "Ward", pickup="Pharmacy", priority=1),
            DeliveryTask("T2", "Reception", pickup="Laboratory", priority=1),
            DeliveryTask("T3", "Emergency", pickup="Pharmacy", priority=1),
            DeliveryTask("T4", "Laboratory", pickup="Reception", priority=1),
            DeliveryTask("T5", "Pharmacy", pickup="Ward", priority=1),
            DeliveryTask("T6", "ICU", pickup="Emergency", priority=2, authorization=2),
        ]
        res_1 = sched.allocate(tasks, {"bemo_1": {"pose": DEFAULT_DOCK_POSES["bemo_1"], "remaining_s": 0.0}})
        res_3 = sched.allocate(tasks, self._three_robot_states())

        assert res_3.makespan_s < res_1.makespan_s * 0.55
        used_robots = set(res_3.assignments.values())
        assert len(used_robots) == 3

    def test_deterministic_reproducibility_with_fixed_seed(self):
        tasks = [
            DeliveryTask("T1", "Ward", pickup="Pharmacy", priority=2),
            DeliveryTask("T2", "Reception", pickup="Laboratory", priority=1),
            DeliveryTask("T3", "Emergency", pickup="Pharmacy", priority=1),
            DeliveryTask("T4", "ICU", pickup="Emergency", priority=5, authorization=2),
            DeliveryTask("T5", "Laboratory", pickup="Ward", priority=1),
        ]
        s1 = DiscretePSOScheduler(seed=99)
        s2 = DiscretePSOScheduler(seed=99)
        r1 = s1.allocate(tasks, self._three_robot_states())
        r2 = s2.allocate(tasks, self._three_robot_states())
        assert r1.assignments == r2.assignments
        assert r1.best_fitness == pytest.approx(r2.best_fitness)
        assert r1.convergence_history == r2.convergence_history


# ---------------------------------------------------------------------------
# 3. PeerSafetyGuard & DoorwayRegistry
# ---------------------------------------------------------------------------

class TestPeerSafetyGuard:
    def test_emergency_never_yields_to_lower_priority_peer_at_doorway(self):
        guard = PeerSafetyGuard()
        now = 10.0
        em_res = CorridorReservation(
            robot_id="bemo_3",
            priority=5,
            stamp=now,
            doorways=["door_pharmacy"],
            lookahead_xy=[(1.5, -0.5), (1.5, -1.5)],
        )
        routine_res = CorridorReservation(
            robot_id="bemo_1",
            priority=2,
            stamp=now,
            doorways=["door_pharmacy"],
            lookahead_xy=[(1.5, -1.4), (1.5, -1.8)],
        )
        beacons = {
            "bemo_1": FleetBeacon("bemo_1", now, 1.5, -1.4, 0.0, priority=2),
            "bemo_3": FleetBeacon("bemo_3", now, 1.5, -0.5, -1.57, priority=5),
        }
        reservations = {"bemo_1": routine_res, "bemo_3": em_res}

        # Emergency does NOT yield even though bemo_1 is closer and has lower ID.
        em_yield, _ = guard.check_reservation_yield(
            em_res, Pose(1.5, -0.5, -1.57), reservations, beacons, now
        )
        assert not em_yield

        # Lower-priority peer MUST yield to emergency.
        rt_yield, reason = guard.check_reservation_yield(
            routine_res, Pose(1.5, -1.4, 0.0), reservations, beacons, now
        )
        assert rt_yield
        assert "higher-priority" in reason

    def test_lower_priority_yields_to_higher_priority_peer(self):
        guard = PeerSafetyGuard()
        now = 5.0
        low_res = CorridorReservation("bemo_1", priority=1, stamp=now, doorways=["door_ward"], lookahead_xy=[(2.5, 1.2)])
        high_res = CorridorReservation("bemo_2", priority=3, stamp=now, doorways=["door_ward"], lookahead_xy=[(2.5, 2.0)])
        beacons = {
            "bemo_1": FleetBeacon("bemo_1", now, 2.5, 1.2, 1.57, priority=1),
            "bemo_2": FleetBeacon("bemo_2", now, 2.5, 2.0, -1.57, priority=3),
        }
        reservations = {"bemo_1": low_res, "bemo_2": high_res}

        low_yield, _ = guard.check_reservation_yield(low_res, Pose(2.5, 1.2, 1.57), reservations, beacons, now)
        high_yield, _ = guard.check_reservation_yield(high_res, Pose(2.5, 2.0, -1.57), reservations, beacons, now)
        assert low_yield
        assert not high_yield

    def test_equal_priority_tie_breaking_closer_then_lower_id(self):
        guard = PeerSafetyGuard()
        now = 8.0
        # door_laboratory is at (7.5, -1.5).
        # Case A: bemo_2 is closer (0.2 m away) than bemo_1 (1.2 m away) -> bemo_1 yields.
        res1 = CorridorReservation("bemo_1", priority=2, stamp=now, doorways=["door_laboratory"], lookahead_xy=[(7.5, -0.3)])
        res2 = CorridorReservation("bemo_2", priority=2, stamp=now, doorways=["door_laboratory"], lookahead_xy=[(7.5, -1.3)])
        beacons_a = {
            "bemo_1": FleetBeacon("bemo_1", now, 7.5, -0.3, -1.57, priority=2),
            "bemo_2": FleetBeacon("bemo_2", now, 7.5, -1.3, 1.57, priority=2),
        }
        y1, _ = guard.check_reservation_yield(res1, Pose(7.5, -0.3, -1.57), {"bemo_1": res1, "bemo_2": res2}, beacons_a, now)
        y2, _ = guard.check_reservation_yield(res2, Pose(7.5, -1.3, 1.57), {"bemo_1": res1, "bemo_2": res2}, beacons_a, now)
        assert y1
        assert not y2

        # Case B: equidistant (both 0.5 m from door_laboratory) -> higher robot_id (bemo_2) yields.
        beacons_b = {
            "bemo_1": FleetBeacon("bemo_1", now, 7.5, -1.0, -1.57, priority=2),
            "bemo_2": FleetBeacon("bemo_2", now, 7.5, -2.0, 1.57, priority=2),
        }
        y1_eq, _ = guard.check_reservation_yield(res1, Pose(7.5, -1.0, -1.57), {"bemo_1": res1, "bemo_2": res2}, beacons_b, now)
        y2_eq, _ = guard.check_reservation_yield(res2, Pose(7.5, -2.0, 1.57), {"bemo_1": res1, "bemo_2": res2}, beacons_b, now)
        assert not y1_eq
        assert y2_eq

    def test_stale_beacons_and_expired_reservations_are_ignored(self):
        guard = PeerSafetyGuard()
        now = 20.0
        my_res = CorridorReservation("bemo_1", priority=1, stamp=now, doorways=["door_ward"], lookahead_xy=[(2.5, 1.5)])
        expired_res = CorridorReservation("bemo_2", priority=5, stamp=now - 2.0, ttl_s=1.5, doorways=["door_ward"], lookahead_xy=[(2.5, 1.5)])
        stale_beacon = FleetBeacon("bemo_2", stamp=now - 1.5, x=2.6, y=1.5, theta=math.pi, v=0.0, priority=5)

        should_yield, _ = guard.check_reservation_yield(
            my_res, Pose(2.5, 1.5, 0.0), {"bemo_2": expired_res}, {"bemo_2": stale_beacon}, now
        )
        assert not should_yield

        # Filter should also ignore the stale beacon even though it is only 0.1 m away.
        v_out, w_out, action = guard.filter_cmd_for_peers(
            robot_id="bemo_1",
            pose=Pose(2.5, 1.5, 0.0),
            cmd_v=0.30,
            cmd_w=0.0,
            my_priority=1,
            my_res=my_res,
            peer_reservations={"bemo_2": expired_res},
            peer_beacons={"bemo_2": stale_beacon},
            now=now,
        )
        assert action == "pass"
        assert v_out == pytest.approx(0.30)
        assert w_out == pytest.approx(0.0)

    def test_deadlock_detector_triggers_sidestep_and_replan_after_3s(self):
        guard = PeerSafetyGuard()
        dt = 0.05
        pose_1 = Pose(4.0, 0.0, 0.0)
        pose_2 = Pose(5.0, 0.0, math.pi)  # 1.0 m apart (< 1.8 m DEADLOCK_DIST)

        triggered_1 = False
        triggered_2 = False
        for step_idx in range(65):  # 3.25 s > 3.0 s DEADLOCK_TRIGGER_S
            t = step_idx * dt
            beacons = {
                "bemo_1": FleetBeacon("bemo_1", t, pose_1.x, pose_1.y, pose_1.theta, v=0.0, priority=2),
                "bemo_2": FleetBeacon("bemo_2", t, pose_2.x, pose_2.y, pose_2.theta, v=0.0, priority=2),
            }
            if guard.update_deadlock("bemo_1", pose_1, 0.0, my_priority=2, peer_beacons=beacons, now=t, dt=dt):
                triggered_1 = True
            if guard.update_deadlock("bemo_2", pose_2, 0.0, my_priority=2, peer_beacons=beacons, now=t, dt=dt):
                triggered_2 = True

        # Equal priority: higher robot_id (bemo_2) breaks deadlock, bemo_1 does not.
        assert not triggered_1
        assert triggered_2
        assert guard.deadlock_breaks == 1
        assert guard.consume_replan_request("bemo_2") is True
        assert guard.consume_replan_request("bemo_2") is False
        assert guard.consume_replan_request("bemo_1") is False

        # During sidestep window, filter_cmd_for_peers returns yield_sidestep with non-zero escape motion.
        t_after = 65 * dt
        beacons = {
            "bemo_1": FleetBeacon("bemo_1", t_after, pose_1.x, pose_1.y, pose_1.theta, v=0.0, priority=2),
            "bemo_2": FleetBeacon("bemo_2", t_after, pose_2.x, pose_2.y, pose_2.theta, v=0.0, priority=2),
        }
        v_esc, w_esc, action = guard.filter_cmd_for_peers(
            robot_id="bemo_2",
            pose=pose_2,
            cmd_v=0.0,
            cmd_w=0.0,
            my_priority=2,
            my_res=None,
            peer_reservations={},
            peer_beacons=beacons,
            now=t_after,
            dt=dt,
            rear_clear=2.0,
        )
        assert action == "yield_sidestep"
        assert (v_esc != 0.0) or (w_esc != 0.0)


# ---------------------------------------------------------------------------
# 4. SwarmFleet orchestration, preemption, and mini-simulation
# ---------------------------------------------------------------------------

class TestSwarmFleet:
    def test_batch_submission_allocation_and_emergency_preemption(self):
        grid, info = _synthetic_hospital_map()
        fleet = SwarmFleet(grid, info, controller_kwargs={"algorithm": "astar", "speed": 0.30})

        outcomes = fleet.submit_tasks(
            [
                {"id": "R1", "pickup": "Pharmacy", "destination": "Ward", "priority": 1},
                {"id": "R2", "pickup": "Laboratory", "destination": "Reception", "priority": 1},
                {"id": "R3", "pickup": "Emergency", "destination": "ICU", "priority": 1, "authorization": 2},
                {"id": "R4", "pickup": "Ward", "destination": "Laboratory", "priority": 1},
                {"id": "BAD_OT", "destination": "Operating_Theatre", "priority": 4, "authorization": 1},
            ],
            t=0.0,
        )
        by_id = {tid: (ok, reason) for tid, ok, reason in outcomes}
        assert by_id["R1"][0] is True
        assert by_id["R2"][0] is True
        assert by_id["R3"][0] is True
        assert by_id["R4"][0] is True
        assert by_id["BAD_OT"][0] is False
        assert fleet.fleet_summary()["rejected_count"] == 1

        # Step once so every robot activates its assigned routine task.
        clear = Scan(np.linspace(-2.0, 2.0, 60), np.full(60, np.inf), stamp=0.0)
        for rid in DEFAULT_ROBOT_IDS:
            fleet.step_robot(rid, 0.0, fleet.poses[rid], clear, clear)
            assert fleet.controllers[rid].active is not None

        # Submit an emergency while all 3 robots are busy on priority=1 tasks.
        ok, _ = fleet.submit_task(
            {"id": "EMG1", "destination": "ICU", "priority": 5, "authorization": 2},
            t=1.0,
        )
        assert ok is True
        assert fleet.preemptions == 1

        # One robot should immediately hold EMG1 (active or top of its queue) and
        # the interrupted routine task must still be queued in the fleet (not lost).
        active_or_queued = set()
        for rid in DEFAULT_ROBOT_IDS:
            ctrl = fleet.controllers[rid]
            if ctrl.active is not None:
                active_or_queued.add(ctrl.active.task_id)
            for tk in ctrl.queue.snapshot():
                active_or_queued.add(tk.task_id)
            for tk in fleet.assigned_queues[rid]:
                active_or_queued.add(tk.task_id)
        assert {"R1", "R2", "R3", "R4", "EMG1"}.issubset(active_or_queued)

    def test_two_robots_pass_in_corridor_with_zero_peer_collisions(self, monkeypatch):
        """End-to-end mini-simulation: 2 robots cross head-on in a synthetic corridor."""
        grid, info = _synthetic_corridor_map()
        # Temporarily register synthetic West/East endpoints for this corridor test.
        from robot_workshop import hospital_nav_core

        monkeypatch.setitem(hospital_nav_core.PLACES, "WestEnd", (1.0, -0.5))
        monkeypatch.setitem(hospital_nav_core.PLACES, "EastEnd", (10.0, 0.5))

        robot_ids = ("bemo_1", "bemo_2")
        docks = {
            "bemo_1": Pose(1.0, 0.5, 0.0),
            "bemo_2": Pose(10.0, -0.5, math.pi),
        }
        fleet = SwarmFleet(
            grid,
            info,
            robot_ids=robot_ids,
            dock_poses=docks,
            doorway_registry=DoorwayRegistry(doorways={"mid_door": (5.5, 0.0)}),
            controller_kwargs={"algorithm": "astar", "speed": 0.30, "dt": 0.05},
        )
        # Directly assign crossing tasks so bemo_1 drives East and bemo_2 drives West.
        fleet.controllers["bemo_1"].submit(DeliveryTask("C1", "EastEnd", priority=2), t=0.0)
        fleet.controllers["bemo_2"].submit(DeliveryTask("C2", "WestEnd", priority=1), t=0.0)

        dt = 0.05
        poses = {rid: Pose(d.x, d.y, d.theta) for rid, d in docks.items()}
        scans: dict[str, tuple[Scan | None, Scan | None]] = {rid: (None, None) for rid in robot_ids}
        min_center_dist = float("inf")
        peer_contact_steps = 0

        for k in range(int(140.0 / dt)):
            t = k * dt
            if k % 4 == 0:
                for rid in robot_ids:
                    peers = [poses[p] for p in robot_ids if p != rid]
                    front = _raycast_scan_with_peers(grid, info, poses[rid], peers, t, 0.30, 0.0)
                    rear = _raycast_scan_with_peers(grid, info, poses[rid], peers, t, -0.30, math.pi)
                    scans[rid] = (front, rear)

            cmds = {}
            for rid in robot_ids:
                front, rear = scans[rid]
                cmds[rid] = fleet.step_robot(rid, t, poses[rid], front, rear)

            for rid in robot_ids:
                v, w = cmds[rid]
                poses[rid] = motion_step(poses[rid], v, w, dt)

            d = math.hypot(poses["bemo_1"].x - poses["bemo_2"].x, poses["bemo_1"].y - poses["bemo_2"].y)
            min_center_dist = min(min_center_dist, d)
            if d < 2.0 * ROBOT.footprint_radius:
                peer_contact_steps += 1

            if fleet.all_done():
                break

        summary = fleet.fleet_summary()
        assert summary["completed_count"] == 2
        assert summary["failed_count"] == 0
        assert peer_contact_steps == 0
        assert min_center_dist >= 2.0 * ROBOT.footprint_radius

    def test_priority_distance_scheduler_and_fleet_integration(self):
        sched = GreedyDistanceScheduler(nominal_speed=0.35)
        states = {
            rid: {"pose": DEFAULT_DOCK_POSES[rid], "remaining_s": 0.0}
            for rid in DEFAULT_ROBOT_IDS
        }
        tasks = [
            DeliveryTask.from_dict({"id": "BAD_OT", "destination": "Operating_Theatre", "priority": 4, "authorization": 1}),
            DeliveryTask.from_dict({"id": "URG_ICU", "pickup": "Emergency", "destination": "ICU", "priority": 5, "authorization": 2}),
            DeliveryTask.from_dict({"id": "RT_WARD", "pickup": "Pharmacy", "destination": "Ward", "priority": 1, "authorization": 1}),
            DeliveryTask.from_dict({"id": "RT_REC", "pickup": "Laboratory", "destination": "Reception", "priority": 1, "authorization": 1}),
        ]
        res = sched.allocate(tasks, states)
        assert res.allocator == "priority_distance"
        assert [tid for tid, _ in res.rejected] == ["BAD_OT"]
        assert set(res.assignments.keys()) == {"URG_ICU", "RT_WARD", "RT_REC"}
        assert len(set(res.assignments.values())) == 3

        grid, info = _synthetic_hospital_map()
        fleet = SwarmFleet(grid, info, allocator="priority_distance")
        fleet.submit_tasks(tasks[1:], t=0.0)
        summary = fleet.fleet_summary()
        assert summary["allocator"] == "priority_distance"
        assert summary["pso_runs"] == 1

    def test_idle_docked_robots_stay_still_without_deadlock_breaks(self):
        grid, info = _synthetic_hospital_map()
        fleet = SwarmFleet(grid, info)
        dt = 0.05
        poses = {rid: Pose(p.x, p.y, p.theta) for rid, p in DEFAULT_DOCK_POSES.items()}
        for k in range(int(5.0 / dt)):
            t = k * dt
            for rid in DEFAULT_ROBOT_IDS:
                peers = [poses[p] for p in DEFAULT_ROBOT_IDS if p != rid]
                scan = _raycast_scan_with_peers(grid, info, poses[rid], peers, t, 0.30, 0.0)
                rear = _raycast_scan_with_peers(grid, info, poses[rid], peers, t, -0.30, math.pi)
                v, w = fleet.step_robot(rid, t, poses[rid], scan, rear)
                assert v == 0.0 and w == 0.0
        assert fleet.fleet_summary()["deadlock_breaks"] == 0

    def test_yield_distance_cutoff_and_equal_priority_patience_cap(self):
        guard = PeerSafetyGuard()
        now = 10.0
        my_pose = Pose(4.0, 0.0, 0.0)
        my_res = CorridorReservation("bemo_1", priority=2, stamp=now, doorways=["door_pharmacy"], lookahead_xy=[(1.5, -1.5)])

        # Far peer (> MAX_YIELD_PEER_DIST = 2.4 m) must not trigger reservation yield.
        far_peer_res = CorridorReservation("bemo_2", priority=2, stamp=now, doorways=["door_pharmacy"], lookahead_xy=[(1.5, -1.5)])
        far_beacons = {"bemo_2": FleetBeacon("bemo_2", now, 7.2, -3.5, 0.0, v=0.0, priority=2)}
        should_far, _ = guard.check_reservation_yield(my_res, my_pose, {"bemo_2": far_peer_res}, far_beacons, now)
        assert not should_far

        # Equal-priority yield expires after MAX_EQUAL_YIELD_S (4.0 s) and requests replan.
        close_res = CorridorReservation("bemo_2", priority=2, stamp=now, doorways=["door_pharmacy"], lookahead_xy=[(1.5, -1.5)])
        for k in range(82):  # 4.10 s at dt=0.05
            t = now + k * 0.05
            r1 = CorridorReservation("bemo_1", priority=2, stamp=t, doorways=["door_pharmacy"], lookahead_xy=[(1.5, -1.5)])
            r2 = CorridorReservation("bemo_2", priority=2, stamp=t, doorways=["door_pharmacy"], lookahead_xy=[(1.5, -1.5)])
            beacons = {
                "bemo_1": FleetBeacon("bemo_1", t, 2.5, -0.5, 0.0, v=0.0, priority=2),
                "bemo_2": FleetBeacon("bemo_2", t, 1.5, -1.4, 0.0, v=0.0, priority=2),
            }
            v, w, action = guard.filter_cmd_for_peers(
                "bemo_1", Pose(2.5, -0.5, 0.0), 0.35, 0.0, 2, r1, {"bemo_2": r2}, beacons, t, dt=0.05
            )
        assert action == "pass"
        assert v == pytest.approx(0.35)
        assert guard.consume_replan_request("bemo_1") is True

        # Higher-priority moving peer yield never expires even past 5.0 s when already off its path.
        em_guard = PeerSafetyGuard()
        for k in range(105):  # 5.25 s
            t = now + k * 0.05
            r1 = CorridorReservation("bemo_1", priority=2, stamp=t, doorways=["door_pharmacy"], lookahead_xy=[(1.5, -1.5)])
            r_em = CorridorReservation("bemo_3", priority=5, stamp=t, doorways=["door_pharmacy"], lookahead_xy=[(1.5, -1.5)])
            beacons = {
                "bemo_1": FleetBeacon("bemo_1", t, 2.5, -0.5, 0.0, v=0.0, priority=2),
                "bemo_3": FleetBeacon("bemo_3", t, 1.5, -1.4, 0.0, v=0.35, priority=5),
            }
            v_hi, _, act_hi = em_guard.filter_cmd_for_peers(
                "bemo_1", Pose(2.5, -0.5, 0.0), 0.35, 0.0, 2, r1, {"bemo_3": r_em}, beacons, t, dt=0.05
            )
        assert act_hi == "yield_reservation"
        assert v_hi == 0.0

        # Path-aware pull-aside: standing directly on emergency peer's path moves off it; standing 1.2m aside just pauses.
        pull_guard = PeerSafetyGuard()
        peer_path = [(1.5, 0.0), (2.5, 0.0), (3.5, 0.0)]
        r_on = CorridorReservation("bemo_1", priority=2, stamp=now, doorways=[], lookahead_xy=[(2.5, 0.0)])
        r_em_path = CorridorReservation("bemo_3", priority=5, stamp=now, doorways=[], lookahead_xy=peer_path)
        beacons_path = {"bemo_3": FleetBeacon("bemo_3", now, 1.5, 0.0, 0.0, v=0.35, priority=5)}

        p_on = Pose(2.5, 0.0, math.pi)
        v_p, w_p, act_p = pull_guard.filter_cmd_for_peers(
            "bemo_1", p_on, 0.35, 0.0, 2, r_on, {"bemo_3": r_em_path}, beacons_path, now, dt=0.05
        )
        assert act_p == "yield_pull_aside"
        p_after = p_on
        for _ in range(10):
            p_after = motion_step(p_after, v_p, w_p, 0.05)
        d_before = min(math.hypot(p_on.x - px, p_on.y - py) for px, py in peer_path)
        d_after = min(math.hypot(p_after.x - px, p_after.y - py) for px, py in peer_path)
        assert d_after > d_before + 0.02

        p_off = Pose(2.5, 1.2, 0.0)
        r_off = CorridorReservation("bemo_1", priority=2, stamp=now, doorways=["door_ward"], lookahead_xy=[(2.5, 1.2)])
        r_em_door = CorridorReservation("bemo_3", priority=5, stamp=now, doorways=["door_ward"], lookahead_xy=peer_path)
        v_off, w_off, act_off = pull_guard.filter_cmd_for_peers(
            "bemo_1", p_off, 0.35, 0.0, 2, r_off, {"bemo_3": r_em_door}, beacons_path, now, dt=0.05
        )
        assert act_off == "yield_reservation"
        assert v_off == 0.0 and w_off == 0.0

    def test_prioritized_path_penalty_slices_passed_cells_decays_and_guides_astar_and_dijkstra(self):
        from robot_workshop.grid_tools import world_to_grid
        from robot_workshop.hospital_nav_core import plan_route

        grid, info = _synthetic_corridor_map()
        # Peer path along y = 0.0 from x = 0.5 to x = 11.5; peer is already at index 40 (x = 4.5).
        xs = np.linspace(0.5, 11.5, 111)
        peer_path = np.column_stack([xs, np.zeros_like(xs)])
        pen = build_peer_path_penalty(grid.shape, info, [(peer_path, 40)], base_weight=6.0, decay_m=4.0, radius_m=0.55)
        assert pen is not None

        # Already-traveled point (x=1.5, y=0.0) has 0 penalty; near future (x=5.0) > far future (x=9.5).
        r_past, c_past = world_to_grid(1.5, 0.0, info)
        r_near, c_near = world_to_grid(5.0, 0.0, info)
        r_far, c_far = world_to_grid(9.5, 0.0, info)
        assert pen[r_past, c_past] == pytest.approx(0.0)
        assert pen[r_near, c_near] > pen[r_far, c_far] > 0.0

        # Both A* and Dijkstra steer laterally off y=0 when peer occupies y=0..1.
        for algo in ("astar", "dijkstra"):
            res = plan_route(grid, info, (4.0, 0.0), (10.0, 0.0), radius_m=0.40, smooth=False, algorithm=algo, extra_penalty=pen)
            assert res["ok"]
            max_abs_y = float(np.max(np.abs(res["path_xy"][:, 1])))
            assert max_abs_y >= 0.45


def test_failed_pickup_retry_visits_pickup_and_preserves_payload():
    """Retry after a pre-pickup failure must preserve payload and restart at pickup stage."""
    grid, info = _synthetic_corridor_map()
    fleet = SwarmFleet(grid, info, robot_ids=("bemo_1", "bemo_2"))
    task = DeliveryTask.from_dict({
        "id": "S3", "pickup": "Emergency", "destination": "Pharmacy",
        "priority": 1, "authorization": 1, "payload": "blood_pack",
    })
    fleet._task_specs["S3"] = task
    fleet.controllers["bemo_1"].failed.append("S3")

    reassigned = fleet._reassign_failed_pickup("bemo_1", "S3", t=10.0)
    assert reassigned is True
    assert "S3" not in fleet.controllers["bemo_1"].failed

    c2 = fleet.controllers["bemo_2"]
    queued = c2.queue.snapshot()
    assert len(queued) == 1
    assert queued[0].task_id == "S3"
    assert queued[0].stage == "pickup"
    assert queued[0].target == "Emergency"
    assert queued[0].payload == "blood_pack"

    # Pop into active (as MissionController.step does) and trace pickup (Emergency) -> delivery (Pharmacy) -> completed.
    c2.active = c2.queue.pop()
    c2.metrics["S3"] = {"task_id": "S3", "status": "ACTIVE", "t_start": 10.0, "preemptions": 0, "wait_s": 0.0, "distance_m": 0.0}
    c2._arrive()
    assert c2.active is not None
    assert c2.active.stage == "delivery"
    assert c2.active.target == "Pharmacy"
    c2.state = "idle"
    c2._arrive()
    assert "S3" in c2.completed
    evs = [ev for _, ev, tid, _ in c2.events if tid == "S3"]
    assert "PICKED_UP" in evs and "COMPLETED" in evs
    assert evs.index("PICKED_UP") < evs.index("COMPLETED")


def test_post_pickup_emergency_preemption_stays_with_original_carrier():
    """Once a robot has picked up an item, preemption/reallocation/work-stealing cannot transfer it."""
    grid, info = _synthetic_corridor_map()
    fleet = SwarmFleet(grid, info, robot_ids=("bemo_1", "bemo_2"))
    # bemo_1 already picked up R1 (stage == "delivery"); bemo_2 is also busy on R2.
    t1 = DeliveryTask("R1", destination="Ward", priority=1, authorization=1, pickup="Pharmacy", payload="insulin", stage="delivery")
    t2 = DeliveryTask("R2", destination="Reception", priority=2, authorization=1, pickup="Laboratory", stage="pickup")
    # Place bemo_1 closest to Emergency so emergency preemption interrupts bemo_1 (carrying R1).
    fleet.poses["bemo_1"] = Pose(12.0, -4.0, 0.0)
    fleet.poses["bemo_2"] = Pose(0.0, 0.0, 0.0)
    fleet.controllers["bemo_1"].active = t1
    fleet.controllers["bemo_2"].active = t2
    fleet.known_ids.update({"R1", "R2"})

    # Submit priority-5 emergency -> must preempt closest bemo_1, keeping R1 pinned to bemo_1.
    urgent = DeliveryTask.from_dict({
        "id": "U1", "pickup": "Emergency", "destination": "ICU", "priority": 5, "authorization": 2,
    })
    fleet.submit_task(urgent, t=20.0)

    # R1 must NOT be assigned to bemo_2 even if reallocate(reshuffle=True) runs when bemo_2 is idle.
    assert any(tk.task_id == "R1" for tk in fleet.assigned_queues["bemo_1"])
    assert not any(tk.task_id == "R1" for tk in fleet.assigned_queues["bemo_2"])
    fleet.controllers["bemo_2"].active = None
    fleet.controllers["bemo_2"].state = "idle"
    fleet.reallocate(t=25.0, reshuffle=True)
    assert any(tk.task_id == "R1" for tk in fleet.assigned_queues["bemo_1"])
    assert not any(tk.task_id == "R1" for tk in fleet.assigned_queues["bemo_2"])

    # After bemo_1 finishes U1, bemo_1 itself resumes R1 in delivery stage and completes it.
    c1 = fleet.controllers["bemo_1"]
    c1.active = None
    c1.state = "idle"
    while len(c1.queue):
        c1.queue.pop()
    fleet._dispatch_if_idle("bemo_1", t=50.0)
    queued_c1 = c1.queue.snapshot()
    assert len(queued_c1) == 1
    assert queued_c1[0].task_id == "R1"
    assert queued_c1[0].stage == "delivery"
    assert queued_c1[0].payload == "insulin"
    c1.active = c1.queue.pop()
    c1.metrics["R1"] = {"task_id": "R1", "status": "ACTIVE", "t_start": 50.0, "preemptions": 0, "wait_s": 0.0, "distance_m": 0.0}
    c1._arrive()
    assert "R1" in c1.completed
    assert "R1" not in fleet.controllers["bemo_2"].completed


def test_normal_order_does_not_reshuffle_existing_queues():
    """Submitting a normal (priority < 5) order assigns only the new order without reshuffling peers."""
    grid, info = _synthetic_corridor_map()
    fleet = SwarmFleet(grid, info, robot_ids=("bemo_1", "bemo_2"))
    # Both robots are active and bemo_1 already has Q1 queued.
    fleet.controllers["bemo_1"].active = DeliveryTask("A1", destination="Ward", priority=1, pickup="Pharmacy", stage="pickup")
    fleet.controllers["bemo_2"].active = DeliveryTask("A2", destination="Reception", priority=1, pickup="Laboratory", stage="pickup")
    q1 = DeliveryTask.from_dict({"id": "Q1", "pickup": "Emergency", "destination": "Pharmacy", "priority": 1})
    fleet.assigned_queues["bemo_1"].append(q1)
    fleet.known_ids.update({"A1", "A2", "Q1"})

    # Submit one new normal order N1 -> Q1 must stay in bemo_1's queue (no reshuffling).
    ok, _ = fleet.submit_task({"id": "N1", "pickup": "Ward", "destination": "Laboratory", "priority": 2}, t=15.0)
    assert ok is True
    assert any(tk.task_id == "Q1" for tk in fleet.assigned_queues["bemo_1"])
    assert not any(tk.task_id == "Q1" for tk in fleet.assigned_queues["bemo_2"])
    assert any(tk.task_id == "N1" for q in fleet.assigned_queues.values() for tk in q)


def test_hard_stop_nose_to_nose_triggers_deadlock_sidestep_and_replan():
    """Two nose-to-nose robots inside HARD_PEER_DIST must trigger deadlock sidestep + replan."""
    guard = PeerSafetyGuard()
    p1 = Pose(5.0, 0.0, 0.0)
    p2 = Pose(5.68, 0.0, math.pi)  # 0.68 m apart: in hard_stop band [0.64, 0.72) m, facing each other
    r1 = CorridorReservation("bemo_1", priority=1, stamp=0.0, doorways=[], lookahead_xy=[(5.5, 0.0)])
    r2 = CorridorReservation("bemo_2", priority=1, stamp=0.0, doorways=[], lookahead_xy=[(5.1, 0.0)])

    saw_hard_stop = False
    saw_sidestep = False
    for k in range(70):  # 3.5 s at dt=0.05
        t = 10.0 + k * 0.05
        beacons = {
            "bemo_1": FleetBeacon("bemo_1", t, p1.x, p1.y, p1.theta, v=0.0, priority=1),
            "bemo_2": FleetBeacon("bemo_2", t, p2.x, p2.y, p2.theta, v=0.0, priority=1),
        }
        _, _, act1 = guard.filter_cmd_for_peers(
            "bemo_1", p1, 0.35, 0.0, 1, r1, {"bemo_2": r2}, beacons, t, dt=0.05, my_state="moving"
        )
        _, _, act2 = guard.filter_cmd_for_peers(
            "bemo_2", p2, 0.35, 0.0, 1, r2, {"bemo_1": r1}, beacons, t, dt=0.05, my_state="moving"
        )
        if act1 == "hard_stop" or act2 == "hard_stop":
            saw_hard_stop = True
        if act1 == "yield_sidestep" or act2 == "yield_sidestep":
            saw_sidestep = True
            break

    assert saw_hard_stop is True
    assert saw_sidestep is True
    assert guard.deadlock_breaks >= 1
    assert guard.consume_replan_request("bemo_1") or guard.consume_replan_request("bemo_2")


def test_emergency_preemption_prefers_nearest_robot_over_routine_priority():
    """Priority-5 emergency preempts the closest robot even if a farther robot has lower routine priority."""
    from robot_workshop.hospital_nav_core import find_place

    grid, info = _synthetic_corridor_map()
    fleet = SwarmFleet(grid, info, robot_ids=("bemo_1", "bemo_2"))
    emerg_xy = find_place("Emergency")
    assert emerg_xy is not None

    # bemo_1 is far away on priority 1; bemo_2 is right next to Emergency on priority 2.
    fleet.poses["bemo_1"] = Pose(emerg_xy[0] - 10.0, emerg_xy[1], 0.0)
    fleet.poses["bemo_2"] = Pose(emerg_xy[0] - 0.5, emerg_xy[1], 0.0)
    fleet.controllers["bemo_1"].active = DeliveryTask("R1", destination="Ward", priority=1, pickup="Pharmacy", stage="pickup")
    fleet.controllers["bemo_2"].active = DeliveryTask("R2", destination="Ward", priority=2, pickup="Laboratory", stage="pickup")

    urgent = DeliveryTask.from_dict({"id": "U1", "pickup": "Emergency", "destination": "ICU", "priority": 5, "authorization": 2})
    fleet._preempt_for_emergency(urgent, t=20.0)

    assert fleet.controllers["bemo_2"].active is None
    assert fleet.controllers["bemo_1"].active is not None



