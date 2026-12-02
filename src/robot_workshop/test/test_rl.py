"""Unit tests for BEMO Phase 3 RL policy inference, observation builder, and Navigator wiring."""

from __future__ import annotations

import math

import numpy as np
import pytest

from robot_workshop.hospital_nav_core import Navigator
from robot_workshop.motion import Pose
from robot_workshop.rl_policy import (
    NUM_DDQN_ACTIONS,
    OBS_DIM,
    RLPolicyController,
    build_observation,
    ddqn_action_to_vw,
    ppo_action_to_vw,
)
from robot_workshop.scenario_core import Scan


def _dummy_scan(val: float = 2.0) -> Scan:
    angles = np.linspace(-2.0, 2.0, 60, dtype=np.float32)
    ranges = np.full(60, val, dtype=np.float32)
    return Scan(angles, ranges, stamp=0.0)


def _save_dummy_npz(path, out_dim: int, seed: int = 0) -> None:
    rng = np.random.default_rng(seed)
    np.savez(
        path,
        w0=rng.normal(0.0, 0.1, (128, OBS_DIM)).astype(np.float32),
        b0=np.zeros(128, dtype=np.float32),
        w1=rng.normal(0.0, 0.1, (128, 128)).astype(np.float32),
        b1=np.zeros(128, dtype=np.float32),
        w2=rng.normal(0.0, 0.1, (out_dim, 128)).astype(np.float32),
        b2=np.zeros(out_dim, dtype=np.float32),
    )


def test_observation_shape_and_bounds():
    obs = build_observation(Pose(0.0, 0.0, 0.0), (1.0, 0.0), _dummy_scan(2.0), _dummy_scan(1.0), prev_v=0.2, max_speed=0.4)
    assert obs.shape == (OBS_DIM,)
    assert obs.dtype == np.float32
    assert np.all(np.isfinite(obs))
    assert np.allclose(obs[:12], 0.5, atol=1e-4)
    assert np.allclose(obs[12:14], 0.25, atol=1e-4)
    assert math.isclose(float(obs[14]), 0.5, abs_tol=1e-4)
    assert math.isclose(float(obs[15]), 0.0, abs_tol=1e-4)
    assert math.isclose(float(obs[16]), 1.0, abs_tol=1e-4)
    assert math.isclose(float(obs[17]), 0.5, abs_tol=1e-4)


def test_action_mappings_respect_rear_gate():
    v_pl, w_pl = ddqn_action_to_vw(5, speed=0.4, rear_ok=True)
    v_pr, w_pr = ddqn_action_to_vw(6, speed=0.4, rear_ok=False)
    assert v_pl == 0.0 and w_pl > 0.0
    assert v_pr == 0.0 and w_pr < 0.0

    # Action 7 is safe reverse, gated by rear_ok
    v_rev_ok, w_rev_ok = ddqn_action_to_vw(7, speed=0.4, rear_ok=True)
    v_rev_blk, w_rev_blk = ddqn_action_to_vw(7, speed=0.4, rear_ok=False)
    assert v_rev_ok < 0.0 and w_rev_ok == 0.0
    assert v_rev_blk == 0.0 and w_rev_blk == 0.0

    pv_ok, pw_ok = ppo_action_to_vw(np.array([-5.0, 0.5]), speed=0.4, rear_ok=True)
    pv_blk, _ = ppo_action_to_vw(np.array([-5.0, 0.5]), speed=0.4, rear_ok=False)
    assert pv_ok < 0.0 and -1.5 <= pw_ok <= 1.5
    assert pv_blk == 0.0


def test_ddqn_7action_baseline_backwards_compat(tmp_path):
    weights = tmp_path / "legacy_7act.npz"
    _save_dummy_npz(weights, out_dim=7)
    ctl = RLPolicyController("ddqn", speed=0.35, model_path=str(weights))
    v, w = ctl(Pose(0.0, 0.0, 0.0), (1.0, 0.0), _dummy_scan(2.0), _dummy_scan(2.0), rear_ok=True)
    assert np.isfinite(v) and np.isfinite(w)


def _add_tools_to_syspath(monkeypatch) -> None:
    from pathlib import Path

    tools_dir = Path(__file__).resolve().parents[3] / "tools"
    if not tools_dir.is_dir():
        pytest.skip(f"tools/ directory not present at {tools_dir}")
    monkeypatch.syspath_prepend(str(tools_dir))


def test_rl_env_timeout_is_truncated_not_terminated(monkeypatch):
    _add_tools_to_syspath(monkeypatch)
    from rl_env import HospitalRLEnv

    env = HospitalRLEnv(max_steps=3, seed=7)
    env.reset(scenario_mode="static")
    for _ in range(3):
        _, _, done, info = env.step(0.0, 0.0)
    assert done is True
    assert info["outcome"] == "timeout"
    assert info["truncated"] is True
    assert info["terminated"] is False


def test_rl_env_explicit_lidar_noise_not_overridden(monkeypatch):
    _add_tools_to_syspath(monkeypatch)
    from rl_env import HospitalRLEnv

    env_clean = HospitalRLEnv(lidar_noise_std=0.0, seed=7)
    for _ in range(3):
        env_clean.reset(scenario_mode="static")
        assert env_clean.lidar_noise_std == 0.0

    env_default = HospitalRLEnv(seed=7)
    env_default.reset(scenario_mode="static")
    assert 0.005 <= env_default.lidar_noise_std <= 0.04


def test_env_model_override_nonexistent_raises(monkeypatch):
    monkeypatch.setenv("BEMO_DDQN_MODEL", "/nonexistent/path/to/missing_ddqn.npz")
    with pytest.raises(FileNotFoundError):
        RLPolicyController("ddqn", speed=0.35)


def test_gazebo_benchmark_single_eval_outcomes_and_timing(monkeypatch, tmp_path):
    _add_tools_to_syspath(monkeypatch)
    import csv
    import gazebo_benchmark as gb

    # 1) Queued tasks must NOT trigger all_terminal / PASS after 1st task finishes
    p1 = tmp_path / "partial.csv"
    with open(p1, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["task", "status", "t_submit", "t_end", "distance_m"])
        w.writeheader()
        w.writerow({"task": "S1", "status": "COMPLETED", "t_submit": "10.0", "t_end": "55.0", "distance_m": "15.0"})
        w.writerow({"task": "S2", "status": "ACTIVE", "t_submit": "10.0", "t_end": "", "distance_m": "3.0"})
        w.writerow({"task": "S3", "status": "QUEUED", "t_submit": "10.0", "t_end": "", "distance_m": "0.0"})
    m1 = gb._read_single_metrics(p1, scenario="static")
    assert m1["all_terminal"] is False
    assert m1["passed"] is False

    # 2) Failed static task must FAIL (never false PASS)
    p2 = tmp_path / "failed_static.csv"
    with open(p2, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["task", "status", "t_submit", "t_end", "distance_m"])
        w.writeheader()
        w.writerow({"task": "S1", "status": "COMPLETED", "t_submit": "10.0", "t_end": "55.0", "distance_m": "15.0"})
        w.writerow({"task": "S2", "status": "FAILED", "t_submit": "10.0", "t_end": "90.0", "distance_m": "8.0"})
        w.writerow({"task": "S3", "status": "COMPLETED", "t_submit": "10.0", "t_end": "140.0", "distance_m": "14.0"})
    m2 = gb._read_single_metrics(p2, scenario="static")
    assert m2["all_terminal"] is True
    assert m2["passed"] is False
    assert m2["sim_s"] == 130.0
    assert m2["distance_m"] == 37.0

    # 3) Emergency scenario passes when R1, R2, U1 are COMPLETED and X1 is ACCESS_DENIED
    p3 = tmp_path / "emergency_pass.csv"
    with open(p3, "w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=["task", "status", "t_submit", "t_end", "distance_m"])
        w.writeheader()
        w.writerow({"task": "R1", "status": "COMPLETED", "t_submit": "0.0", "t_end": "80.0", "distance_m": "20.0"})
        w.writerow({"task": "R2", "status": "COMPLETED", "t_submit": "0.0", "t_end": "190.0", "distance_m": "25.0"})
        w.writerow({"task": "X1", "status": "ACCESS_DENIED", "t_submit": "5.0", "t_end": "", "distance_m": "0.0"})
        w.writerow({"task": "U1", "status": "COMPLETED", "t_submit": "25.0", "t_end": "120.0", "distance_m": "18.0"})
    m3 = gb._read_single_metrics(p3, scenario="emergency")
    assert m3["all_terminal"] is True
    assert m3["passed"] is True
    assert m3["completed"] == 3
    assert m3["expected_deliveries"] == 3
    assert m3["sim_s"] == 190.0
    assert m3["distance_m"] == 63.0


@pytest.mark.parametrize("algo,out_dim", [("ddqn", NUM_DDQN_ACTIONS), ("ppo", 2)])
def test_rl_controller_and_navigator_wiring(tmp_path, algo, out_dim):
    weights = tmp_path / f"bemo_{algo}.npz"
    _save_dummy_npz(weights, out_dim)

    ctl = RLPolicyController(algo, speed=0.35, model_path=str(weights))
    v1, w1 = ctl(Pose(0.0, 0.0, 0.0), (1.0, 0.2), _dummy_scan(2.0), _dummy_scan(2.0), rear_ok=True)
    assert np.isfinite(v1) and np.isfinite(w1)

    nav = Navigator(speed=0.35, controller=algo, rl_model_path=str(weights))
    nav.set_path(np.array([[0.0, 0.0], [1.0, 0.0], [2.0, 0.0]]))
    v, w, status = nav.step(Pose(0.0, 0.0, 0.0), front_min=2.0, scan=_dummy_scan(2.0), rear_scan=_dummy_scan(2.0), rear_ok=True)
    assert status == "moving"
    assert np.isfinite(v) and np.isfinite(w)

    # Safety shield must deterministically stop forward motion when front_min < stop_distance
    nav.set_speed(0.50, stop_distance=0.60)
    assert nav.controller.speed == 0.50
    nav.controller = lambda *a, **kw: (0.40, 0.20)
    v_s, w_s, st_s = nav.step(Pose(0.0, 0.0, 0.0), front_min=0.20, scan=_dummy_scan(0.20), rear_scan=_dummy_scan(2.0), rear_ok=True)
    assert st_s == "waiting_blocked" and v_s == 0.0 and w_s == 0.0
    assert nav.stall_for == 0.0
