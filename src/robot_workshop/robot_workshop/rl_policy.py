"""Pure-NumPy inference and shared observation builder for BEMO RL controllers (DDQN & PPO).

Models are trained offline in PyTorch (results/rl_experiments/retrain_035/train_all.py) and exported as tiny .npz
weight archives so live ROS 2 / Gazebo execution requires only NumPy (< 0.1 ms/tick).
"""

from __future__ import annotations

import math
import os
from pathlib import Path

import numpy as np

OBS_DIM = 18
FRONT_SECTORS = 12
REAR_SECTORS = 2
FRONT_FOV = 2.0                # rad half-angle (~115 deg each side)
REAR_FOV = 1.5
MAX_LIDAR_RANGE = 4.0          # anything past 4m doesnt affect local avoidance
MAX_WP_DIST = 2.0
MAX_ANGULAR = 1.5
MIN_REV_SPEED = -0.25          # slow reverse so rear lidar has time to catch people
RL_LOOKAHEAD = 0.60            # matches training env; 0.76m made live RL cut corners
RL_MAX_SPEED = 0.35            # = gazebo / offline test speed so train & live match

# discrete actions for DDQN: (v_frac, w_rad_s)
# 0..6 kept in the same order so older 7-action baseline checkpoints still load;
# 7 adds rear-lidar-gated reverse so DDQN can back out of tight doorways like PPO
DDQN_ACTIONS = (
    (1.00, 0.00),   # 0: forward straight
    (0.85, 0.50),   # 1: gentle left
    (0.85, -0.50),  # 2: gentle right
    (0.35, 1.30),   # 3: sharp left
    (0.35, -1.30),  # 4: sharp right
    (0.00, 1.20),   # 5: pivot left in place
    (0.00, -1.20),  # 6: pivot right in place
    (-1.00, 0.00),  # 7: safe reverse (gated by rear_ok -> MIN_REV_SPEED)
)
NUM_DDQN_ACTIONS = len(DDQN_ACTIONS)


def ddqn_action_to_vw(action_idx: int, speed: float, rear_ok: bool = True) -> tuple[float, float]:
    """Map discrete DDQN action index to (v, w)."""
    v_frac, w = DDQN_ACTIONS[int(action_idx)]
    if v_frac < 0.0:
        return (MIN_REV_SPEED if rear_ok else 0.0), 0.0
    return float(v_frac * speed), float(w)


def ppo_action_to_vw(raw_action: np.ndarray, speed: float, rear_ok: bool = True) -> tuple[float, float]:
    """Squash unconstrained 2D PPO action [raw_v, raw_w] into safe BEMO (v, w)."""
    a0 = math.tanh(float(raw_action[0]))
    a1 = math.tanh(float(raw_action[1]))
    # map [-1, 1] -> [MIN_REV_SPEED, speed] instead of symmetric [-speed, speed]
    v = 0.5 * (a0 + 1.0) * (float(speed) - MIN_REV_SPEED) + MIN_REV_SPEED
    if v < 0.0 and not rear_ok:  # never back up without a clear rear scan
        v = 0.0
    w = a1 * MAX_ANGULAR
    return float(v), float(w)


def sector_mins(
    scan,
    n_sectors: int,
    fov_half: float,
    max_range: float = MAX_LIDAR_RANGE,
    rng: np.random.Generator | None = None,
    noise_std: float = 0.0,
) -> np.ndarray:
    """Bin LiDAR ranges across [-fov_half, +fov_half] into normalized sector minimums in [0, 1]."""
    out = np.ones(n_sectors, dtype=np.float32)
    if scan is None or len(scan.ranges) == 0:
        return out
    angles = np.asarray(scan.angles, dtype=np.float32)
    ranges = np.asarray(scan.ranges, dtype=np.float32)
    r_min = float(getattr(scan, "range_min", 0.12))
    r_max = float(getattr(scan, "range_max", 10.0))
    valid = (
        np.isfinite(ranges)
        & (ranges >= r_min)
        & (ranges <= r_max)
        & (angles >= -fov_half)
        & (angles <= fov_half)
    )
    if not valid.any():
        return out
    ang_v = angles[valid]
    rng_v = np.minimum(ranges[valid], max_range)
    if noise_std > 0.0 and rng is not None:
        rng_v = rng_v + rng.normal(0.0, noise_std, size=rng_v.shape).astype(np.float32)
    bins = np.floor((ang_v + fov_half) / (2.0 * fov_half) * n_sectors).astype(np.int32)
    bins = np.clip(bins, 0, n_sectors - 1)
    mins = np.full(n_sectors, max_range, dtype=np.float32)
    np.minimum.at(mins, bins, rng_v)
    return np.clip(mins / max_range, 0.0, 1.0)


def build_observation(
    pose,
    target_xy,
    scan,
    rear_scan=None,
    prev_v: float = 0.0,
    max_speed: float = 0.35,
    rng: np.random.Generator | None = None,
    noise_std: float = 0.0,
    front_sectors: int = FRONT_SECTORS,
) -> np.ndarray:
    """Build the shared state vector (front_sectors + 2 rear + 4 goal/speed) for DDQN and PPO."""
    n_f = int(front_sectors)
    obs = np.empty(n_f + REAR_SECTORS + 4, dtype=np.float32)
    obs[0:n_f] = sector_mins(scan, n_f, FRONT_FOV, MAX_LIDAR_RANGE, rng=rng, noise_std=noise_std)
    obs[n_f : n_f + REAR_SECTORS] = sector_mins(
        rear_scan, REAR_SECTORS, REAR_FOV, MAX_LIDAR_RANGE, rng=rng, noise_std=noise_std
    )
    dx = float(target_xy[0]) - float(pose.x)
    dy = float(target_xy[1]) - float(pose.y)
    dist = math.hypot(dx, dy)
    err = math.atan2(dy, dx) - float(pose.theta)
    err = math.atan2(math.sin(err), math.cos(err))
    obs[n_f + REAR_SECTORS] = min(dist, MAX_WP_DIST) / MAX_WP_DIST
    obs[n_f + REAR_SECTORS + 1] = math.sin(err)
    obs[n_f + REAR_SECTORS + 2] = math.cos(err)
    obs[n_f + REAR_SECTORS + 3] = max(-1.0, min(1.0, float(prev_v) / max(float(max_speed), 0.1)))
    return obs


def default_model_path(algo: str) -> str:
    """Locate bemo_<algo>.npz in ROS 2 share dir or workspace source tree."""
    fname = f"bemo_{algo}.npz"
    env_override = os.environ.get(f"BEMO_{algo.upper()}_MODEL")
    if env_override:
        return env_override
    try:
        from ament_index_python.packages import get_package_share_directory
        p = Path(get_package_share_directory("bemo_control")) / "models" / fname
        if p.is_file():
            return str(p)
    except Exception:
        pass
    here = Path(__file__).resolve()
    for parent in here.parents:
        cand = parent / "src" / "bemo_control" / "models" / fname
        if cand.is_file():
            return str(cand)
        cand2 = parent / "bemo_control" / "models" / fname
        if cand2.is_file():
            return str(cand2)
    return str(Path(__file__).resolve().parents[2] / "bemo_control" / "models" / fname)


class RLPolicyController:
    """Drop-in local navigation controller backed by a pure-NumPy DDQN or PPO policy."""

    def __init__(self, algo: str, speed: float = 0.35, model_path: str | None = None):
        if algo not in ("ddqn", "ppo"):
            raise ValueError(f"algo must be 'ddqn' or 'ppo', got {algo!r}")
        self.algo = algo
        self.speed = float(speed)
        self.prev_v = 0.0
        self.model_path = model_path or default_model_path(algo)
        if not os.path.isfile(self.model_path):
            raise FileNotFoundError(
                f"RL model weights not found at {self.model_path}. "
                f"Train first with: python results/rl_experiments/retrain_035/train_all.py"
            )
        self.layers: list[tuple[np.ndarray, np.ndarray]] = []
        with np.load(self.model_path) as data:
            i = 0
            while f"w{i}" in data:
                self.layers.append(
                    (np.asarray(data[f"w{i}"], dtype=np.float32), np.asarray(data[f"b{i}"], dtype=np.float32))
                )
                i += 1
        if not self.layers:
            raise ValueError(f"No weight matrices (w0, b0, ...) found in {self.model_path}")
        # infer obs_dim from w0 instead of hardcoding 18 so both 12-sector (PPO)
        # and 24-sector (DDQN) checkpoints load without extra flags
        self.obs_dim = int(self.layers[0][0].shape[1])
        self.front_sectors = self.obs_dim - REAR_SECTORS - 4
        if self.front_sectors < 1:
            raise ValueError(f"Invalid input dim {self.obs_dim} in {self.model_path}")

    def forward(self, obs: np.ndarray) -> np.ndarray:
        h = np.asarray(obs, dtype=np.float32)
        for idx, (w, b) in enumerate(self.layers):
            h = h @ w.T + b
            if idx < len(self.layers) - 1:
                h = np.maximum(0.0, h) if self.algo == "ddqn" else np.tanh(h)
        return h

    def act_from_obs(self, obs: np.ndarray, rear_ok: bool = True) -> tuple[float, float]:
        out = self.forward(obs)
        if self.algo == "ddqn":
            v, w = ddqn_action_to_vw(int(np.argmax(out)), self.speed, rear_ok=rear_ok)
        else:
            v, w = ppo_action_to_vw(out, self.speed, rear_ok=rear_ok)
        self.prev_v = v
        return v, w

    def __call__(self, pose, target_xy, scan, rear_scan=None, rear_ok: bool = True) -> tuple[float, float]:
        obs = build_observation(
            pose,
            target_xy,
            scan,
            rear_scan=rear_scan,
            prev_v=self.prev_v,
            max_speed=self.speed,
            front_sectors=self.front_sectors,
        )
        # extra 0.50m rear clearance check on top of rear_ok bec v1 PPO reversed into walking staff
        r_slice = obs[self.front_sectors : self.front_sectors + REAR_SECTORS]
        rear_clear = rear_ok and float(r_slice.min()) * MAX_LIDAR_RANGE > 0.50
        return self.act_from_obs(obs, rear_ok=rear_clear)
