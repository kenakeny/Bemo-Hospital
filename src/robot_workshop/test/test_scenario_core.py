"""Tests for the mission logic (no ROS)."""
import math
from types import SimpleNamespace
import unittest

import numpy as np

from robot_workshop.grid_tools import GridInfo
from robot_workshop.hospital_nav_core import despeckle, plan_route
from robot_workshop.motion import ROBOT, Pose
from robot_workshop.restricted_zones import RESTRICTED_ZONES
from robot_workshop.scenario_core import (DynamicLayer, MissionController, Scan,
                                          first_conflict, scan_from_msg,
                                          scan_is_valid, scan_points_map)


def room_map():
    """10 x 6 m free room, 0.05 m cells, origin (-1, -3), walls around."""
    info = GridInfo(0.05, -1.0, -3.0, 200, 120)
    grid = np.zeros((120, 200), dtype=np.int8)
    grid[0, :] = grid[-1, :] = 100
    grid[:, 0] = grid[:, -1] = 100
    return grid, info


class CoreTests(unittest.TestCase):
    def test_despeckle_removes_dots_keeps_walls(self):
        grid, _ = room_map()
        grid[60, 100] = 100
        cleaned = despeckle(grid)
        self.assertEqual(cleaned[60, 100], 0)
        self.assertEqual(cleaned[0, 50], 100)

    def test_all_algorithms_same_cost_astar_vs_dijkstra(self):
        grid, info = room_map()
        res = {a: plan_route(grid, info, (0.0, 0.0), (7.0, 1.0), 0.3, smooth=False, algorithm=a)
               for a in ("astar", "dijkstra", "astar8", "dijkstra8")}
        for r in res.values():
            self.assertTrue(r["ok"])
        self.assertLess(res["astar"]["expanded"], res["dijkstra"]["expanded"])

    def test_extra_blocked_is_avoided(self):
        grid, info = room_map()
        extra = np.zeros(grid.shape, dtype=bool)
        extra[40:80, 90:100] = True            # wall of cells across the middle
        r = plan_route(grid, info, (0.0, 0.0), (7.0, 0.0), 0.3, algorithm="astar8", extra_blocked=extra)
        self.assertTrue(r["ok"])
        self.assertTrue(np.all(np.abs(r["path_xy"][:, 1]) > 0.5) or r["path_xy"][:, 1].max() > 1.0
                        or r["path_xy"][:, 1].min() < -1.0)


class LayerTests(unittest.TestCase):
    def test_wall_hits_are_explained_new_hit_is_not(self):
        grid, info = room_map()
        layer = DynamicLayer(grid, info)
        pts = np.array([[-0.99, 0.0], [3.0, 0.0]])        # first on the wall, second in free space
        layer.update(0.0, pts)
        self.assertEqual(len(layer.points()), 1)

    def test_moving_expires_standing_persists(self):
        grid, info = room_map()
        layer = DynamicLayer(grid, info)
        for k in range(60):                                 # 3 s at 20 Hz, same spot
            layer.update(k * 0.05, np.array([[3.0, 0.0]]))
        layer.update(3.0, np.array([[3.0, 0.0]]))
        self.assertGreater(len(layer.points(persistent_only=True)), 0)
        layer.update(10.0, np.zeros((0, 2)))
        self.assertGreater(len(layer.points()), 0)          # persistent: still remembered
        moving = DynamicLayer(grid, info)
        moving.update(0.0, np.array([[3.0, 0.0]]))
        moving.update(5.0, np.zeros((0, 2)))
        self.assertEqual(len(moving.points()), 0)

    def test_first_conflict(self):
        path = np.column_stack([np.linspace(0, 5, 101), np.zeros(101)])
        self.assertIsNone(first_conflict(path, 0, np.array([[2.0, 3.0]]), 0.65))
        self.assertIsNotNone(first_conflict(path, 0, np.array([[2.0, 0.2]]), 0.65))

    def test_scan_points(self):
        scan = Scan(np.array([0.0]), np.array([2.0]))
        pts = scan_points_map(scan, Pose(1.0, 1.0, 0.0))
        self.assertAlmostEqual(pts[0, 0], 1.0 + 0.30 + 2.0)


class MissionTests(unittest.TestCase):
    def make(self):
        grid, info = room_map()
        return MissionController(grid, info)

    def test_unknown_place_rejected(self):
        mc = self.make()
        self.assertFalse(mc.submit(dict(id="a", destination="Moon", priority=1), 0.0))
        self.assertEqual(mc.events[-1][1], "REJECTED")

    def test_access_denied(self):
        mc = self.make()
        self.assertFalse(mc.submit(dict(id="a", destination="Operating_Theatre", priority=1,
                                        authorization=1), 0.0))
        self.assertEqual(mc.metrics["a"]["status"], "ACCESS_DENIED")
        self.assertTrue(mc.submit(dict(id="b", destination="Operating_Theatre", priority=1,
                                       authorization=3), 0.0))

    def test_duplicate_id(self):
        mc = self.make()
        self.assertTrue(mc.submit(dict(id="a", destination="Pharmacy", priority=1), 0.0))
        self.assertFalse(mc.submit(dict(id="a", destination="Ward", priority=1), 0.0))

    def test_preemption_resumes(self):
        mc = self.make()
        mc.submit(dict(id="low", destination="Pharmacy", priority=1), 0.0)
        mc.step(0.0, Pose(0, 0, 0), None)
        self.assertEqual(mc.active.task_id, "low")
        mc.submit(dict(id="high", destination="Ward", priority=5), 1.0)
        self.assertEqual(mc.metrics["low"]["status"], "PREEMPTED")
        mc.step(1.05, Pose(0, 0, 0), None)
        self.assertEqual(mc.active.task_id, "high")
        self.assertEqual([t.task_id for t in mc.queue.snapshot()], ["low"])

    def test_resumed_task_excludes_paused_time_from_timeout(self):
        grid, info = room_map()
        mc = MissionController(grid, info, task_timeout_s=10.0)
        mc.submit(dict(id="low", destination="Pharmacy", priority=1), 0.0)
        mc.step(0.0, Pose(0, 0, 0), None)
        mc.submit(dict(id="high", destination="Ward", priority=5), 2.0)
        mc.step(2.0, Pose(0, 0, 0), None)
        self.assertEqual(mc.active.task_id, "high")
        # Simulate the high-priority task finishing 25 s later (> 10 s timeout)
        mc.active = None
        mc.state = "idle"
        mc.step(27.0, Pose(0, 0, 0), None)
        self.assertEqual(mc.active.task_id, "low")
        self.assertNotIn("low", mc.failed)
        self.assertAlmostEqual(mc.metrics["low"]["t_start"], 25.0, places=2)

    def test_resubmit_preserves_existing_metrics(self):
        mc = self.make()
        self.assertTrue(mc.submit(dict(id="low", destination="Pharmacy", priority=1), 0.0))
        mc.step(0.0, Pose(0.0, 0.0, 0.0), None)
        mc.step(1.0, Pose(1.5, 0.0, 0.0), None)
        self.assertAlmostEqual(mc.metrics["low"]["distance_m"], 1.5, places=6)

        interrupted = mc.active
        mc.metrics["low"]["preemptions"] += 1
        mc.metrics["low"]["status"] = "PREEMPTED"
        mc.active, mc.nav, mc.state = None, None, "idle"
        mc.known_ids.discard(interrupted.task_id)

        self.assertTrue(mc.submit(interrupted, 5.0))
        self.assertEqual(mc.metrics["low"]["status"], "QUEUED")
        self.assertEqual(mc.metrics["low"]["preemptions"], 1)
        self.assertAlmostEqual(mc.metrics["low"]["distance_m"], 1.5, places=6)
        self.assertAlmostEqual(mc.metrics["low"]["t_submit"], 0.0, places=2)


def _clear_scan(stamp=0.0, front_range=float("inf"), n=180):
    angles = np.linspace(-2.0, 2.0, n)
    ranges = np.full(n, float("inf"), dtype=float)
    if math.isfinite(front_range):
        ranges[np.abs(angles) <= 0.3] = front_range
    return Scan(angles, ranges, range_min=0.12, range_max=10.0, stamp=stamp)


def _hospital_floor_map():
    """28 x 18 m free floor spanning all PLACES and RESTRICTED_ZONES."""
    info = GridInfo(0.10, -2.0, -9.0, 280, 180)
    grid = np.zeros((180, 280), dtype=np.int8)
    grid[0, :] = grid[-1, :] = 100
    grid[:, 0] = grid[:, -1] = 100
    return grid, info


class SafetyRegressionTests(unittest.TestCase):
    def make_controller(self):
        grid, info = room_map()
        return MissionController(grid, info)

    def test_motion_spec_matches_bemo_dimensions(self):
        self.assertAlmostEqual(ROBOT.wheel_radius, 0.110)
        self.assertAlmostEqual(ROBOT.wheel_separation, 0.530)
        self.assertAlmostEqual(ROBOT.footprint_radius, 0.310)
        self.assertAlmostEqual(ROBOT.max_linear_velocity, 1.10)
        self.assertAlmostEqual(ROBOT.min_linear_velocity, -0.30)
        self.assertAlmostEqual(ROBOT.max_angular_velocity, 1.80)

    def test_scan_from_msg_uses_header_stamp_and_zero_fallback(self):
        def make_msg(sec, nanosec):
            return SimpleNamespace(
                header=SimpleNamespace(stamp=SimpleNamespace(sec=sec, nanosec=nanosec)),
                angle_min=-1.0, angle_increment=0.1, range_min=0.12, range_max=10.0,
                ranges=[2.0] * 21,
            )

        stamped = scan_from_msg(make_msg(10, 500_000_000))
        self.assertAlmostEqual(stamped.stamp, 10.5)
        self.assertTrue(scan_is_valid(stamped, now=10.8, max_age_s=0.6))
        self.assertFalse(scan_is_valid(stamped, now=12.0, max_age_s=0.6))

        zero = scan_from_msg(make_msg(0, 0))
        self.assertIsNone(zero.stamp)
        self.assertTrue(scan_is_valid(zero, now=12.0, max_age_s=0.6))

    def test_no_route_ghost_wall_flush_runs_once_per_episode(self):
        grid, info = room_map()
        grid[:, 36:40] = 100  # permanent wall across room so route to Pharmacy is blocked
        mc = MissionController(grid, info)
        mc.submit(dict(id="t1", destination="Pharmacy", priority=1), 0.0)
        pose = Pose(0.0, 0.0, 0.0)

        mc.step(0.0, pose, _clear_scan(stamp=0.0))
        self.assertEqual(mc.no_route_since, 0.0)
        # Put a persistent cell behind the robot so ray-clearing and TTL leave it untouched.
        mc.layer.cells[(-5, 0)] = [0.0, 10.0]

        mc.step(8.0, pose, _clear_scan(stamp=8.0))
        self.assertIn((-5, 0), mc.layer.cells)  # waited < 10 s: not flushed yet

        mc.step(10.0, pose, _clear_scan(stamp=10.0))
        self.assertEqual(len(mc.layer.cells), 0)  # waited == 10 s: flushed once

        # Re-inserted real obstacle must survive subsequent replan ticks in the same episode.
        mc.layer.cells[(-5, 0)] = [10.0, 13.0]
        mc.step(12.0, pose, _clear_scan(stamp=12.0))
        self.assertIn((-5, 0), mc.layer.cells)
        mc.step(14.0, pose, _clear_scan(stamp=14.0))
        self.assertIn((-5, 0), mc.layer.cells)

        # Once a route succeeds, the flush flag resets for any future episode.
        mc.grid[:, 36:40] = 0
        mc.step(16.0, pose, _clear_scan(stamp=16.0))
        self.assertIsNone(mc.no_route_since)
        self.assertFalse(mc._no_route_flushed)

    def test_scan_validation_rejects_missing_stale_nan_zero_accepts_posinf(self):
        angles = np.linspace(-2.0, 2.0, 20)
        self.assertFalse(scan_is_valid(None, now=1.0))
        self.assertFalse(scan_is_valid(Scan(np.array([]), np.array([])), now=1.0))
        self.assertFalse(scan_is_valid(Scan(angles, np.full(20, np.nan), stamp=1.0), now=1.0))
        self.assertFalse(scan_is_valid(Scan(angles, np.zeros(20), stamp=1.0), now=1.0))
        self.assertFalse(scan_is_valid(Scan(angles, np.full(20, -np.inf), stamp=1.0), now=1.0))
        self.assertFalse(scan_is_valid(Scan(angles, np.full(20, 2.0), stamp=0.0), now=1.0, max_age_s=0.6))
        self.assertTrue(scan_is_valid(Scan(angles, np.full(20, np.inf), stamp=1.0), now=1.2, max_age_s=0.6))
        self.assertTrue(scan_is_valid(Scan(angles, np.full(20, 2.5), stamp=1.0), now=1.2, max_age_s=0.6))

    def test_controller_halts_on_missing_or_stale_scan(self):
        mc = self.make_controller()
        mc.submit(dict(id="t1", destination="Pharmacy", priority=1), 0.0)
        v0, w0 = mc.step(0.0, Pose(0.0, 0.0, 0.0), None)
        self.assertEqual((v0, w0), (0.0, 0.0))
        stale = _clear_scan(stamp=0.0, front_range=5.0)
        v1, w1 = mc.step(2.0, Pose(0.0, 0.0, 0.0), stale)
        self.assertEqual((v1, w1), (0.0, 0.0))
        self.assertEqual(mc.events[-1][1], "SCAN_INVALID")

    def test_recovery_never_reverses_without_fresh_clear_rear_scan(self):
        mc = self.make_controller()
        mc.submit(dict(id="t1", destination="Pharmacy", priority=1), 0.0)
        mc._start_next()
        mc.state = "recover"
        mc.recover_until = 5.0
        front = _clear_scan(stamp=1.0, front_range=5.0)

        # Missing rear scan -> must not reverse
        v, w = mc.step(1.0, Pose(3.0, 0.0, 0.0), front, rear_scan=None)
        self.assertEqual((v, w), (0.0, 0.0))
        self.assertEqual(mc.state, "idle")

        # Stale rear scan -> must not reverse
        mc.state = "recover"
        mc.recover_until = 5.0
        stale_rear = _clear_scan(stamp=0.0, front_range=5.0)
        v, w = mc.step(2.0, Pose(3.0, 0.0, 0.0), _clear_scan(stamp=2.0, front_range=5.0), rear_scan=stale_rear)
        self.assertEqual((v, w), (0.0, 0.0))
        self.assertEqual(mc.state, "idle")

        # Fresh clear rear scan -> reverses safely
        mc.state = "recover"
        mc.recover_until = 5.0
        clear_rear = _clear_scan(stamp=3.0, front_range=5.0)
        v, w = mc.step(3.0, Pose(3.0, 0.0, 0.0), _clear_scan(stamp=3.0, front_range=5.0), rear_scan=clear_rear)
        self.assertLess(v, 0.0)
        self.assertEqual(mc.state, "recover")

    def test_recovery_stops_immediately_when_rear_obstacle_appears(self):
        mc = self.make_controller()
        mc.submit(dict(id="t1", destination="Pharmacy", priority=1), 0.0)
        mc._start_next()
        mc.state = "recover"
        mc.recover_until = 5.0
        v0, _ = mc.step(1.0, Pose(3.0, 0.0, 0.0), _clear_scan(stamp=1.0), rear_scan=_clear_scan(stamp=1.0))
        self.assertLess(v0, 0.0)
        blocked_rear = _clear_scan(stamp=1.05, front_range=0.35)
        v1, w1 = mc.step(1.05, Pose(3.0, 0.0, 0.0), _clear_scan(stamp=1.05), rear_scan=blocked_rear)
        self.assertEqual((v1, w1), (0.0, 0.0))
        self.assertEqual(mc.state, "idle")
        self.assertTrue(any(ev[1] == "RECOVER_STOPPED" for ev in mc.events))

    def test_personal_space_holds_still_past_two_seconds_when_blocked(self):
        mc = self.make_controller()
        mc.submit(dict(id="t1", destination="Pharmacy", priority=1), 0.0)
        mc._start_next()
        # Boxed in by the wall behind (x=-1.0) and a live threat oscillating at 0.48..0.58 m (< 0.62 GUARD_RADIUS)
        pose = Pose(-0.50, 0.0, 0.0)
        for step_idx in range(60):  # 3.0 seconds > old 2.0 s unconditional handback
            t = step_idx * 0.05
            front_scan = _clear_scan(stamp=t, front_range=0.18 + (step_idx % 2) * 0.10)
            rear_scan = _clear_scan(stamp=t, front_range=0.20)
            v, w = mc.step(t, pose, front_scan, rear_scan=rear_scan)
            self.assertEqual((v, w), (0.0, 0.0))

    def test_planner_never_drops_live_obstacles_after_pauses_or_wait(self):
        mc = self.make_controller()
        mc.submit(dict(id="urgent", destination="Pharmacy", priority=5), 0.0)
        mc._start_next()
        mc.pose = Pose(0.0, 0.0, 0.0)
        # Put a persistent obstacle sealing a wall across the room so no route exists around it
        for k in range(30):
            pts = np.column_stack([np.full(55, 0.8), np.linspace(-2.8, 2.8, 55)])
            mc.layer.update(k * 0.1, pts)
        mc._m(mc.active)["pauses"] = 5
        mc.no_route_since = -20.0
        res = mc._plan("test_no_bypass")
        self.assertFalse(res["ok"])
        self.assertFalse(any("live obstacles ignored" in ev[3] for ev in mc.events))

    def test_dynamic_layer_ray_clearing_clears_dynamic_preserves_walls(self):
        grid, info = room_map()
        layer = DynamicLayer(grid, info)
        pose = Pose(0.0, 0.0, 0.0)
        # Add a dynamic cell at (2.0, 0.0)
        hit_scan = _clear_scan(stamp=0.0, front_range=1.70)  # laser at 0.30 -> hit at x=2.0
        layer.update_from_scan(0.0, pose, hit_scan)
        self.assertGreater(len(layer.points()), 0)
        # Re-calling with same timestamp must not re-add or clear
        layer.update_from_scan(0.05, pose, hit_scan)
        # Now send two fresh open-space (+inf) scans beyond x=2.0
        layer.update_from_scan(0.20, pose, _clear_scan(stamp=0.20))
        layer.update_from_scan(0.40, pose, _clear_scan(stamp=0.40))
        self.assertEqual(len(layer.points()), 0)
        # Static walls in layer.dist must remain completely intact
        self.assertAlmostEqual(float(layer.dist[0, 50]), 0.0)

    def test_exit_exempt_zones_do_not_grant_other_restricted_rooms(self):
        grid, info = _hospital_floor_map()
        mc = MissionController(grid, info, algorithm="astar")
        mc.pose = Pose(17.5, 2.6, 0.0)  # Inside Operating_Theatre (level 3)
        task_l1 = mc.queue.peek()
        from robot_workshop.task_queue import DeliveryTask
        t_low = DeliveryTask("low-exit", "Ward", priority=1, authorization=1)
        exempt = mc._exit_exempt_zones(t_low)
        self.assertEqual(exempt, ("Operating_Theatre",))

        # Planning from inside Operating_Theatre to Ward must succeed using room-specific exemption
        res_out = plan_route(grid, info, (17.5, 2.6), (2.5, 2.8), 0.40,
                             authorization=1, exempt_zones=exempt, algorithm="astar")
        self.assertTrue(res_out["ok"])
        # Crucially, Operating_Theatre exemption MUST NOT let that level-1 route enter ICU!
        icu = next(z for z in RESTRICTED_ZONES if z.name == "ICU")
        res_icu = plan_route(grid, info, (17.5, 2.6), (19.5, -2.8), 0.40,
                             authorization=1, exempt_zones=exempt, algorithm="astar")
        self.assertFalse(res_icu["ok"])
        for x, y in res_out["path_xy"]:
            self.assertFalse(icu.contains(x, y))

        # Once outside Operating_Theatre, no exemptions apply
        mc.pose = Pose(0.0, 0.0, 0.0)
        self.assertEqual(mc._exit_exempt_zones(t_low), ())


if __name__ == "__main__":
    unittest.main()
