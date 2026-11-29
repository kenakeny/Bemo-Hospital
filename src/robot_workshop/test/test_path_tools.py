import unittest

import numpy as np

from robot_workshop.astar import search
from robot_workshop.path_tools import (line_is_free, resample, search8,
                                       shorten_path)


def wall_grid():
    g = np.zeros((20, 20), dtype=bool)
    g[5:15, 10] = True          # a wall with free space above and below
    return g


class TestPathTools(unittest.TestCase):
    def test_diagonal_is_shorter_than_manhattan_steps(self):
        free = np.zeros((10, 10), dtype=bool)
        path8, _ = search8(free, (0, 0), (9, 9))
        path4, _ = search(free, (0, 0), (9, 9))
        self.assertEqual(len(path8), 10)
        self.assertEqual(len(path4), 19)

    def test_no_corner_cutting(self):
        g = np.zeros((3, 3), dtype=bool)
        g[0, 1] = g[1, 0] = True    # (0,0) is closed in except diagonally
        path, _ = search8(g, (0, 0), (2, 2)) if not g[0, 0] else ([], 0)
        self.assertEqual(path, [])

    def test_route_goes_around_wall(self):
        g = wall_grid()
        path, _ = search8(g, (10, 2), (10, 18))
        self.assertTrue(path)
        self.assertTrue(all(not g[c] for c in path))

    def test_shorten_keeps_endpoints_and_stays_free(self):
        g = wall_grid()
        path, _ = search8(g, (10, 2), (10, 18))
        short = shorten_path(g, path)
        self.assertEqual(short[0], path[0])
        self.assertEqual(short[-1], path[-1])
        self.assertLess(len(short), len(path))
        for a, b in zip(short, short[1:]):
            self.assertTrue(line_is_free(g, a, b))

    def test_line_blocked_by_wall(self):
        self.assertFalse(line_is_free(wall_grid(), (10, 2), (10, 18)))

    def test_resample_spacing(self):
        pts = resample(np.array([[0.0, 0.0], [1.0, 0.0], [1.0, 1.0]]), 0.05)
        steps = np.hypot(*np.diff(pts, axis=0).T)
        self.assertLessEqual(steps.max(), 0.05 + 1e-9)
        self.assertTrue(np.allclose(pts[-1], [1.0, 1.0]))


if __name__ == "__main__":
    unittest.main()
