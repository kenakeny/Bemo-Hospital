#!/usr/bin/env python3
"""Hyperparameter tuning for BEMO Double DQN and PPO on a held-out validation split.

Evaluates the saved baseline models (src/bemo_control/models/baseline/) and a grid of
DDQN + PPO hyperparameter configs on 30 fixed held-out HospitalRLEnv episodes
(10 static, 10 dynamic, 10 high_traffic; seeds 1000..1029). Candidates are saved under
src/bemo_control/models/tuned/ so baseline/ is never overwritten.
"""

from __future__ import annotations

import argparse
import csv
import math
import sys
import time
from concurrent.futures import ProcessPoolExecutor, as_completed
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

from rl_env import HospitalRLEnv  # noqa: E402
from robot_workshop.rl_policy import (  # noqa: E402
    NUM_DDQN_ACTIONS,
    OBS_DIM,
    RLPolicyController,
    ddqn_action_to_vw,
    ppo_action_to_vw,
)
from train_rl import DDQNNet, PPOActorCritic, ReplayBuffer, export_npz  # noqa: E402

BASELINE_DIR = ROOT / "src" / "bemo_control" / "models" / "baseline"
TUNED_DIR = ROOT / "src" / "bemo_control" / "models" / "tuned"
RESULTS_DIR = ROOT / "results"

VAL_MODES = ("static",) * 10 + ("dynamic",) * 10 + ("high_traffic",) * 10
VAL_SEEDS = tuple(1000 + i for i in range(len(VAL_MODES)))

DDQN_GRID = [
    dict(name="ddqn_lr1e4", lr=1e-4, tau=0.005, hard_sync=0, batch_size=128, train_freq=4),
    dict(name="ddqn_lr5e4_tau01", lr=5e-4, tau=0.01, hard_sync=0, batch_size=128, train_freq=4),
    dict(name="ddqn_batch64_tf2", lr=3e-4, tau=0.005, hard_sync=0, batch_size=64, train_freq=2),
    dict(name="ddqn_hard500", lr=3e-4, tau=0.0, hard_sync=500, batch_size=128, train_freq=4),
]

PPO_GRID = [
    dict(name="ppo_lr1e4", lr=1e-4, ent_coef=0.005, clip_eps=0.20, epochs=10),
    dict(name="ppo_ent001", lr=3e-4, ent_coef=0.001, clip_eps=0.20, epochs=10),
    dict(name="ppo_clip015_ep6", lr=3e-4, ent_coef=0.005, clip_eps=0.15, epochs=6),
    dict(name="ppo_lr5e4_ep8", lr=5e-4, ent_coef=0.003, clip_eps=0.20, epochs=8),
]


def evaluate_policy(algo: str, npz_path: Path, speed: float = 0.40) -> dict:
    """Evaluate a saved .npz policy deterministically on the 30 held-out validation episodes."""
    if not npz_path.is_file():
        raise FileNotFoundError(f"Policy file missing: {npz_path}")
    policy = RLPolicyController(algo, speed=speed, model_path=str(npz_path))
    env = HospitalRLEnv(speed=speed, seed=VAL_SEEDS[0])

    successes = 0
    collisions = 0
    returns: list[float] = []
    steps_list: list[int] = []

    for mode, seed in zip(VAL_MODES, VAL_SEEDS):
        env.rng = np.random.default_rng(seed)
        obs = env.reset(scenario_mode=mode)
        policy.prev_v = 0.0
        ep_ret = 0.0
        ep_len = 0
        outcome = "timeout"
        while True:
            v, w = policy.act_from_obs(obs, rear_ok=True)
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

    n = len(VAL_SEEDS)
    assert len(returns) == n, f"Expected {n} validation episodes, got {len(returns)}"
    succ_pct = 100.0 * successes / n
    col_pct = 100.0 * collisions / n
    mean_ret = float(np.mean(returns))
    mean_steps = float(np.mean(steps_list))
    score = succ_pct - 0.5 * col_pct + 0.1 * mean_ret
    return dict(
        val_succ_pct=round(succ_pct, 1),
        val_col_pct=round(col_pct, 1),
        val_mean_ret=round(mean_ret, 2),
        val_mean_steps=round(mean_steps, 1),
        val_score=round(score, 2),
    )


def _train_ddqn_cfg(cfg: dict, episodes: int, speed: float, seed: int, device_str: str) -> dict:
    torch.set_num_threads(2)
    device = torch.device(device_str)
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    env = HospitalRLEnv(speed=speed, seed=seed)

    online = DDQNNet().to(device)
    target = DDQNNet().to(device)
    target.load_state_dict(online.state_dict())
    opt = torch.optim.Adam(online.parameters(), lr=cfg["lr"])
    buf = ReplayBuffer(50_000, OBS_DIM)

    gamma = 0.99
    tau = cfg["tau"]
    hard_sync = cfg["hard_sync"]
    batch_size = cfg["batch_size"]
    train_freq = cfg["train_freq"]
    warmup = 1000
    decay_eps = max(1, int(0.60 * episodes))

    out_pt = TUNED_DIR / f"{cfg['name']}.pt"
    out_npz = TUNED_DIR / f"{cfg['name']}.npz"
    TUNED_DIR.mkdir(parents=True, exist_ok=True)

    recent_hist: list[tuple[int, int, float]] = []
    best_train_score = -1e9
    total_steps = 0
    grad_steps = 0
    t0 = time.time()

    for ep in range(1, episodes + 1):
        obs = env.reset()
        eps = max(0.05, 1.0 - 0.95 * (ep - 1) / decay_eps)
        ep_ret = 0.0
        outcome = "timeout"

        while True:
            if rng.random() < eps:
                action = int(rng.integers(NUM_DDQN_ACTIONS))
            else:
                with torch.no_grad():
                    q = online(torch.from_numpy(obs).unsqueeze(0).to(device))
                    action = int(q.argmax(dim=1).item())

            v, w = ddqn_action_to_vw(action, speed, rear_ok=True)
            next_obs, rew, done, info = env.step(v, w)
            buf.push(obs, action, rew, next_obs, done)
            obs = next_obs
            ep_ret += rew
            total_steps += 1

            if buf.size >= warmup and total_steps % train_freq == 0:
                s, a, r, s2, d = buf.sample(batch_size, rng, device)
                q_pred = online(s).gather(1, a.unsqueeze(1)).squeeze(1)
                with torch.no_grad():
                    next_a = online(s2).argmax(dim=1, keepdim=True)
                    q_next = target(s2).gather(1, next_a).squeeze(1)
                    y = r + gamma * (1.0 - d) * q_next
                loss = F.smooth_l1_loss(q_pred, y)
                opt.zero_grad()
                loss.backward()
                nn.utils.clip_grad_norm_(online.parameters(), 1.0)
                opt.step()
                grad_steps += 1

                if hard_sync > 0:
                    if grad_steps % hard_sync == 0:
                        target.load_state_dict(online.state_dict())
                else:
                    with torch.no_grad():
                        for tp, op in zip(target.parameters(), online.parameters()):
                            tp.data.mul_(1.0 - tau).add_(tau * op.data)

            if done:
                outcome = info["outcome"]
                break

        recent_hist.append((int(outcome == "success"), int(outcome == "collision"), ep_ret))
        if ep >= 50 and ep % 25 == 0:
            win = recent_hist[-50:]
            sr = sum(x[0] for x in win) / len(win)
            cr = sum(x[1] for x in win) / len(win)
            mr = sum(x[2] for x in win) / len(win)
            score = sr * 100.0 - cr * 50.0 + 0.1 * mr
            if score >= best_train_score:
                best_train_score = score
                torch.save(online.state_dict(), out_pt)
                export_npz(out_npz, (online.fc0, online.fc1, online.fc2))

    if not out_npz.is_file():
        torch.save(online.state_dict(), out_pt)
        export_npz(out_npz, (online.fc0, online.fc1, online.fc2))

    wall_s = round(time.time() - t0, 1)
    val = evaluate_policy("ddqn", out_npz, speed=speed)
    params = f"lr={cfg['lr']}, tau={tau}, hard={hard_sync}, bs={batch_size}, tf={train_freq}"
    return dict(algo="ddqn", name=cfg["name"], params=params, device=device_str, wall_s=wall_s, **val)


def _train_ppo_cfg(cfg: dict, total_steps_budget: int, speed: float, seed: int, device_str: str) -> dict:
    torch.set_num_threads(2)
    device = torch.device(device_str)
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    env = HospitalRLEnv(speed=speed, seed=seed + 100)

    net = PPOActorCritic().to(device)
    opt = torch.optim.Adam(net.parameters(), lr=cfg["lr"])

    rollout_len = 2048
    epochs = cfg["epochs"]
    minibatch = 256
    gamma = 0.99
    lam = 0.95
    clip_eps = cfg["clip_eps"]
    ent_coef = cfg["ent_coef"]

    out_pt = TUNED_DIR / f"{cfg['name']}.pt"
    out_npz = TUNED_DIR / f"{cfg['name']}.npz"
    TUNED_DIR.mkdir(parents=True, exist_ok=True)

    obs = env.reset()
    ep_ret = 0.0
    best_train_score = -1e9
    recent_hist: list[tuple[int, int, float]] = []
    t0 = time.time()

    s_buf = np.zeros((rollout_len, OBS_DIM), dtype=np.float32)
    a_buf = np.zeros((rollout_len, 2), dtype=np.float32)
    lp_buf = np.zeros(rollout_len, dtype=np.float32)
    r_buf = np.zeros(rollout_len, dtype=np.float32)
    d_buf = np.zeros(rollout_len, dtype=np.float32)
    v_buf = np.zeros(rollout_len, dtype=np.float32)

    n_updates = max(1, math.ceil(total_steps_budget / rollout_len))
    for _ in range(n_updates):
        for i in range(rollout_len):
            s_t = torch.from_numpy(obs).unsqueeze(0).to(device)
            with torch.no_grad():
                dist = net.dist(s_t)
                act = dist.sample()
                lp = dist.log_prob(act).sum(dim=-1)
                val = net.critic(s_t)
            act_np = act.squeeze(0).cpu().numpy()
            v_cmd, w_cmd = ppo_action_to_vw(act_np, speed, rear_ok=True)
            next_obs, rew, done, info = env.step(v_cmd, w_cmd)

            s_buf[i] = obs
            a_buf[i] = act_np
            lp_buf[i] = float(lp.item())
            r_buf[i] = rew
            d_buf[i] = 1.0 if done else 0.0
            v_buf[i] = float(val.item())
            ep_ret += rew
            obs = next_obs

            if done:
                outcome = info["outcome"]
                recent_hist.append((int(outcome == "success"), int(outcome == "collision"), ep_ret))
                obs = env.reset()
                ep_ret = 0.0

        with torch.no_grad():
            last_val = float(net.critic(torch.from_numpy(obs).unsqueeze(0).to(device)).item())
        adv = np.zeros(rollout_len, dtype=np.float32)
        gae = 0.0
        for i in reversed(range(rollout_len)):
            next_v = last_val if i == rollout_len - 1 else v_buf[i + 1]
            mask = 1.0 - d_buf[i]
            delta = r_buf[i] + gamma * next_v * mask - v_buf[i]
            gae = delta + gamma * lam * mask * gae
            adv[i] = gae
        ret = adv + v_buf
        adv = (adv - adv.mean()) / (adv.std() + 1e-8)

        s_all = torch.from_numpy(s_buf).to(device)
        a_all = torch.from_numpy(a_buf).to(device)
        lp_all = torch.from_numpy(lp_buf).to(device)
        adv_all = torch.from_numpy(adv).to(device)
        ret_all = torch.from_numpy(ret).to(device)

        idx = np.arange(rollout_len)
        for _ in range(epochs):
            rng.shuffle(idx)
            for start in range(0, rollout_len, minibatch):
                mb = idx[start : start + minibatch]
                dist = net.dist(s_all[mb])
                new_lp = dist.log_prob(a_all[mb]).sum(dim=-1)
                ent = dist.entropy().sum(dim=-1).mean()
                ratio = torch.exp(new_lp - lp_all[mb])
                surr1 = ratio * adv_all[mb]
                surr2 = torch.clamp(ratio, 1.0 - clip_eps, 1.0 + clip_eps) * adv_all[mb]
                actor_loss = -torch.min(surr1, surr2).mean()
                critic_loss = F.mse_loss(net.critic(s_all[mb]), ret_all[mb])
                loss = actor_loss + 0.5 * critic_loss - ent_coef * ent
                opt.zero_grad()
                loss.backward()
                nn.utils.clip_grad_norm_(net.parameters(), 0.5)
                opt.step()

        if len(recent_hist) >= 30:
            win = recent_hist[-50:]
            sr = sum(x[0] for x in win) / len(win)
            cr = sum(x[1] for x in win) / len(win)
            mr = sum(x[2] for x in win) / len(win)
            score = sr * 100.0 - cr * 50.0 + 0.1 * mr
            if score >= best_train_score:
                best_train_score = score
                torch.save(net.state_dict(), out_pt)
                export_npz(out_npz, (net.a0, net.a1, net.a2))

    if not out_npz.is_file():
        torch.save(net.state_dict(), out_pt)
        export_npz(out_npz, (net.a0, net.a1, net.a2))

    wall_s = round(time.time() - t0, 1)
    val = evaluate_policy("ppo", out_npz, speed=speed)
    params = f"lr={cfg['lr']}, ent={ent_coef}, clip={clip_eps}, ep={epochs}"
    return dict(algo="ppo", name=cfg["name"], params=params, device=device_str, wall_s=wall_s, **val)


def _run_job(job: tuple) -> dict:
    algo, cfg, budget, speed, seed, device_str = job
    if algo == "ddqn":
        return _train_ddqn_cfg(cfg, budget, speed, seed, device_str)
    return _train_ppo_cfg(cfg, budget, speed, seed, device_str)


def _write_outputs(rows: list[dict]) -> None:
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    csv_path = RESULTS_DIR / "rl_tuning.csv"
    fieldnames = [
        "algo",
        "name",
        "params",
        "device",
        "wall_s",
        "val_succ_pct",
        "val_col_pct",
        "val_mean_ret",
        "val_mean_steps",
        "val_score",
    ]
    with open(csv_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=fieldnames)
        w.writeheader()
        w.writerows(rows)

    md_lines = [
        "# RL Hyperparameter Tuning (Held-Out Validation Split)",
        "",
        f"Evaluated on **{len(VAL_SEEDS)} fixed held-out episodes** "
        "(10 `static`, 10 `dynamic`, 10 `high_traffic`; seeds `1000..1029`), never seen during training "
        "and separate from the `benchmark_rl.py` test scenarios.",
        "",
        "Selection score: `val_score = val_succ_pct - 0.5 * val_col_pct + 0.1 * val_mean_ret`.",
        "",
    ]

    for algo, title in (("ddqn", "Double DQN"), ("ppo", "PPO")):
        sub = [r for r in rows if r["algo"] == algo]
        sub.sort(key=lambda r: r["val_score"], reverse=True)
        md_lines.extend(
            [
                f"## {title}",
                "",
                "| Model | Hyperparameters | Device | Train (s) | Val Success % | Val Collision % | Val Mean Return | Val Mean Steps | Val Score |",
                "|---|---|---|---:|---:|---:|---:|---:|---:|",
            ]
        )
        for r in sub:
            md_lines.append(
                f"| `{r['name']}` | `{r['params']}` | {r['device']} | {r['wall_s']} | "
                f"{r['val_succ_pct']:.1f}% | {r['val_col_pct']:.1f}% | {r['val_mean_ret']:.2f} | "
                f"{r['val_mean_steps']:.1f} | **{r['val_score']:.2f}** |"
            )
        md_lines.append("")

    md_lines.extend(
        [
            "## Limitations",
            "",
            "- Tuned candidates were trained for a shorter budget (700 DDQN episodes / 250k PPO steps) than the baseline (1,000 DDQN episodes / 350k PPO steps) to keep the grid under 15 minutes wall-clock; a single seed (`42`) was used per config.",
            "- Validation uses `HospitalRLEnv` (36-ray sector LiDAR, single route per episode), whereas final test evaluation uses `benchmark_rl.py` (180-ray LiDAR, multi-stop missions, wall_guard + Pure Pursuit fallback).",
            "",
        ]
    )
    (RESULTS_DIR / "RL_TUNING.md").write_text("\n".join(md_lines), encoding="utf-8")

    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(13, 4.8))
    for ax, (algo, title, color) in zip(
        axes, (("ddqn", "Double DQN (Held-Out Val)", "#0d9488"), ("ppo", "PPO (Held-Out Val)", "#ea580c"))
    ):
        sub = [r for r in rows if r["algo"] == algo]
        names = [r["name"] for r in sub]
        succ = [r["val_succ_pct"] for r in sub]
        col = [r["val_col_pct"] for r in sub]
        x = np.arange(len(names))
        ax.bar(x - 0.18, succ, 0.36, label="Success %", color=color)
        ax.bar(x + 0.18, col, 0.36, label="Collision %", color="#dc2626")
        ax.set_xticks(x)
        ax.set_xticklabels(names, rotation=22, ha="right", fontsize=8.5)
        ax.set_ylim(0, 108)
        ax.set_ylabel("Rate (%)")
        ax.set_title(title)
        ax.grid(True, axis="y", alpha=0.3)
        ax.legend()
    fig.suptitle("BEMO RL Hyperparameter Tuning — Baseline vs. Tuned Candidates", fontweight="bold")
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "rl_tuning_comparison.png", dpi=140)
    plt.close(fig)


def main() -> None:
    ap = argparse.ArgumentParser(description="Tune BEMO DDQN and PPO hyperparameters.")
    ap.add_argument("--ddqn-episodes", type=int, default=700)
    ap.add_argument("--ppo-steps", type=int, default=250_000)
    ap.add_argument("--speed", type=float, default=0.40)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--use-gpu-worker", action="store_true", help="Assign 1 worker to CUDA when available.")
    args = ap.parse_args()

    for fname in ("bemo_ddqn.npz", "bemo_ppo.npz"):
        if not (BASELINE_DIR / fname).is_file():
            raise FileNotFoundError(f"Missing baseline backup: {BASELINE_DIR / fname}")

    t_start = time.time()
    print("Evaluating saved unoptimized baseline models on 30 held-out episodes...", flush=True)
    rows: list[dict] = []
    for algo, fname, params in (
        ("ddqn", "bemo_ddqn.npz", "baseline (lr=3e-4, tau=0.005, bs=128, tf=4, 1000ep)"),
        ("ppo", "bemo_ppo.npz", "baseline (lr=3e-4, ent=0.005, clip=0.20, ep=10, 350k)"),
    ):
        val = evaluate_policy(algo, BASELINE_DIR / fname, speed=args.speed)
        row = dict(algo=algo, name=f"{algo}_baseline", params=params, device="saved", wall_s=0.0, **val)
        rows.append(row)
        print(
            f"  [BASE] {row['name']:18s} | succ {row['val_succ_pct']:5.1f}% | "
            f"col {row['val_col_pct']:4.1f}% | ret {row['val_mean_ret']:6.2f} | score {row['val_score']:6.2f}",
            flush=True,
        )

    has_cuda = torch.cuda.is_available() and args.use_gpu_worker
    jobs: list[tuple] = []
    for i, cfg in enumerate(DDQN_GRID):
        dev = "cuda" if (has_cuda and i == 0) else "cpu"
        jobs.append(("ddqn", cfg, args.ddqn_episodes, args.speed, args.seed, dev))
    for i, cfg in enumerate(PPO_GRID):
        dev = "cuda" if (has_cuda and i == 0) else "cpu"
        jobs.append(("ppo", cfg, args.ppo_steps, args.speed, args.seed, dev))

    print(
        f"Launching {len(jobs)} tuning runs across {args.workers} parallel workers "
        f"(CUDA worker: {has_cuda})...",
        flush=True,
    )
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        futs = [pool.submit(_run_job, j) for j in jobs]
        for fut in as_completed(futs):
            row = fut.result()
            rows.append(row)
            print(
                f"  [DONE] {row['name']:18s} ({row['device']:4s}, {row['wall_s']:5.1f}s) | "
                f"succ {row['val_succ_pct']:5.1f}% | col {row['val_col_pct']:4.1f}% | "
                f"ret {row['val_mean_ret']:6.2f} | score {row['val_score']:6.2f}",
                flush=True,
            )

    _write_outputs(rows)
    print(f"Finished all {len(jobs)} runs in {time.time() - t_start:.1f}s -> results/RL_TUNING.md", flush=True)


if __name__ == "__main__":
    main()
