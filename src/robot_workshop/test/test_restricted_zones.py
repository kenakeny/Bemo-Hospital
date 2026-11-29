import unittest

import numpy as np

from robot_workshop.grid_tools import GridInfo, world_to_grid
from robot_workshop.hospital_nav_core import plan_route
from robot_workshop.restricted_zones import (access_denial,
                                             apply_restricted_zones,
                                             has_access,
                                             zones_containing)


class TestRestrictedZones(unittest.TestCase):
    def setUp(self):
        self.info = GridInfo(0.5, -5.0, -5.0, 90, 60)
        self.clear = np.zeros((self.info.height, self.info.width), dtype=bool)

    def blocked_at(self, grid, x, y):
        row, col = world_to_grid(x, y, self.info)
        return bool(grid[row, col])

    def test_zero_is_unrestricted_override(self):
        self.assertTrue(has_access(0, 999))
        result = apply_restricted_zones(self.clear, self.info, 0)
        self.assertFalse(self.blocked_at(result, 19.5, -2.8))
        self.assertFalse(self.blocked_at(result, 17.5, 2.6))

    def test_clearance_progresses_naturally(self):
        level_one = apply_restricted_zones(self.clear, self.info, 1)
        self.assertTrue(self.blocked_at(level_one, 19.5, -2.8))
        self.assertTrue(self.blocked_at(level_one, 17.5, 2.6))

        level_two = apply_restricted_zones(self.clear, self.info, 2)
        self.assertFalse(self.blocked_at(level_two, 19.5, -2.8))
        self.assertTrue(self.blocked_at(level_two, 17.5, 2.6))

        level_three = apply_restricted_zones(self.clear, self.info, 3)
        self.assertFalse(self.blocked_at(level_three, 19.5, -2.8))
        self.assertFalse(self.blocked_at(level_three, 17.5, 2.6))

    def test_direct_destination_denial(self):
        self.assertIn("requires authorization 2", access_denial("ICU", 1))
        self.assertIsNone(access_denial("ICU", 2))
        self.assertIn("requires authorization 3",
                      access_denial("Operating Theatre", 2))
        self.assertIsNone(access_denial("Operating_Theatre", 3))

    def test_overlay_does_not_mutate_slam_grid(self):
        apply_restricted_zones(self.clear, self.info, 1)
        self.assertFalse(self.clear.any())

    def test_zones_containing(self):
        self.assertEqual(zones_containing(19.5, -2.8), frozenset({"ICU"}))
        self.assertEqual(zones_containing(17.5, 2.6),
                         frozenset({"Operating_Theatre"}))
        self.assertEqual(zones_containing(0.0, 0.0), frozenset())
        self.assertEqual(zones_containing(13.5, -2.8), frozenset())
        self.assertEqual(zones_containing(16.4, -2.8, margin=0.0), frozenset())
        self.assertEqual(zones_containing(16.4, -2.8, margin=0.3),
                         frozenset({"ICU"}))

    def test_room_specific_exemptions_do_not_grant_global_clearance(self):
        exempt_ot = apply_restricted_zones(
            self.clear, self.info, 1, exempt_zones=("Operating_Theatre",)
        )
        self.assertFalse(self.blocked_at(exempt_ot, 17.5, 2.6))
        self.assertTrue(self.blocked_at(exempt_ot, 19.5, -2.8))

        exempt_icu = apply_restricted_zones(
            self.clear, self.info, 1, exempt_zones=("ICU",)
        )
        self.assertFalse(self.blocked_at(exempt_icu, 19.5, -2.8))
        self.assertTrue(self.blocked_at(exempt_icu, 17.5, 2.6))

        level_two = apply_restricted_zones(
            self.clear, self.info, 2, exempt_zones=()
        )
        self.assertFalse(self.blocked_at(level_two, 19.5, -2.8))
        self.assertTrue(self.blocked_at(level_two, 17.5, 2.6))

        exempt_ot_spaced = apply_restricted_zones(
            self.clear, self.info, 1, exempt_zones=("operating theatre",)
        )
        self.assertFalse(self.blocked_at(exempt_ot_spaced, 17.5, 2.6))
        self.assertTrue(self.blocked_at(exempt_ot_spaced, 19.5, -2.8))

    def test_plan_route_exempt_zones_and_cache_isolation(self):
        slam_grid = np.zeros((self.info.height, self.info.width), dtype=np.int8)
        blocked_res = plan_route(
            slam_grid, self.info, (0.0, 0.0), (17.5, 2.6),
            radius_m=0.25, goal_reach_m=0.2, authorization=1,
        )
        self.assertFalse(blocked_res["ok"])

        exempt_res = plan_route(
            slam_grid, self.info, (0.0, 0.0), (17.5, 2.6),
            radius_m=0.25, goal_reach_m=0.2, authorization=1,
            exempt_zones=("Operating Theatre",),
        )
        self.assertTrue(exempt_res["ok"])
        self.assertFalse(self.blocked_at(exempt_res["blocked"], 17.5, 2.6))
        self.assertTrue(self.blocked_at(exempt_res["blocked"], 19.5, -2.8))

        # Re-planning without exemptions on the same grid must not reuse the exempted cache.
        reblocked_res = plan_route(
            slam_grid, self.info, (0.0, 0.0), (17.5, 2.6),
            radius_m=0.25, goal_reach_m=0.2, authorization=1,
            exempt_zones=(),
        )
        self.assertFalse(reblocked_res["ok"])


if __name__ == "__main__":
    unittest.main()
