"""Routes must never pass through a mapped wall, and the wall guard must hold the robot off it."""
import numpy as np

from robot_workshop.grid_tools import GridInfo
from robot_workshop.hospital_nav_core import fast_inflate, nearest_free, plan_route
from robot_workshop.motion import Pose
from robot_workshop.scenario_core import MissionController
from robot_workshop.swarm_core import SwarmFleet


def walled_rooms(door=False):
    """6 x 6 m, thin wall at x = 3 m, optionally with a 1.6 m door."""
    grid = np.zeros((120, 120), dtype=np.int8)
    grid[:, 60:62] = 100
    if door:
        grid[44:76, 60:62] = 0
    return grid, GridInfo(0.05, 0.0, 0.0, 120, 120)


def test_snap_never_crosses_a_wall():
    grid, _ = walled_rooms()
    walls = grid >= 65
    blocked = fast_inflate(walls, 8)
    blocked[:, :60] = True                      # a crowd fills the robot's side
    assert nearest_free(blocked, (60, 50), 30)[1] > 61          # old behaviour: far side
    assert nearest_free(blocked, (60, 50), 30, walls) is None


def test_closed_wall_has_no_route_and_door_does():
    for door in (False, True):
        grid, info = walled_rooms(door)
        res = plan_route(grid, info, (1.5, 1.0), (4.5, 5.0), 0.40)
        assert res["ok"] is door


def test_guard_stops_driving_into_wall_but_allows_turning():
    grid, info = walled_rooms()
    mc = MissionController(grid, info)
    near = Pose(2.62, 3.0, 0.0)                 # 0.38 m from the wall, facing it
    assert mc.wall_guard(near, 0.35, 0.2) == (0.0, 0.2)
    assert mc.wall_guard(near, -0.2, 0.0) == (-0.2, 0.0)        # backing away is fine
    assert mc.wall_guard(Pose(1.0, 3.0, 0.0), 0.35, 0.0) == (0.35, 0.0)


def test_fleet_keeps_the_cautious_turn_gain():
    grid, info = walled_rooms(door=True)
    fleet = SwarmFleet(grid=grid, info=info)
    assert all(c.turn_gain == 1.5 for c in fleet.controllers.values())


def test_snap_at_the_map_edge():
    walls = np.zeros((5, 5), dtype=bool)
    walls[4, 1] = True                          # wall on the edge, reachable from outside the map
    assert nearest_free(np.ones((5, 5), dtype=bool), (4, 2), 30, walls) is None
