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


def test_rl_env_timeout_is_truncated_not_terminated():
    from rl_env import HospitalRLEnv

    env = HospitalRLEnv(max_steps=3, seed=7)
    env.reset(scenario_mode="static")
    for _ in range(3):
        _, _, done, info = env.step(0.0, 0.0)
    assert done is True
    assert info["outcome"] == "timeout"
    assert info["truncated"] is True
    assert info["terminated"] is False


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

    # Safety shield must still stop forward motion when front_min < stop_distance
    nav.set_speed(0.50, stop_distance=0.60)
    assert nav.controller.speed == 0.50
    v_s, w_s, st_s = nav.step(Pose(0.0, 0.0, 0.0), front_min=0.20, scan=_dummy_scan(0.20), rear_scan=_dummy_scan(2.0), rear_ok=True)
    if v > 0.0:
        assert st_s == "waiting_blocked" and v_s == 0.0 and w_s == 0.0
