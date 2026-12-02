#!/usr/bin/env python3
"""Train Double DQN and PPO local navigation controllers for BEMO in PyTorch.

Exports both PyTorch checkpoints (.pt) and pure-NumPy inference weights (.npz) to
src/bemo_control/models/, logs training metrics to results/rl_*_log.csv, and plots
comparison learning curves to results/rl_training_curves.png.
"""

from __future__ import annotations

import argparse
import csv
import math
import os
import sys
import time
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
    RL_MAX_SPEED,
    NUM_DDQN_ACTIONS,
    OBS_DIM,
    ddqn_action_to_vw,
    ppo_action_to_vw,
)

MODELS_DIR = ROOT / "src" / "bemo_control" / "models"
RESULTS_DIR = ROOT / "results"
DEFAULT_OUT_DIR = RESULTS_DIR / "rl_experiments"


# --------------------------------------------------------------------- networks
class DDQNNet(nn.Module):
    def __init__(self, obs_dim: int = OBS_DIM, n_actions: int = NUM_DDQN_ACTIONS, hidden: int = 128):
        super().__init__()
        self.fc0 = nn.Linear(obs_dim, hidden)
        self.fc1 = nn.Linear(hidden, hidden)
        self.fc2 = nn.Linear(hidden, n_actions)

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        h = F.relu(self.fc0(x))
        h = F.relu(self.fc1(h))
        return self.fc2(h)


class PPOActorCritic(nn.Module):
    def __init__(self, obs_dim: int = OBS_DIM, act_dim: int = 2, hidden: int = 128):
        super().__init__()
        self.a0 = nn.Linear(obs_dim, hidden)
        self.a1 = nn.Linear(hidden, hidden)
        self.a2 = nn.Linear(hidden, act_dim)
        self.log_std = nn.Parameter(torch.full((act_dim,), -0.4))

        self.c0 = nn.Linear(obs_dim, hidden)
        self.c1 = nn.Linear(hidden, hidden)
        self.c2 = nn.Linear(hidden, 1)

    def actor_mean(self, x: torch.Tensor) -> torch.Tensor:
        h = torch.tanh(self.a0(x))
        h = torch.tanh(self.a1(h))
        return self.a2(h)

    def critic(self, x: torch.Tensor) -> torch.Tensor:
        h = torch.tanh(self.c0(x))
        h = torch.tanh(self.c1(h))
        return self.c2(h).squeeze(-1)

    def dist(self, x: torch.Tensor) -> torch.distributions.Normal:
        mean = self.actor_mean(x)
        std = torch.exp(torch.clamp(self.log_std, -2.0, 0.5))
        return torch.distributions.Normal(mean, std)


def export_npz(path: Path, layers: tuple[nn.Linear, nn.Linear, nn.Linear]) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    np.savez(
        path,
        w0=layers[0].weight.detach().cpu().numpy().astype(np.float32),
        b0=layers[0].bias.detach().cpu().numpy().astype(np.float32),
        w1=layers[1].weight.detach().cpu().numpy().astype(np.float32),
        b1=layers[1].bias.detach().cpu().numpy().astype(np.float32),
        w2=layers[2].weight.detach().cpu().numpy().astype(np.float32),
        b2=layers[2].bias.detach().cpu().numpy().astype(np.float32),
    )


# ------------------------------------------------------------------ replay buf
class ReplayBuffer:
    def __init__(self, capacity: int, obs_dim: int):
        self.cap = capacity
        self.s = np.zeros((capacity, obs_dim), dtype=np.float32)
        self.a = np.zeros(capacity, dtype=np.int64)
        self.r = np.zeros(capacity, dtype=np.float32)
        self.s2 = np.zeros((capacity, obs_dim), dtype=np.float32)
        self.d = np.zeros(capacity, dtype=np.float32)
        self.pos = 0
        self.size = 0

    def push(self, s, a: int, r: float, s2, done: bool) -> None:
        i = self.pos
        self.s[i] = s
        self.a[i] = a
        self.r[i] = r
        self.s2[i] = s2
        self.d[i] = 1.0 if done else 0.0
        self.pos = (i + 1) % self.cap
        self.size = min(self.size + 1, self.cap)

    def sample(self, batch_size: int, rng: np.random.Generator, device: torch.device):
        idx = rng.integers(0, self.size, size=batch_size)
        return (
            torch.from_numpy(self.s[idx]).to(device),
            torch.from_numpy(self.a[idx]).to(device),
            torch.from_numpy(self.r[idx]).to(device),
            torch.from_numpy(self.s2[idx]).to(device),
            torch.from_numpy(self.d[idx]).to(device),
        )


# ------------------------------------------------------------------- Double DQN
def train_ddqn(
    episodes: int,
    speed: float,
    seed: int,
    device: torch.device,
    out_dir: Path = DEFAULT_OUT_DIR,
) -> list[dict]:
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    env = HospitalRLEnv(speed=speed, seed=seed)

    online = DDQNNet().to(device)
    target = DDQNNet().to(device)
    target.load_state_dict(online.state_dict())
    opt = torch.optim.Adam(online.parameters(), lr=3e-4)
    buf = ReplayBuffer(50_000, OBS_DIM)

    gamma = 0.99
    tau = 0.005
    batch_size = 128
    train_freq = 4
    warmup = 1000
    decay_eps = max(1, int(0.60 * episodes))

    log_rows: list[dict] = []
    best_score = -1e9
    saved = False
    total_steps = 0
    t0 = time.time()

    for ep in range(1, episodes + 1):
        obs = env.reset()
        eps = max(0.05, 1.0 - 0.95 * (ep - 1) / decay_eps)
        ep_ret = 0.0
        ep_len = 0
        outcome = "timeout"

        while True:
            if rng.random() < eps:
                action = int(rng.integers(NUM_DDQN_ACTIONS))
            else:
                with torch.no_grad():
                    q = online(torch.from_numpy(obs).unsqueeze(0).to(device))
                    action = int(q.argmax(dim=1).item())

            v, w = ddqn_action_to_vw(action, speed, rear_ok=env.last_rear_ok)
            next_obs, rew, done, info = env.step(v, w)
            buf.push(obs, action, rew, next_obs, info["terminated"])
            obs = next_obs
            ep_ret += rew
            ep_len += 1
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

                with torch.no_grad():
                    for tp, op in zip(target.parameters(), online.parameters()):
                        tp.data.mul_(1.0 - tau).add_(tau * op.data)

            if done:
                outcome = info["outcome"]
                break

        log_rows.append(
            dict(
                episode=ep,
                steps=total_steps,
                return_val=round(ep_ret, 3),
                length=ep_len,
                success=1 if outcome == "success" else 0,
                collision=1 if outcome == "collision" else 0,
                epsilon=round(eps, 3),
                wall_s=round(time.time() - t0, 1),
            )
        )

        if ep >= 50 and ep % 25 == 0:
            recent = log_rows[-50:]
            sr = sum(r["success"] for r in recent) / len(recent)
            cr = sum(r["collision"] for r in recent) / len(recent)
            mr = sum(r["return_val"] for r in recent) / len(recent)
            score = sr * 100.0 - cr * 50.0 + 0.1 * mr
            if score >= best_score:
                best_score = score
                out_dir.mkdir(parents=True, exist_ok=True)
                torch.save(online.state_dict(), out_dir / "bemo_ddqn.pt")
                export_npz(out_dir / "bemo_ddqn.npz", (online.fc0, online.fc1, online.fc2))
                saved = True
            if ep % 100 == 0 or ep == episodes:
                print(
                    f"[DDQN] ep {ep:4d}/{episodes} | steps {total_steps:7d} | "
                    f"ret {mr:6.1f} | succ {sr*100:5.1f}% | col {cr*100:4.1f}% | "
                    f"eps {eps:.2f} | {time.time() - t0:.1f}s",
                    flush=True,
                )

    if not saved:
        out_dir.mkdir(parents=True, exist_ok=True)
        torch.save(online.state_dict(), out_dir / "bemo_ddqn.pt")
        export_npz(out_dir / "bemo_ddqn.npz", (online.fc0, online.fc1, online.fc2))
    _write_csv(RESULTS_DIR / "rl_ddqn_log.csv", log_rows)
    return log_rows


# ------------------------------------------------------------------------- PPO
def train_ppo(
    total_steps_budget: int,
    speed: float,
    seed: int,
    device: torch.device,
    out_dir: Path = DEFAULT_OUT_DIR,
) -> list[dict]:
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    env = HospitalRLEnv(speed=speed, seed=seed + 100)

    net = PPOActorCritic().to(device)
    opt = torch.optim.Adam(net.parameters(), lr=3e-4)

    rollout_len = 2048
    epochs = 10
    minibatch = 256
    gamma = 0.99
    lam = 0.95
    clip_eps = 0.20

    obs = env.reset()
    ep_ret = 0.0
    ep_len = 0
    ep_num = 0
    steps_done = 0
    best_score = -1e9
    saved = False
    log_rows: list[dict] = []
    t0 = time.time()

    s_buf = np.zeros((rollout_len, OBS_DIM), dtype=np.float32)
    a_buf = np.zeros((rollout_len, 2), dtype=np.float32)
    lp_buf = np.zeros(rollout_len, dtype=np.float32)
    r_buf = np.zeros(rollout_len, dtype=np.float32)
    d_buf = np.zeros(rollout_len, dtype=np.float32)
    t_buf = np.zeros(rollout_len, dtype=np.float32)
    v_buf = np.zeros(rollout_len, dtype=np.float32)
    tv_buf = np.zeros(rollout_len, dtype=np.float32)

    n_updates = max(1, math.ceil(total_steps_budget / rollout_len))
    for upd in range(1, n_updates + 1):
        for i in range(rollout_len):
            s_t = torch.from_numpy(obs).unsqueeze(0).to(device)
            with torch.no_grad():
                dist = net.dist(s_t)
                act = dist.sample()
                lp = dist.log_prob(act).sum(dim=-1)
                val = net.critic(s_t)
            act_np = act.squeeze(0).cpu().numpy()
            v_cmd, w_cmd = ppo_action_to_vw(act_np, speed, rear_ok=env.last_rear_ok)
            next_obs, rew, done, info = env.step(v_cmd, w_cmd)

            s_buf[i] = obs
            a_buf[i] = act_np
            lp_buf[i] = float(lp.item())
            r_buf[i] = rew
            d_buf[i] = 1.0 if done else 0.0
            t_buf[i] = 1.0 if info["terminated"] else 0.0
            v_buf[i] = float(val.item())
            if info["truncated"]:
                with torch.no_grad():
                    tv_buf[i] = float(net.critic(torch.from_numpy(next_obs).unsqueeze(0).to(device)).item())
            else:
                tv_buf[i] = 0.0

            ep_ret += rew
            ep_len += 1
            steps_done += 1
            obs = next_obs

            if done:
                ep_num += 1
                outcome = info["outcome"]
                log_rows.append(
                    dict(
                        episode=ep_num,
                        steps=steps_done,
                        return_val=round(ep_ret, 3),
                        length=ep_len,
                        success=1 if outcome == "success" else 0,
                        collision=1 if outcome == "collision" else 0,
                        epsilon=0.0,
                        wall_s=round(time.time() - t0, 1),
                    )
                )
                obs = env.reset()
                ep_ret = 0.0
                ep_len = 0

        # Compute GAE
        with torch.no_grad():
            last_val = float(net.critic(torch.from_numpy(obs).unsqueeze(0).to(device)).item())
        adv = np.zeros(rollout_len, dtype=np.float32)
        gae = 0.0
        for i in reversed(range(rollout_len)):
            next_v = last_val if i == rollout_len - 1 else v_buf[i + 1]
            if d_buf[i] > 0.5 and t_buf[i] < 0.5:
                next_v = tv_buf[i]
            boot_mask = 1.0 - t_buf[i]
            trace_mask = 1.0 - d_buf[i]
            delta = r_buf[i] + gamma * next_v * boot_mask - v_buf[i]
            gae = delta + gamma * lam * trace_mask * gae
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
                loss = actor_loss + 0.5 * critic_loss - 0.005 * ent
                opt.zero_grad()
                loss.backward()
                nn.utils.clip_grad_norm_(net.parameters(), 0.5)
                opt.step()

        if len(log_rows) >= 30:
            recent = log_rows[-50:]
            sr = sum(r["success"] for r in recent) / len(recent)
            cr = sum(r["collision"] for r in recent) / len(recent)
            mr = sum(r["return_val"] for r in recent) / len(recent)
            score = sr * 100.0 - cr * 50.0 + 0.1 * mr
            if score >= best_score:
                best_score = score
                out_dir.mkdir(parents=True, exist_ok=True)
                torch.save(net.state_dict(), out_dir / "bemo_ppo.pt")
                export_npz(out_dir / "bemo_ppo.npz", (net.a0, net.a1, net.a2))
                saved = True
            if upd % 10 == 0 or upd == n_updates:
                print(
                    f"[PPO ] upd {upd:4d}/{n_updates} | steps {steps_done:7d} | "
                    f"ret {mr:6.1f} | succ {sr*100:5.1f}% | col {cr*100:4.1f}% | "
                    f"{time.time() - t0:.1f}s",
                    flush=True,
                )

    if not saved:
        out_dir.mkdir(parents=True, exist_ok=True)
        torch.save(net.state_dict(), out_dir / "bemo_ppo.pt")
        export_npz(out_dir / "bemo_ppo.npz", (net.a0, net.a1, net.a2))
    _write_csv(RESULTS_DIR / "rl_ppo_log.csv", log_rows)
    return log_rows


# -------------------------------------------------------------- logging & plot
def _write_csv(path: Path, rows: list[dict]) -> None:
    if not rows:
        return
    path.parent.mkdir(parents=True, exist_ok=True)
    with open(path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(rows[0].keys()))
        w.writeheader()
        w.writerows(rows)


def _rolling(vals: list[float], win: int = 50) -> np.ndarray:
    arr = np.asarray(vals, dtype=np.float64)
    if len(arr) == 0:
        return arr
    out = np.empty_like(arr)
    for i in range(len(arr)):
        out[i] = arr[max(0, i - win + 1) : i + 1].mean()
    return out


def plot_curves(ddqn_rows: list[dict] | None, ppo_rows: list[dict] | None) -> Path:
    import matplotlib
    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    fig, axes = plt.subplots(1, 3, figsize=(15, 4.5))
    series = []
    if ddqn_rows:
        series.append(("Double DQN (Discrete)", ddqn_rows, "#0d9488"))
    if ppo_rows:
        series.append(("PPO (Continuous)", ppo_rows, "#ea580c"))

    for label, rows, color in series:
        steps = np.array([r["steps"] for r in rows]) / 1000.0
        axes[0].plot(steps, _rolling([r["return_val"] for r in rows]), label=label, color=color, lw=2)
        axes[1].plot(steps, _rolling([r["success"] * 100.0 for r in rows]), label=label, color=color, lw=2)
        axes[2].plot(steps, _rolling([r["collision"] * 100.0 for r in rows]), label=label, color=color, lw=2)

    axes[0].set_title("Rolling Episode Return (50-ep)")
    axes[0].set_ylabel("Return")
    axes[1].set_title("Rolling Success Rate (%)")
    axes[1].set_ylabel("Success %")
    axes[1].set_ylim(-5, 105)
    axes[2].set_title("Rolling Collision Rate (%)")
    axes[2].set_ylabel("Collision %")
    axes[2].set_ylim(-5, 105)
    for ax in axes:
        ax.set_xlabel("Environment Steps (k)")
        ax.grid(True, alpha=0.3)
        ax.legend()

    out_path = RESULTS_DIR / "rl_training_curves.png"
    fig.suptitle("BEMO Phase 3 RL Training: Double DQN vs. PPO", fontsize=13, fontweight="bold")
    fig.tight_layout()
    fig.savefig(out_path, dpi=140)
    plt.close(fig)
    return out_path


def _read_csv(path: Path) -> list[dict] | None:
    if not path.is_file():
        return None
    with open(path, newline="") as f:
        rows = []
        for r in csv.DictReader(f):
            rows.append({k: float(v) for k, v in r.items()})
    return rows or None


def main() -> None:
    ap = argparse.ArgumentParser(description="Train BEMO Double DQN and PPO controllers.")
    ap.add_argument("--algo", choices=("ddqn", "ppo", "both"), default="both")
    ap.add_argument("--ddqn-episodes", type=int, default=800)
    ap.add_argument("--ppo-steps", type=int, default=400_000)
    ap.add_argument("--speed", type=float, default=RL_MAX_SPEED)
    ap.add_argument("--seed", type=int, default=42)
    ap.add_argument("--device", choices=("auto", "cuda", "cpu"), default="auto")
    ap.add_argument(
        "--out-dir",
        type=Path,
        default=DEFAULT_OUT_DIR,
        help="Directory for trained checkpoints (defaults to results/rl_experiments to protect packaged models).",
    )
    ap.add_argument(
        "--promote",
        action="store_true",
        help="Explicitly write checkpoints into src/bemo_control/models (overwrites active demo models).",
    )
    args = ap.parse_args()

    out_dir = MODELS_DIR if args.promote else args.out_dir
    if args.device == "auto":
        device = torch.device("cuda" if torch.cuda.is_available() else "cpu")
    else:
        device = torch.device(args.device)
    print(f"Training on device: {device} | output dir: {out_dir}", flush=True)

    ddqn_rows = (
        train_ddqn(args.ddqn_episodes, args.speed, args.seed, device, out_dir=out_dir)
        if args.algo in ("ddqn", "both")
        else _read_csv(RESULTS_DIR / "rl_ddqn_log.csv")
    )
    ppo_rows = (
        train_ppo(args.ppo_steps, args.speed, args.seed, device, out_dir=out_dir)
        if args.algo in ("ppo", "both")
        else _read_csv(RESULTS_DIR / "rl_ppo_log.csv")
    )
    plot_path = plot_curves(ddqn_rows, ppo_rows)
    print(f"Saved training curves to {plot_path}", flush=True)


if __name__ == "__main__":
    main()
