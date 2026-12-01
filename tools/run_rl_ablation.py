#!/usr/bin/env python3
"""Controlled RL Ablation: Tabular Q vs Lab7 DDQN vs Safety DDQN vs Hybrid Shielded DDQN vs PPO.

All new models train on the fixed 72-ray HospitalRLEnv with:
- Unified 8-action DDQN (including rear-gated safe reverse) matching PPO's motion capabilities
- Lab 7 timeout-bootstrapping fix (terminated vs truncated)
- Live rear_ok gating during training & validation
- Deterministic Val-Opt checkpointing (seeds 1000..1029)

Evaluates on fresh Val-Holdout (seeds 2000..2029) and full run_scenarios.py
(both BEMO_RL_SHIELD=0 raw policy and BEMO_RL_SHIELD=1 hybrid shielded).
Never modifies src/bemo_control/models/baseline/.
"""

from __future__ import annotations

import csv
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

from optuna_tune_rl import VAL_HOLD_SEEDS, VAL_MODES, VAL_OPT_SEEDS  # noqa: E402
from rl_env import HospitalRLEnv  # noqa: E402
from robot_workshop.rl_policy import (  # noqa: E402
    MAX_LIDAR_RANGE,
    NUM_DDQN_ACTIONS,
    OBS_DIM,
    RLPolicyController,
    build_observation,
    ddqn_action_to_vw,
    ppo_action_to_vw,
)
from train_rl import DDQNNet, PPOActorCritic, ReplayBuffer, export_npz  # noqa: E402

BASELINE_DIR = ROOT / "src" / "bemo_control" / "models" / "baseline"
MODELS_DIR = ROOT / "src" / "bemo_control" / "models"
TUNED_DIR = MODELS_DIR / "tuned"
RESULTS_DIR = ROOT / "results"


# ------------------------------------------------------------ Tabular Q-Learning
def _discretize_obs(obs: np.ndarray) -> int:
    """Coarse 135-state discretization (front x left x right x heading = 3x3x3x5)."""
    f_min = float(obs[4:8].min()) * MAX_LIDAR_RANGE
    l_min = float(obs[0:4].min()) * MAX_LIDAR_RANGE
    r_min = float(obs[8:12].min()) * MAX_LIDAR_RANGE
    ang = math.atan2(float(obs[15]), float(obs[16]))

    def _dist_bin(d: float) -> int:
        return 0 if d < 0.65 else (1 if d < 1.4 else 2)

    if ang < -0.9:
        hb = 0
    elif ang < -0.25:
        hb = 1
    elif ang <= 0.25:
        hb = 2
    elif ang <= 0.9:
        hb = 3
    else:
        hb = 4
    return ((_dist_bin(f_min) * 3 + _dist_bin(l_min)) * 3 + _dist_bin(r_min)) * 5 + hb


def _eval_act_fn(act_fn, speed: float, seeds: tuple[int, ...], env: HospitalRLEnv) -> dict:
    successes, collisions = 0, 0
    returns, steps_list = [], []
    for mode, seed in zip(VAL_MODES, seeds):
        env.rng = np.random.default_rng(seed)
        obs = env.reset(scenario_mode=mode)
        ep_ret, ep_len, outcome = 0.0, 0, "timeout"
        while True:
            v, w = act_fn(obs, env.last_rear_ok)
            obs, rew, done, info = env.step(v, w)
            ep_ret += rew
            ep_len += 1
            if done:
                outcome = info["outcome"]
                break
        successes += int(outcome == "success")
        collisions += int(outcome == "collision")
        returns.append(ep_ret)
        steps_list.append(ep_len)
    n = len(seeds)
    succ = 100.0 * successes / n
    col = 100.0 * collisions / n
    mret = float(np.mean(returns))
    score = succ - 0.5 * col + 0.1 * mret
    return dict(succ_pct=round(succ, 1), col_pct=round(col, 1), mean_ret=round(mret, 2), score=round(score, 2))


def _train_tabular_q(episodes: int = 800, speed: float = 0.40, seed: int = 42) -> dict:
    t0 = time.time()
    rng = np.random.default_rng(seed)
    env = HospitalRLEnv(speed=speed, seed=seed, proximity_penalty=True)
    val_env = HospitalRLEnv(speed=speed, seed=VAL_OPT_SEEDS[0], proximity_penalty=True)
    Q = np.zeros((135, NUM_DDQN_ACTIONS), dtype=np.float32)
    alpha, gamma = 0.15, 0.99
    decay_eps = max(1, int(0.65 * episodes))
    best_q = Q.copy()
    best_val = dict(score=-1e9)

    def _act(obs, rear_ok):
        a = int(np.argmax(Q[_discretize_obs(obs)]))
        return ddqn_action_to_vw(a, speed, rear_ok=rear_ok)

    for ep in range(1, episodes + 1):
        obs = env.reset()
        s = _discretize_obs(obs)
        eps = max(0.05, 1.0 - 0.95 * (ep - 1) / decay_eps)
        while True:
            a = int(rng.integers(NUM_DDQN_ACTIONS)) if rng.random() < eps else int(np.argmax(Q[s]))
            v, w = ddqn_action_to_vw(a, speed, rear_ok=env.last_rear_ok)
            next_obs, rew, done, info = env.step(v, w)
            s2 = _discretize_obs(next_obs)
            target = rew if info["terminated"] else rew + gamma * float(np.max(Q[s2]))
            Q[s, a] += alpha * (target - Q[s, a])
            s = s2
            if done:
                break
        if ep % 100 == 0 or ep == episodes:
            val = _eval_act_fn(_act, speed, VAL_OPT_SEEDS, val_env)
            if val["score"] >= best_val["score"]:
                best_val = val
                best_q = Q.copy()

    out_path = TUNED_DIR / "tabular_q.npy"
    TUNED_DIR.mkdir(parents=True, exist_ok=True)
    np.save(out_path, best_q)
    Q[:] = best_q
    val_hold = _eval_act_fn(_act, speed, VAL_HOLD_SEEDS, val_env)
    wall = round(time.time() - t0, 1)
    print(f"  [TAB-Q] ({wall:5.1f}s) | val-opt {best_val['succ_pct']:.1f}%/{best_val['col_pct']:.1f}% ({best_val['score']:.2f}) | val-hold {val_hold['succ_pct']:.1f}%/{val_hold['col_pct']:.1f}% ({val_hold['score']:.2f})", flush=True)
    return dict(name="tabular_q", path=str(out_path), wall_s=wall, val_opt=best_val, val_hold=val_hold)


def _train_ddqn_v3(name: str, proximity_penalty: bool, episodes: int = 1000, speed: float = 0.40, seed: int = 42) -> dict:
    torch.set_num_threads(2)
    t0 = time.time()
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    env = HospitalRLEnv(speed=speed, seed=seed, proximity_penalty=proximity_penalty)
    val_env = HospitalRLEnv(speed=speed, seed=VAL_OPT_SEEDS[0], proximity_penalty=True)

    online = DDQNNet(obs_dim=OBS_DIM, n_actions=NUM_DDQN_ACTIONS, hidden=128)
    target = DDQNNet(obs_dim=OBS_DIM, n_actions=NUM_DDQN_ACTIONS, hidden=128)
    target.load_state_dict(online.state_dict())
    opt = torch.optim.Adam(online.parameters(), lr=3e-4)
    buf = ReplayBuffer(50_000, OBS_DIM)
    gamma, tau, batch_size, train_freq, warmup = 0.99, 0.005, 128, 4, 1000
    decay_eps = max(1, int(0.60 * episodes))
    stem = TUNED_DIR / name
    best_val = dict(score=-1e9)
    total_steps = 0

    def _act(obs, rear_ok):
        with torch.no_grad():
            a = int(online(torch.from_numpy(obs).unsqueeze(0)).argmax(dim=1).item())
        return ddqn_action_to_vw(a, speed, rear_ok=rear_ok)

    for ep in range(1, episodes + 1):
        obs = env.reset()
        eps = max(0.05, 1.0 - 0.95 * (ep - 1) / decay_eps)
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
                break
        if ep % 100 == 0 or ep == episodes:
            val = _eval_act_fn(_act, speed, VAL_OPT_SEEDS, val_env)
            if val["score"] >= best_val["score"]:
                best_val = val
                stem.parent.mkdir(parents=True, exist_ok=True)
                torch.save(online.state_dict(), stem.with_suffix(".pt"))
                export_npz(stem.with_suffix(".npz"), (online.fc0, online.fc1, online.fc2))

    pol = RLPolicyController("ddqn", speed=speed, model_path=str(stem.with_suffix(".npz")))
    val_hold = _eval_act_fn(lambda o, rok: pol.act_from_obs(o, rear_ok=rok), speed, VAL_HOLD_SEEDS, val_env)
    wall = round(time.time() - t0, 1)
    print(f"  [{name}] ({wall:5.1f}s) | val-opt {best_val['succ_pct']:.1f}%/{best_val['col_pct']:.1f}% ({best_val['score']:.2f}) | val-hold {val_hold['succ_pct']:.1f}%/{val_hold['col_pct']:.1f}% ({val_hold['score']:.2f})", flush=True)
    return dict(name=name, path=str(stem.with_suffix(".npz")), wall_s=wall, val_opt=best_val, val_hold=val_hold)


def _train_ppo_v3(total_steps: int = 400_000, speed: float = 0.40, seed: int = 42) -> dict:
    torch.set_num_threads(2)
    t0 = time.time()
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    env = HospitalRLEnv(speed=speed, seed=seed + 100, proximity_penalty=True)
    val_env = HospitalRLEnv(speed=speed, seed=VAL_OPT_SEEDS[0], proximity_penalty=True)

    # Winning Optuna PPO hyperparameters
    net = PPOActorCritic(hidden=64)
    opt = torch.optim.Adam(net.parameters(), lr=2.1893e-4)
    rollout_len, epochs, minibatch = 2048, 9, 128
    gamma, lam, clip_eps, ent_coef = 0.985, 0.902, 0.2322, 0.01704

    s_buf = np.zeros((rollout_len, OBS_DIM), dtype=np.float32)
    a_buf = np.zeros((rollout_len, 2), dtype=np.float32)
    lp_buf = np.zeros(rollout_len, dtype=np.float32)
    r_buf = np.zeros(rollout_len, dtype=np.float32)
    d_buf = np.zeros(rollout_len, dtype=np.float32)
    t_buf = np.zeros(rollout_len, dtype=np.float32)
    v_buf = np.zeros(rollout_len, dtype=np.float32)
    tv_buf = np.zeros(rollout_len, dtype=np.float32)

    stem = TUNED_DIR / "ppo_v3_optuna"
    obs = env.reset()
    best_val = dict(score=-1e9)
    n_updates = max(1, math.ceil(total_steps / rollout_len))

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
            if val["score"] >= best_val["score"]:
                best_val = val
                stem.parent.mkdir(parents=True, exist_ok=True)
                torch.save(net.state_dict(), stem.with_suffix(".pt"))
                export_npz(stem.with_suffix(".npz"), (net.a0, net.a1, net.a2))

    pol = RLPolicyController("ppo", speed=speed, model_path=str(stem.with_suffix(".npz")))
    val_hold = _eval_act_fn(lambda o, rok: pol.act_from_obs(o, rear_ok=rok), speed, VAL_HOLD_SEEDS, val_env)
    wall = round(time.time() - t0, 1)
    print(f"  [ppo_v3_optuna] ({wall:5.1f}s) | val-opt {best_val['succ_pct']:.1f}%/{best_val['col_pct']:.1f}% ({best_val['score']:.2f}) | val-hold {val_hold['succ_pct']:.1f}%/{val_hold['col_pct']:.1f}% ({val_hold['score']:.2f})", flush=True)
    return dict(name="ppo_v3_optuna", path=str(stem.with_suffix(".npz")), wall_s=wall, val_opt=best_val, val_hold=val_hold)


def _train_dispatch(job: str) -> dict:
    if job == "tabular_q":
        return _train_tabular_q()
    if job == "ddqn_v3_lab7":
        return _train_ddqn_v3("ddqn_v3_lab7", proximity_penalty=False)
    if job == "ddqn_v3_safe":
        return _train_ddqn_v3("ddqn_v3_safe", proximity_penalty=True)
    return _train_ppo_v3()


def _eval_sim_case(label: str, algo: str, model_path: Path, shield: bool) -> list[dict]:
    import run_scenarios as rs

    os.environ["BEMO_RL_SHIELD"] = "1" if shield else "0"
    os.environ[f"BEMO_{algo.upper()}_MODEL"] = str(model_path.resolve())
    rows = []
    for sc in ("static", "dynamic", "high_traffic"):
        s, _, _ = rs.run(sc, "astar", speed=0.35, controller=algo)
        col = round(s.get("static_contact_s", 0.0) + s.get("person_front_s", 0.0) + s.get("person_rear_s", 0.0), 2)
        row = dict(
            variant=label,
            shield="ON" if shield else "OFF",
            scenario=sc,
            completed=f"{s['completed']}/{s['tasks']}",
            sim_s=round(s["sim_s"], 1),
            dist_m=round(s["distance_m"], 1),
            col_s=col,
            takeover_pct=round(s.get("takeover_pct", 0.0), 1),
        )
        rows.append(row)
        print(
            f"  [SIM] {label:24s} | shield={row['shield']:3s} | {sc:12s} | {row['completed']} | "
            f"{row['sim_s']:6.1f}s | {row['dist_m']:5.1f}m | col {row['col_s']:5.2f}s | tk {row['takeover_pct']:4.1f}%",
            flush=True,
        )
    return rows


def main() -> None:
    import argparse

    ap = argparse.ArgumentParser(description="RL algorithm & safety-shield ablation.")
    ap.add_argument("--eval-only", action="store_true", help="Skip training and evaluate saved tuned/ models.")
    args = ap.parse_args()

    t0 = time.time()
    if args.eval_only:
        trained = {}
        val_env_eval = HospitalRLEnv(speed=0.40, seed=VAL_HOLD_SEEDS[0], proximity_penalty=True)
        q_tab = np.load(TUNED_DIR / "tabular_q.npy")
        trained["tabular_q"] = dict(
            val_hold=_eval_act_fn(
                lambda o, rok: ddqn_action_to_vw(int(np.argmax(q_tab[_discretize_obs(o)])), 0.40, rear_ok=rok),
                0.40,
                VAL_HOLD_SEEDS,
                val_env_eval,
            )
        )
        for name, algo in (("ddqn_v3_lab7", "ddqn"), ("ddqn_v3_safe", "ddqn"), ("ppo_v3_optuna", "ppo")):
            pol = RLPolicyController(algo, speed=0.40, model_path=str(TUNED_DIR / f"{name}.npz"))
            trained[name] = dict(
                val_hold=_eval_act_fn(lambda o, rok, p=pol: p.act_from_obs(o, rear_ok=rok), 0.40, VAL_HOLD_SEEDS, val_env_eval)
            )
    else:
        print("Training 4 RL variants in parallel on fixed 72-ray env (8-action DDQN + timeout bootstrap + live rear_ok)...", flush=True)
        with ProcessPoolExecutor(max_workers=4) as pool:
            trained = {r["name"]: r for r in pool.map(_train_dispatch, ["tabular_q", "ddqn_v3_lab7", "ddqn_v3_safe", "ppo_v3_optuna"])}

    # Evaluate baselines on same 72-ray Val-Holdout
    val_env = HospitalRLEnv(speed=0.40, seed=VAL_HOLD_SEEDS[0], proximity_penalty=True)
    val_summary = []
    for name, algo, path in (
        ("ddqn_baseline (7-act)", "ddqn", BASELINE_DIR / "bemo_ddqn.npz"),
        ("ppo_baseline (128)", "ppo", BASELINE_DIR / "bemo_ppo.npz"),
        ("ppo_optuna_v2 (64)", "ppo", MODELS_DIR / "bemo_ppo.npz"),
    ):
        pol = RLPolicyController(algo, speed=0.40, model_path=str(path))
        vh = _eval_act_fn(lambda o, rok, p=pol: p.act_from_obs(o, rear_ok=rok), 0.40, VAL_HOLD_SEEDS, val_env)
        val_summary.append((name, vh))
    for k in ("tabular_q", "ddqn_v3_lab7", "ddqn_v3_safe", "ppo_v3_optuna"):
        val_summary.append((k, trained[k]["val_hold"]))

    print("\nRunning full run_scenarios.py ablation matrix (Raw shield=OFF vs Hybrid Shielded shield=ON)...", flush=True)
    sim_rows: list[dict] = []
    cases = [
        ("1. Lab7 DDQN (8-act)", "ddqn", TUNED_DIR / "ddqn_v3_lab7.npz", False),
        ("1b. Lab7 DDQN + Shield", "ddqn", TUNED_DIR / "ddqn_v3_lab7.npz", True),
        ("2. Safety DDQN (8-act)", "ddqn", TUNED_DIR / "ddqn_v3_safe.npz", False),
        ("3. Hybrid Shielded DDQN", "ddqn", TUNED_DIR / "ddqn_v3_safe.npz", True),
        ("Baseline DDQN Raw", "ddqn", BASELINE_DIR / "bemo_ddqn.npz", False),
        ("Baseline DDQN + Shield", "ddqn", BASELINE_DIR / "bemo_ddqn.npz", True),
        ("PPO Optuna v2 Raw", "ppo", MODELS_DIR / "bemo_ppo.npz", False),
        ("PPO Optuna v2 + Shield", "ppo", MODELS_DIR / "bemo_ppo.npz", True),
        ("PPO v3 Fixed Raw", "ppo", TUNED_DIR / "ppo_v3_optuna.npz", False),
        ("PPO v3 Fixed + Shield", "ppo", TUNED_DIR / "ppo_v3_optuna.npz", True),
    ]
    for label, algo, path, shield in cases:
        sim_rows.extend(_eval_sim_case(label, algo, path, shield))

    os.environ["BEMO_RL_SHIELD"] = "1"
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    with open(RESULTS_DIR / "rl_ablation.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(sim_rows[0].keys()))
        w.writeheader()
        w.writerows(sim_rows)

    md = [
        "# RL Algorithm & Safety-Shield Ablation (Tabular Q, Lab7 DDQN, Safety DDQN, Hybrid Shielded DDQN, PPO)",
        "",
        "Fixes applied to all `v3` trainers: (1) restored safe reverse as action 7 in `DDQN_ACTIONS` (backwards-compatible with 7-action `baseline/bemo_ddqn.npz`), (2) Lab 7 `terminated` vs `truncated` timeout bootstrapping, (3) live `rear_ok` gating during training, (4) 72-ray front LiDAR in `HospitalRLEnv`.",
        "",
        "## 1. Fresh Val-Holdout (30 Unseen Episodes, Raw Policy Without Shield)",
        "",
        "| Model | Val-Holdout Success % | Val-Holdout Collision % | Mean Return | Val Score |",
        "|---|---:|---:|---:|---:|",
    ]
    for name, vh in val_summary:
        md.append(f"| `{name}` | {vh['succ_pct']:.1f}% | {vh['col_pct']:.1f}% | {vh['mean_ret']:.2f} | **{vh['score']:.2f}** |")

    md.extend(
        [
            "",
            "## 2. Full Simulator Ablation (`run_scenarios.py`, 180-Ray LiDAR)",
            "",
            "| Variant | Runtime Shield | Scenario | Completed | Sim Time (s) | Distance (m) | Collision (s) | Pursuit Takeover (%) |",
            "|---|---|---|---:|---:|---:|---:|---:|",
        ]
    )
    for r in sim_rows:
        md.append(
            f"| `{r['variant']}` | {r['shield']} | `{r['scenario']}` | {r['completed']} | "
            f"{r['sim_s']:.1f} | {r['dist_m']:.1f} | {r['col_s']:.2f} | {r['takeover_pct']:.1f} |"
        )
    md.append("")
    md.append(f"Total wall-clock time: `{time.time() - t0:.1f}s`. Raw CSV: `results/rl_ablation.csv`.")
    (RESULTS_DIR / "RL_ABLATION.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\nDone in {time.time() - t0:.1f}s -> results/RL_ABLATION.md", flush=True)


if __name__ == "__main__":
    main()
