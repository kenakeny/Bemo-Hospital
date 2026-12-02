"""Offline evaluation: shipped vs new Phase 2 RL models on static, dynamic, and emergency."""
from __future__ import annotations

import json
import os
import sys
from pathlib import Path

import numpy as np

ROOT = Path(__file__).resolve().parents[2]
OUT_DIR = ROOT / "results" / "rl_experiments"
SHIPPED_DIR = ROOT / "src" / "bemo_control" / "models"

for p in (
    str(ROOT / "src" / "robot_workshop"),
    str(ROOT / "src" / "hospital_obstacles"),
    str(ROOT / "tools"),
):
    if p not in sys.path:
        sys.path.insert(0, p)

import run_scenarios as rs  # noqa: E402
from robot_workshop import rl_policy  # noqa: E402


def model_obs_dim(path: Path) -> int:
    with np.load(path) as data:
        return int(data["w0"].shape[1])


def main() -> None:
    # Verify default shipped model paths with env overrides cleared
    for k in ("BEMO_DDQN_MODEL", "BEMO_PPO_MODEL"):
        os.environ.pop(k, None)
    default_ddqn = rl_policy.default_model_path("ddqn")
    default_ppo = rl_policy.default_model_path("ppo")
    shield_raw = os.environ.get("BEMO_RL_SHIELD")
    shield_effective = "1" if shield_raw is None else shield_raw
    print(f"default_model_path('ddqn') = {default_ddqn}")
    print(f"default_model_path('ppo')  = {default_ppo}")
    print(f"BEMO_RL_SHIELD env={shield_raw!r} (effective in Navigator: {shield_effective!r}, default='1')")

    cases = [
        ("shipped_ddqn", "ddqn", SHIPPED_DIR / "bemo_ddqn.npz"),
        ("new_ddqn_24s", "ddqn", OUT_DIR / "ddqn_24sector.npz"),
        ("shipped_ppo", "ppo", SHIPPED_DIR / "bemo_ppo.npz"),
        ("new_ppo_24s", "ppo", OUT_DIR / "ppo_24sector.npz"),
    ]
    scenarios = ("static", "dynamic", "emergency")

    records = []
    for label, ctl, path in cases:
        assert path.is_file(), f"Missing model file: {path}"
        odim = model_obs_dim(path)
        for k in ("BEMO_DDQN_MODEL", "BEMO_PPO_MODEL"):
            os.environ.pop(k, None)
        os.environ[f"BEMO_{ctl.upper()}_MODEL"] = str(path.resolve())
        for sc in scenarios:
            s, _, _ = rs.run(sc, "astar", speed=0.35, controller=ctl)
            col_total = round(
                s.get("static_contact_s", 0.0)
                + s.get("person_front_s", 0.0)
                + s.get("person_rear_s", 0.0),
                2,
            )
            rec = {
                "model": label,
                "algo": ctl,
                "path": str(path.relative_to(ROOT)).replace("\\", "/"),
                "obs_dim": odim,
                "scenario": sc,
                "completed": s["completed"],
                "tasks": s["tasks"],
                "failed": s["failed"],
                "denied": s["denied"],
                "sim_s": s["sim_s"],
                "distance_m": s["distance_m"],
                "total_collision_s": col_total,
                "static_contact_s": s["static_contact_s"],
                "person_front_s": s["person_front_s"],
                "person_rear_s": s["person_rear_s"],
                "near_miss_s": s["near_miss_s"],
                "min_clearance_m": s["min_clearance_m"],
                "guard_stops": s["guard_stops"],
                "takeover_pct": s["takeover_pct"],
                "replans": s["replans"],
                "wait_s": s["wait_s"],
                "restricted_zone_s": s["restricted_zone_s"],
            }
            records.append(rec)
            print(
                f"{label:14s} (dim={odim:2d}) | {sc:9s} | {rec['completed']}/{rec['tasks']} | "
                f"sim={rec['sim_s']:5.1f}s | dist={rec['distance_m']:5.1f}m | "
                f"col={col_total:4.1f}s (st={rec['static_contact_s']:.1f}, pf={rec['person_front_s']:.1f}, pr={rec['person_rear_s']:.1f}) | "
                f"tk={rec['takeover_pct']:4.1f}%",
                flush=True,
            )

    payload = {
        "default_ddqn": default_ddqn,
        "default_ppo": default_ppo,
        "bemo_rl_shield_env": shield_raw,
        "bemo_rl_shield_effective": shield_effective,
        "records": records,
    }
    (OUT_DIR / "eval_summary.json").write_text(json.dumps(payload, indent=2), encoding="utf-8")
    print(f"Saved evaluation results -> {OUT_DIR / 'eval_summary.json'}", flush=True)


if __name__ == "__main__":
    main()
