"""Unit and C++17-vs-Python parity tests for Environment Mapping & Correlative Scan-Matching SLAM."""

from __future__ import annotations

import math

import numpy as np
import pytest

from robot_workshop.py_slam import CSlamBridge, PySlam, SlamConfig, find_c_slam_library


def _box_room_scan(pose_x: float, pose_y: float, pose_theta: float, n_rays: int = 180, laser_x: float = 0.30):
    """Exact raycast inside a 6x6 m square room [0, 6] x [0, 6]."""
    angles = np.linspace(-math.pi, math.pi, n_rays, endpoint=False, dtype=np.float32)
    lx = pose_x + laser_x * math.cos(pose_theta)
    ly = pose_y + laser_x * math.sin(pose_theta)
    ranges = np.empty(n_rays, dtype=np.float32)
    for i, a_rel in enumerate(angles):
        a = pose_theta + float(a_rel)
        dx, dy = math.cos(a), math.sin(a)
        ts = []
        if abs(dx) > 1e-6:
            for wx in (0.0, 6.0):
                t = (wx - lx) / dx
                if t > 0.0:
                    ts.append(t)
        if abs(dy) > 1e-6:
            for wy in (0.0, 6.0):
                t = (wy - ly) / dy
                if t > 0.0:
                    ts.append(t)
        ranges[i] = min(ts) if ts else 8.0
    return angles, ranges


def test_py_slam_mapping_and_drift_correction():
    cfg = SlamConfig(width=140, height=140, resolution=0.05, origin_x=-0.525, origin_y=-0.525)
    slam = PySlam(cfg)

    # First scan seeds the room map at true pose (2.5, 2.5, 0.0)
    a0, r0 = _box_room_scan(2.5, 2.5, 0.0)
    slam.step(2.5, 2.5, 0.0, a0, r0, do_match=False)

    # Second scan taken at true pose (3.0, 2.5, 0.0), but odometry prediction is drifted by (12 cm, -10 cm, 0.06 rad)
    a1, r1 = _box_room_scan(3.0, 2.5, 0.0)
    res = slam.step(3.12, 2.40, 0.06, a1, r1, do_match=True)

    err_before = math.hypot(3.12 - 3.0, 2.40 - 2.5)
    err_after = math.hypot(res.x - 3.0, res.y - 2.5)
    assert err_after < err_before * 0.5, f"SLAM did not reduce drift: before={err_before:.3f}, after={err_after:.3f}"

    occ = slam.export_occupancy()
    met = PySlam.compute_metrics(occ, cfg.resolution, cfg.occupied_threshold)
    assert met.known_cells > 5000
    assert met.occupied_cells > 200
    assert met.explored_area_m2 > 15.0


def test_py_slam_despeckle_and_inflate():
    bin_map = np.zeros((20, 20), dtype=np.uint8)
    bin_map[2, 2] = 1  # isolated speckle
    bin_map[10, 10:14] = 1  # wall segment
    desp = PySlam.despeckle(bin_map, min_neighbors=1)
    assert desp[2, 2] == 0
    assert desp[10, 11] == 1

    infl = PySlam.inflate(desp, radius_cells=2)
    assert infl[12, 11] == 1
    assert infl[8, 11] == 1
    assert infl[2, 2] == 0


def test_c_slam_parity_with_python():
    """Verify numerical parity between C++17 (extern "C" ctypes bridge) and Python SLAM."""
    lib = find_c_slam_library()
    if lib is None:
        pytest.skip("Compiled C++17 SLAM library not built yet (run colcon build --packages-select bemo_control)")

    cfg = SlamConfig(width=140, height=140, resolution=0.05, origin_x=-0.525, origin_y=-0.525)
    py_s = PySlam(cfg)
    c_s = CSlamBridge(cfg, lib_path=lib)

    poses_true = [(2.5, 2.5, 0.0), (2.8, 2.5, 0.05), (3.1, 2.6, 0.10)]
    preds = [(2.5, 2.5, 0.0), (2.88, 2.44, 0.09), (3.16, 2.55, 0.14)]

    for idx, (pt, pr) in enumerate(zip(poses_true, preds)):
        ang, rng = _box_room_scan(*pt)
        r_py = py_s.step(*pr, ang, rng, do_match=(idx > 0))
        r_c = c_s.step(*pr, ang, rng, do_match=(idx > 0))
        assert math.hypot(r_py.x - r_c.x, r_py.y - r_c.y) < 0.06
        assert abs(r_py.theta - r_c.theta) < 0.04

    occ_py = py_s.export_occupancy()
    occ_c = c_s.export_occupancy()
    agree = float(np.mean(occ_py == occ_c))
    assert agree > 0.98, f"C++17 and Python occupancy grids diverged: {agree*100:.2f}% agreement"

    bin_py = PySlam.to_binary(occ_py, 65, True)
    bin_c = c_s.to_binary(occ_py, 65, True)
    assert np.array_equal(bin_py, bin_c)

    desp_py = PySlam.despeckle(bin_py, 2)
    desp_c = c_s.despeckle(bin_py, 2)
    assert np.array_equal(desp_py, desp_c)

    infl_py = PySlam.inflate(desp_py, 3)
    infl_c = c_s.inflate(desp_py, 3)
    assert np.array_equal(infl_py, infl_c)

    c_s.close()
