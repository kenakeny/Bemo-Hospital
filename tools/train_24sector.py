#!/usr/bin/env python3
"""Train 24-sector (30-dim obs, Lab 7/8 LiDAR resolution) DDQN and PPO on 180-ray HospitalRLEnv.

Saves to src/bemo_control/models/tuned/{ddqn,ppo}_24sector.{npz,pt} without touching baseline/
or active models, then compares 12-sector vs 24-sector on static, dynamic, and emergency.
"""

from __future__ import annotations

import math
import os
import sys
import time
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import torch
import torch.nn as nn
import torch.nn.functional as F

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for p in (str(ROOT / "src" / "robot_workshop"), str(ROOT / "src" / "hospital_obstacles"), str(HERE)):
    if p not in sys.path:
        sys.path.insert(0, p)

from optuna_tune_rl import VAL_HOLD_SEEDS, VAL_OPT_SEEDS  # noqa: E402
from rl_env import HospitalRLEnv  # noqa: E402
from robot_workshop.rl_policy import NUM_DDQN_ACTIONS, RL_MAX_SPEED, RLPolicyController, ddqn_action_to_vw, ppo_action_to_vw  # noqa: E402
from run_rl_ablation import _eval_act_fn  # noqa: E402
from train_rl import DDQNNet, PPOActorCritic, ReplayBuffer, export_npz  # noqa: E402

TUNED_DIR = ROOT / "src" / "bemo_control" / "models" / "tuned"
MODELS_DIR = ROOT / "src" / "bemo_control" / "models"
BASELINE_DIR = MODELS_DIR / "baseline"
RESULTS_DIR = ROOT / "results"
FRONT_SECTORS = 24
OBS_DIM_24 = FRONT_SECTORS + 6


def _write_logs(stem: Path, episodes: list, vals: list) -> None:
    """<stem>_episodes.csv (one row per training episode) and <stem>_val.csv (one row per validation)."""
    import csv
    for suffix, header, rows in (("_episodes.csv", ("step", "episode", "return", "outcome", "epsilon"), episodes),
                                 ("_val.csv", ("step", "succ_pct", "col_pct", "score"), vals)):
        with open(stem.parent / (stem.name + suffix), "w", newline="", encoding="utf-8") as f:
            w = csv.writer(f)
            w.writerow(header)
            w.writerows(rows)


def _train_ddqn_24(episodes: int = 1000, speed: float = RL_MAX_SPEED, seed: int = 42) -> dict:
    torch.set_num_threads(4)
    t0 = time.time()
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    env = HospitalRLEnv(speed=speed, seed=seed, front_sectors=FRONT_SECTORS)
    val_env = HospitalRLEnv(speed=speed, seed=VAL_OPT_SEEDS[0], front_sectors=FRONT_SECTORS)

    online = DDQNNet(obs_dim=OBS_DIM_24, n_actions=NUM_DDQN_ACTIONS, hidden=128)
    target = DDQNNet(obs_dim=OBS_DIM_24, n_actions=NUM_DDQN_ACTIONS, hidden=128)
    target.load_state_dict(online.state_dict())
    opt = torch.optim.Adam(online.parameters(), lr=1e-4)
    buf = ReplayBuffer(50_000, OBS_DIM_24)
    gamma, tau, batch_size, train_freq, warmup = 0.99, 0.005, 128, 4, 1000
    decay_eps = max(1, int(0.60 * episodes))
    stem = TUNED_DIR / "ddqn_24sector"
    best_val = dict(score=-1e9)
    total_steps = 0
    ep_log, val_log = [], []

    def _act(obs, rear_ok):
        with torch.no_grad():
            a = int(online(torch.from_numpy(obs).unsqueeze(0)).argmax(dim=1).item())
        return ddqn_action_to_vw(a, speed, rear_ok=rear_ok)

    for ep in range(1, episodes + 1):
        obs = env.reset()
        eps = max(0.05, 1.0 - 0.95 * (ep - 1) / decay_eps)
        ep_ret = 0.0
        while True:
            if rng.random() < eps:
                a = int(rng.integers(NUM_DDQN_ACTIONS))
            else:
                with torch.no_grad():
                    a = int(online(torch.from_numpy(obs).unsqueeze(0)).argmax(dim=1).item())
            v, w = ddqn_action_to_vw(a, speed, rear_ok=env.last_rear_ok)
            next_obs, rew, done, info = env.step(v, w)
            buf.push(obs, a, rew, next_obs, info["terminated"])
            obs = next_obs
            total_steps += 1
            ep_ret += rew
            if buf.size >= warmup and total_steps % train_freq == 0:
                s, ac, r, s2, term = buf.sample(batch_size, rng, torch.device("cpu"))
                q_pred = online(s).gather(1, ac.unsqueeze(1)).squeeze(1)
                with torch.no_grad():
                    na = online(s2).argmax(dim=1, keepdim=True)
                    y = r + gamma * (1.0 - term) * target(s2).gather(1, na).squeeze(1)
                loss = F.smooth_l1_loss(q_pred, y)
                opt.zero_grad()
                loss.backward()
                nn.utils.clip_grad_norm_(online.parameters(), 1.0)
                opt.step()
                with torch.no_grad():
                    for tp, op in zip(target.parameters(), online.parameters()):
                        tp.data.mul_(1.0 - tau).add_(tau * op.data)
            if done:
                ep_log.append((total_steps, ep, round(ep_ret, 3), info["outcome"], round(eps, 4)))
                break
        if ep % 100 == 0 or ep == episodes:
            val = _eval_act_fn(_act, speed, VAL_OPT_SEEDS, val_env)
            val_log.append((total_steps, val["succ_pct"], val["col_pct"], val["score"]))
            if val["score"] >= best_val["score"]:
                best_val = val
                stem.parent.mkdir(parents=True, exist_ok=True)
                torch.save(online.state_dict(), stem.with_suffix(".pt"))
                export_npz(stem.with_suffix(".npz"), (online.fc0, online.fc1, online.fc2))

    _write_logs(stem, ep_log, val_log)
    pol = RLPolicyController("ddqn", speed=speed, model_path=str(stem.with_suffix(".npz")))
    val_hold = _eval_act_fn(lambda o, rok: pol.act_from_obs(o, rear_ok=rok), speed, VAL_HOLD_SEEDS, val_env)
    wall = round(time.time() - t0, 1)
    print(f"  [ddqn_24sector] ({wall:5.1f}s) | val-opt {best_val['succ_pct']:.1f}%/{best_val['col_pct']:.1f}% ({best_val['score']:.2f}) | val-hold {val_hold['succ_pct']:.1f}%/{val_hold['col_pct']:.1f}% ({val_hold['score']:.2f})", flush=True)
    return dict(name="ddqn_24sector", algo="ddqn", path=str(stem.with_suffix(".npz")), wall_s=wall, val_opt=best_val, val_hold=val_hold)


def _train_ppo_24(total_steps: int = 400_000, speed: float = RL_MAX_SPEED, seed: int = 42) -> dict:
    torch.set_num_threads(4)
    t0 = time.time()
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    env = HospitalRLEnv(speed=speed, seed=seed + 100, front_sectors=FRONT_SECTORS)
    val_env = HospitalRLEnv(speed=speed, seed=VAL_OPT_SEEDS[0], front_sectors=FRONT_SECTORS)

    net = PPOActorCritic(obs_dim=OBS_DIM_24, hidden=64)
    opt = torch.optim.Adam(net.parameters(), lr=2.1893e-4)
    rollout_len, epochs, minibatch = 2048, 9, 128
    gamma, lam, clip_eps, ent_coef = 0.985, 0.902, 0.2322, 0.01704

    s_buf = np.zeros((rollout_len, OBS_DIM_24), dtype=np.float32)
    a_buf = np.zeros((rollout_len, 2), dtype=np.float32)
    lp_buf = np.zeros(rollout_len, dtype=np.float32)
    r_buf = np.zeros(rollout_len, dtype=np.float32)
    d_buf = np.zeros(rollout_len, dtype=np.float32)
    t_buf = np.zeros(rollout_len, dtype=np.float32)
    v_buf = np.zeros(rollout_len, dtype=np.float32)
    tv_buf = np.zeros(rollout_len, dtype=np.float32)

    stem = TUNED_DIR / "ppo_24sector"
    obs = env.reset()
    best_val = dict(score=-1e9)
    n_updates = max(1, math.ceil(total_steps / rollout_len))
    ep_log, val_log, ep_ret, n_ep = [], [], 0.0, 0

    def _act(o, rear_ok):
        with torch.no_grad():
            mean = net.actor_mean(torch.from_numpy(o).unsqueeze(0)).squeeze(0).numpy()
        return ppo_action_to_vw(mean, speed, rear_ok=rear_ok)

    for upd in range(1, n_updates + 1):
        for i in range(rollout_len):
            s_t = torch.from_numpy(obs).unsqueeze(0)
            with torch.no_grad():
                dist = net.dist(s_t)
                act = dist.sample()
                lp = dist.log_prob(act).sum(dim=-1)
                val = net.critic(s_t)
            act_np = act.squeeze(0).numpy()
            v_cmd, w_cmd = ppo_action_to_vw(act_np, speed, rear_ok=env.last_rear_ok)
            next_obs, rew, done, info = env.step(v_cmd, w_cmd)
            s_buf[i], a_buf[i], lp_buf[i] = obs, act_np, float(lp.item())
            r_buf[i], d_buf[i], t_buf[i], v_buf[i] = rew, float(done), float(info["terminated"]), float(val.item())
            if info["truncated"]:
                with torch.no_grad():
                    tv_buf[i] = float(net.critic(torch.from_numpy(next_obs).unsqueeze(0)).item())
            else:
                tv_buf[i] = 0.0
            ep_ret += rew
            if done:
                n_ep += 1
                ep_log.append(((upd - 1) * rollout_len + i + 1, n_ep, round(ep_ret, 3), info["outcome"], ""))
                ep_ret = 0.0
            obs = env.reset() if done else next_obs

        with torch.no_grad():
            last_val = float(net.critic(torch.from_numpy(obs).unsqueeze(0)).item())
        adv = np.zeros(rollout_len, dtype=np.float32)
        gae = 0.0
        for i in reversed(range(rollout_len)):
            next_v = last_val if i == rollout_len - 1 else v_buf[i + 1]
            if d_buf[i] > 0.5 and t_buf[i] < 0.5:
                next_v = tv_buf[i]
            delta = r_buf[i] + gamma * next_v * (1.0 - t_buf[i]) - v_buf[i]
            gae = delta + gamma * lam * (1.0 - d_buf[i]) * gae
            adv[i] = gae
        ret = adv + v_buf
        adv = (adv - adv.mean()) / (adv.std() + 1e-8)

        s_all, a_all, lp_all = torch.from_numpy(s_buf), torch.from_numpy(a_buf), torch.from_numpy(lp_buf)
        adv_all, ret_all = torch.from_numpy(adv), torch.from_numpy(ret)
        idx = np.arange(rollout_len)
        for _ in range(epochs):
            rng.shuffle(idx)
            for start in range(0, rollout_len, minibatch):
                mb = idx[start : start + minibatch]
                dist = net.dist(s_all[mb])
                new_lp = dist.log_prob(a_all[mb]).sum(dim=-1)
                ratio = torch.exp(new_lp - lp_all[mb])
                surr = torch.min(ratio * adv_all[mb], torch.clamp(ratio, 1 - clip_eps, 1 + clip_eps) * adv_all[mb])
                loss = -surr.mean() + 0.5 * F.mse_loss(net.critic(s_all[mb]), ret_all[mb]) - ent_coef * dist.entropy().sum(-1).mean()
                opt.zero_grad()
                loss.backward()
                nn.utils.clip_grad_norm_(net.parameters(), 0.5)
                opt.step()

        if upd % 15 == 0 or upd == n_updates:
            val = _eval_act_fn(_act, speed, VAL_OPT_SEEDS, val_env)
            val_log.append((upd * rollout_len, val["succ_pct"], val["col_pct"], val["score"]))
            if val["score"] >= best_val["score"]:
                best_val = val
                stem.parent.mkdir(parents=True, exist_ok=True)
                torch.save(net.state_dict(), stem.with_suffix(".pt"))
                export_npz(stem.with_suffix(".npz"), (net.a0, net.a1, net.a2))

    _write_logs(stem, ep_log, val_log)
    pol = RLPolicyController("ppo", speed=speed, model_path=str(stem.with_suffix(".npz")))
    val_hold = _eval_act_fn(lambda o, rok: pol.act_from_obs(o, rear_ok=rok), speed, VAL_HOLD_SEEDS, val_env)
    wall = round(time.time() - t0, 1)
    print(f"  [ppo_24sector] ({wall:5.1f}s) | val-opt {best_val['succ_pct']:.1f}%/{best_val['col_pct']:.1f}% ({best_val['score']:.2f}) | val-hold {val_hold['succ_pct']:.1f}%/{val_hold['col_pct']:.1f}% ({val_hold['score']:.2f})", flush=True)
    return dict(name="ppo_24sector", algo="ppo", path=str(stem.with_suffix(".npz")), wall_s=wall, val_opt=best_val, val_hold=val_hold)


def _dispatch(algo: str) -> dict:
    return _train_ddqn_24() if algo == "ddqn" else _train_ppo_24()


def main() -> None:
    import run_scenarios as rs

    t0 = time.time()
    print("Training 24-sector (30-dim obs) DDQN + PPO in parallel on 180-ray HospitalRLEnv...", flush=True)
    with ProcessPoolExecutor(max_workers=2) as pool:
        res = {r["algo"]: r for r in pool.map(_dispatch, ["ddqn", "ppo"])}

    print("\nComparing 12-sector vs 24-sector on the 3 real scenarios (static, dynamic, emergency)...", flush=True)
    os.environ["BEMO_RL_SHIELD"] = "1"
    cases = [
        ("ddqn_12s_baseline", "ddqn", BASELINE_DIR / "bemo_ddqn.npz"),
        ("ddqn_12s_lr1e4", "ddqn", TUNED_DIR / "ddqn_lr1e4.npz"),
        ("ddqn_24sector", "ddqn", TUNED_DIR / "ddqn_24sector.npz"),
        ("ppo_12s_baseline", "ppo", BASELINE_DIR / "bemo_ppo.npz"),
        ("ppo_12s_optuna_v2", "ppo", MODELS_DIR / "bemo_ppo.npz"),
        ("ppo_24sector", "ppo", TUNED_DIR / "ppo_24sector.npz"),
    ]
    md = [
        "# 12-Sector (18-Dim) vs. 24-Sector (30-Dim) LiDAR Observation Comparison",
        "",
        "All 24-sector models trained on 180-ray `HospitalRLEnv(front_sectors=24)` with `RLPolicyController` auto-detecting `obs_dim = w0.shape[1]` so 18-dim `baseline/` models stay 100% compatible.",
        "",
        "| Model | Obs Dim | Scenario | Completed | Sim Time (s) | Distance (m) | Collision (s) | Takeover (%) |",
        "|---|---:|---|---:|---:|---:|---:|---:|",
    ]
    for name, ctl, path in cases:
        os.environ[f"BEMO_{ctl.upper()}_MODEL"] = str(path.resolve())
        odim = 30 if "24sector" in name else 18
        for sc in ("static", "dynamic", "emergency"):
            s, _, _ = rs.run(sc, "astar", speed=0.35, controller=ctl)
            col = round(s.get("static_contact_s", 0.0) + s.get("person_front_s", 0.0) + s.get("person_rear_s", 0.0), 2)
            tk = round(s.get("takeover_pct", 0.0), 1)
            print(f"  {name:18s} | {sc:9s} | {s['completed']}/{s['tasks']} | {s['sim_s']:5.1f}s | {s['distance_m']:5.1f}m | col {col:.2f}s | tk {tk:.1f}%", flush=True)
            md.append(f"| `{name}` | {odim} | `{sc}` | {s['completed']}/{s['tasks']} | {s['sim_s']:.1f} | {s['distance_m']:.1f} | {col:.2f} | {tk:.1f} |")

    md.append("")
    md.append(f"Total wall-clock time: `{time.time() - t0:.1f}s`.")
    (RESULTS_DIR / "RL_24SECTOR.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"Done in {time.time() - t0:.1f}s -> results/RL_24SECTOR.md", flush=True)


if __name__ == "__main__":
    main()
