#!/usr/bin/env python3
"""Focused Optuna TPE + MedianPruner tuning for BEMO Double DQN.

Explores loss function (Huber beta=1.0 / beta=0.5 / MSE), n-step returns (1 vs 3),
cosine LR annealing, target Polyak tau, gamma, batch size, width (128/256), and
hidden depth (2 vs 3 hidden layers). Retrains top 2 trials at 1200 episodes and
evaluates on Val-Opt, fresh Val-Holdout, and full run_scenarios.py test suite.
Never modifies src/bemo_control/models/baseline/.
"""

from __future__ import annotations

import argparse
import csv
import math
import os
import sys
import time
from collections import deque
from concurrent.futures import ProcessPoolExecutor
from pathlib import Path

import numpy as np
import optuna
import torch
import torch.nn as nn
import torch.nn.functional as F

optuna.logging.set_verbosity(optuna.logging.WARNING)

HERE = Path(__file__).resolve().parent
ROOT = HERE.parent
for p in (str(ROOT / "src" / "robot_workshop"), str(ROOT / "src" / "hospital_obstacles"), str(HERE)):
    if p not in sys.path:
        sys.path.insert(0, p)

from optuna_tune_rl import VAL_HOLD_SEEDS, VAL_OPT_SEEDS, _eval_actor_fn, evaluate_npz  # noqa: E402
from rl_env import HospitalRLEnv  # noqa: E402
from robot_workshop.rl_policy import NUM_DDQN_ACTIONS, OBS_DIM, ddqn_action_to_vw  # noqa: E402
from train_rl import ReplayBuffer  # noqa: E402

BASELINE_DDQN = ROOT / "src" / "bemo_control" / "models" / "baseline" / "bemo_ddqn.npz"
TUNED_DIR = ROOT / "src" / "bemo_control" / "models" / "tuned"
RESULTS_DIR = ROOT / "results"
DB_PATH = RESULTS_DIR / "optuna_ddqn_v2.db"


class FlexDDQNNet(nn.Module):
    def __init__(self, obs_dim: int = OBS_DIM, n_actions: int = NUM_DDQN_ACTIONS, hidden: int = 128, n_layers: int = 2):
        super().__init__()
        dims = [obs_dim] + [hidden] * n_layers + [n_actions]
        self.layers = nn.ModuleList([nn.Linear(dims[i], dims[i + 1]) for i in range(len(dims) - 1)])

    def forward(self, x: torch.Tensor) -> torch.Tensor:
        h = x
        for i, layer in enumerate(self.layers):
            h = layer(h)
            if i < len(self.layers) - 1:
                h = F.relu(h)
        return h


def export_flex_npz(path: Path, net: FlexDDQNNet) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    arrays = {}
    for i, layer in enumerate(net.layers):
        arrays[f"w{i}"] = layer.weight.detach().cpu().numpy().astype(np.float32)
        arrays[f"b{i}"] = layer.bias.detach().cpu().numpy().astype(np.float32)
    np.savez(path, **arrays)


def _compute_loss(q_pred: torch.Tensor, target: torch.Tensor, loss_fn: str) -> torch.Tensor:
    if loss_fn == "mse":
        return F.mse_loss(q_pred, target)
    if loss_fn == "huber_0.5":
        return F.smooth_l1_loss(q_pred, target, beta=0.5)
    return F.smooth_l1_loss(q_pred, target, beta=1.0)


def _train_ddqn_v2(
    params: dict,
    episodes: int,
    speed: float,
    seed: int,
    eval_every: int,
    trial: optuna.Trial | None = None,
    save_stem: Path | None = None,
) -> tuple[float, dict]:
    torch.set_num_threads(2)
    device = torch.device("cpu")
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    env = HospitalRLEnv(speed=speed, seed=seed)
    val_env = HospitalRLEnv(speed=speed, seed=VAL_OPT_SEEDS[0])

    hidden = int(params["hidden"])
    n_layers = int(params["n_layers"])
    online = FlexDDQNNet(hidden=hidden, n_layers=n_layers).to(device)
    target = FlexDDQNNet(hidden=hidden, n_layers=n_layers).to(device)
    target.load_state_dict(online.state_dict())

    base_lr = float(params["lr"])
    opt = torch.optim.Adam(online.parameters(), lr=base_lr)
    lr_decay = bool(params["lr_decay"])
    loss_fn = str(params["loss_fn"])
    n_step = int(params["n_step"])
    gamma = float(params["gamma"])
    gamma_n = gamma**n_step
    tau = float(params["tau"])
    batch_size = int(params["batch_size"])
    train_freq = 4
    warmup = 1000
    decay_eps = max(1, int(0.60 * episodes))

    buf = ReplayBuffer(50_000, OBS_DIM)
    best_val = dict(succ_pct=0.0, col_pct=100.0, mean_ret=-100.0, mean_steps=450.0, score=-1e9)
    total_steps = 0

    def _val_act(obs: np.ndarray) -> tuple[float, float]:
        with torch.no_grad():
            a = int(online(torch.from_numpy(obs).unsqueeze(0)).argmax(dim=1).item())
        return ddqn_action_to_vw(a, speed, rear_ok=True)

    for ep in range(1, episodes + 1):
        if lr_decay:
            frac = (ep - 1) / max(1, episodes - 1)
            lr_now = base_lr * (0.1 + 0.9 * 0.5 * (1.0 + math.cos(math.pi * frac)))
            for pg in opt.param_groups:
                pg["lr"] = lr_now

        obs = env.reset()
        eps = max(0.05, 1.0 - 0.95 * (ep - 1) / decay_eps)
        n_q: deque = deque()

        while True:
            if rng.random() < eps:
                action = int(rng.integers(NUM_DDQN_ACTIONS))
            else:
                with torch.no_grad():
                    action = int(online(torch.from_numpy(obs).unsqueeze(0)).argmax(dim=1).item())

            v, w = ddqn_action_to_vw(action, speed, rear_ok=True)
            next_obs, rew, done, _ = env.step(v, w)
            n_q.append((obs, action, rew, next_obs, done))

            if len(n_q) == n_step:
                R = 0.0
                for k, (_, _, r_k, _, _) in enumerate(n_q):
                    R += (gamma**k) * r_k
                s0, a0 = n_q[0][0], n_q[0][1]
                sn, dn = n_q[-1][3], n_q[-1][4]
                buf.push(s0, a0, R, sn, dn)
                n_q.popleft()

            if done:
                while n_q:
                    R = 0.0
                    for k, (_, _, r_k, _, _) in enumerate(n_q):
                        R += (gamma**k) * r_k
                    s0, a0 = n_q[0][0], n_q[0][1]
                    sn, dn = n_q[-1][3], n_q[-1][4]
                    buf.push(s0, a0, R, sn, dn)
                    n_q.popleft()

            obs = next_obs
            total_steps += 1

            if buf.size >= warmup and total_steps % train_freq == 0:
                s, a, r, s2, d = buf.sample(batch_size, rng, device)
                q_pred = online(s).gather(1, a.unsqueeze(1)).squeeze(1)
                with torch.no_grad():
                    next_a = online(s2).argmax(dim=1, keepdim=True)
                    q_next = target(s2).gather(1, next_a).squeeze(1)
                    y = r + gamma_n * (1.0 - d) * q_next
                loss = _compute_loss(q_pred, y, loss_fn)
                opt.zero_grad()
                loss.backward()
                nn.utils.clip_grad_norm_(online.parameters(), 1.0)
                opt.step()
                with torch.no_grad():
                    for tp, op in zip(target.parameters(), online.parameters()):
                        tp.data.mul_(1.0 - tau).add_(tau * op.data)

            if done:
                break

        if ep % eval_every == 0 or ep == episodes:
            val = _eval_actor_fn(_val_act, speed, VAL_OPT_SEEDS, val_env)
            if val["score"] >= best_val["score"]:
                best_val = val
                if save_stem is not None:
                    save_stem.parent.mkdir(parents=True, exist_ok=True)
                    torch.save(online.state_dict(), save_stem.with_suffix(".pt"))
                    export_flex_npz(save_stem.with_suffix(".npz"), online)
            if trial is not None:
                trial.report(best_val["score"], step=ep)
                if trial.should_prune():
                    raise optuna.TrialPruned()

    return best_val["score"], best_val


def _optuna_worker(args_tuple: tuple) -> None:
    study_name, storage_url, n_trials, episodes, speed, base_seed = args_tuple
    study = optuna.load_study(study_name=study_name, storage=storage_url)

    def objective(trial: optuna.Trial) -> float:
        t0 = time.time()
        params = dict(
            loss_fn=trial.suggest_categorical("loss_fn", ["huber_1.0", "huber_0.5", "mse"]),
            n_step=trial.suggest_categorical("n_step", [1, 3]),
            lr=trial.suggest_float("lr", 5e-5, 5e-4, log=True),
            lr_decay=trial.suggest_categorical("lr_decay", [False, True]),
            tau=trial.suggest_float("tau", 0.002, 0.010, log=True),
            gamma=trial.suggest_categorical("gamma", [0.97, 0.985, 0.99, 0.995]),
            hidden=trial.suggest_categorical("hidden", [128, 256]),
            n_layers=trial.suggest_categorical("n_layers", [2, 3]),
            batch_size=trial.suggest_categorical("batch_size", [64, 128]),
        )
        score, val = _train_ddqn_v2(params, episodes, speed, base_seed + trial.number, eval_every=150, trial=trial)
        for k, v in val.items():
            trial.set_user_attr(k, v)
        trial.set_user_attr("wall_s", round(time.time() - t0, 1))
        print(
            f"  [OPT-DDQN2] trial {trial.number:2d} ({time.time()-t0:5.1f}s) | "
            f"succ {val['succ_pct']:5.1f}% | col {val['col_pct']:4.1f}% | "
            f"ret {val['mean_ret']:6.2f} | score {score:6.2f} | "
            f"{params['loss_fn']} n={params['n_step']} {params['n_layers']}x{params['hidden']}",
            flush=True,
        )
        return score

    study.optimize(objective, n_trials=n_trials)


def _retrain_worker(args_tuple: tuple) -> dict:
    rank, trial_num, params, episodes, speed, seed, stem_str = args_tuple
    stem = Path(stem_str)
    t0 = time.time()
    _, val_opt = _train_ddqn_v2(params, episodes, speed, seed, eval_every=100, save_stem=stem)
    val_hold = evaluate_npz("ddqn", stem.with_suffix(".npz"), VAL_HOLD_SEEDS, speed=speed)
    wall_s = round(time.time() - t0, 1)
    print(
        f"  [FINAL-TOP{rank}] (trial #{trial_num}, {wall_s:5.1f}s) | "
        f"val-opt {val_opt['succ_pct']:.1f}%/{val_opt['col_pct']:.1f}% ({val_opt['score']:.2f}) | "
        f"val-hold {val_hold['succ_pct']:.1f}%/{val_hold['col_pct']:.1f}% ({val_hold['score']:.2f})",
        flush=True,
    )
    return dict(rank=rank, trial=trial_num, params=params, wall_s=wall_s, val_opt=val_opt, val_hold=val_hold, npz=str(stem.with_suffix(".npz")))


def _eval_full_sim(name: str, npz_path: Path) -> list[dict]:
    import run_scenarios as rs

    os.environ["BEMO_DDQN_MODEL"] = str(npz_path.resolve())
    out = []
    for sc in ("static", "dynamic", "high_traffic"):
        s, _, _ = rs.run(sc, "astar", speed=0.35, controller="ddqn")
        col = round(s.get("static_contact_s", 0.0) + s.get("person_front_s", 0.0) + s.get("person_rear_s", 0.0), 2)
        row = dict(
            name=name,
            scenario=sc,
            completed=f"{s['completed']}/{s['tasks']}",
            sim_s=round(s["sim_s"], 1),
            dist_m=round(s["distance_m"], 1),
            col_s=col,
            takeover_pct=round(s.get("takeover_pct", 0.0), 1),
        )
        out.append(row)
        print(
            f"  [SIM] {name:20s} | {sc:12s} | {row['completed']} | {row['sim_s']:5.1f}s | "
            f"{row['dist_m']:5.1f}m | col {row['col_s']:.2f}s | takeover {row['takeover_pct']:.1f}%",
            flush=True,
        )
    return out


def main() -> None:
    ap = argparse.ArgumentParser(description="Focused Optuna DDQN tuning.")
    ap.add_argument("--trials", type=int, default=12)
    ap.add_argument("--trial-eps", type=int, default=650)
    ap.add_argument("--final-eps", type=int, default=1200)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--speed", type=float, default=0.40)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    if not BASELINE_DDQN.is_file():
        raise FileNotFoundError(f"Missing baseline backup: {BASELINE_DDQN}")

    t_all = time.time()
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    if DB_PATH.is_file():
        DB_PATH.unlink()
    storage_url = f"sqlite:///{DB_PATH.as_posix()}"

    base_opt = evaluate_npz("ddqn", BASELINE_DDQN, VAL_OPT_SEEDS, speed=args.speed)
    base_hold = evaluate_npz("ddqn", BASELINE_DDQN, VAL_HOLD_SEEDS, speed=args.speed)
    print(
        f"[BASE-DDQN] val-opt {base_opt['succ_pct']:.1f}%/{base_opt['col_pct']:.1f}% ({base_opt['score']:.2f}) | "
        f"val-hold {base_hold['succ_pct']:.1f}%/{base_hold['col_pct']:.1f}% ({base_hold['score']:.2f})",
        flush=True,
    )

    study_name = "bemo_ddqn_optuna_v2"
    optuna.create_study(
        study_name=study_name,
        storage=storage_url,
        direction="maximize",
        sampler=optuna.samplers.TPESampler(seed=args.seed),
        pruner=optuna.pruners.MedianPruner(n_startup_trials=4, n_warmup_steps=1),
    )
    per_worker = [args.trials // args.workers + (1 if i < args.trials % args.workers else 0) for i in range(args.workers)]
    print(f"Running {args.trials} DDQN Optuna trials across {args.workers} workers...", flush=True)
    with ProcessPoolExecutor(max_workers=args.workers) as pool:
        jobs = [(study_name, storage_url, cnt, args.trial_eps, args.speed, args.seed + 200) for cnt in per_worker if cnt > 0]
        list(pool.map(_optuna_worker, jobs))

    study = optuna.load_study(study_name=study_name, storage=storage_url)
    completed = [t for t in study.trials if t.state == optuna.trial.TrialState.COMPLETE and t.value is not None]
    completed.sort(key=lambda t: t.value, reverse=True)
    top2 = completed[:2]

    csv_rows = [
        dict(
            trial=t.number,
            state=t.state.name,
            val_opt_score=round(t.value, 2) if t.value is not None else "",
            succ_pct=t.user_attrs.get("succ_pct", ""),
            col_pct=t.user_attrs.get("col_pct", ""),
            mean_ret=t.user_attrs.get("mean_ret", ""),
            wall_s=t.user_attrs.get("wall_s", ""),
            params=str(t.params),
        )
        for t in study.trials
    ]
    with open(RESULTS_DIR / "optuna_ddqn_trials.csv", "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(csv_rows[0].keys()))
        w.writeheader()
        w.writerows(csv_rows)

    print("\nRetraining Top 2 DDQN configs at full 1200 episodes in parallel...", flush=True)
    retrain_jobs = [
        (i + 1, tr.number, dict(tr.params), args.final_eps, args.speed, args.seed, str(TUNED_DIR / f"ddqn_optuna_v2_top{i+1}"))
        for i, tr in enumerate(top2)
    ]
    with ProcessPoolExecutor(max_workers=2) as pool:
        retrained = list(pool.map(_retrain_worker, retrain_jobs))

    print("\nEvaluating baseline + Top 2 retrained models on full run_scenarios.py...", flush=True)
    sim_rows = _eval_full_sim("ddqn_baseline", BASELINE_DDQN)
    for r in retrained:
        sim_rows.extend(_eval_full_sim(f"ddqn_optuna_v2_top{r['rank']}", Path(r["npz"])))

    md = [
        "# Focused DDQN Optuna Tuning (Loss, N-Step, LR Decay, Depth)",
        "",
        f"- **Search:** 12 Optuna `TPESampler` + `MedianPruner` trials ({args.trial_eps} eps/trial, 4 parallel workers).",
        "- **Space:** `loss_fn ∈ {huber_1.0, huber_0.5, mse}`, `n_step ∈ {1, 3}`, `lr ∈ [5e-5, 5e-4]`, `lr_decay ∈ {False, True}`, `tau ∈ [0.002, 0.010]`, `gamma ∈ {0.97, 0.985, 0.99, 0.995}`, `hidden ∈ {128, 256}`, `n_layers ∈ {2, 3}`, `batch_size ∈ {64, 128}`.",
        "",
        "## Offline Validation (Val-Opt & Fresh Val-Holdout)",
        "",
        "| Model | Val-Opt Succ / Col | Val-Opt Score | Val-Holdout Succ / Col | Val-Holdout Score | Hyperparameters |",
        "|---|---:|---:|---:|---:|---|",
        f"| `ddqn_baseline` | {base_opt['succ_pct']:.1f}% / {base_opt['col_pct']:.1f}% | {base_opt['score']:.2f} | "
        f"{base_hold['succ_pct']:.1f}% / {base_hold['col_pct']:.1f}% | **{base_hold['score']:.2f}** | `huber_1.0, n_step=1, 2x128, lr=3e-4, tau=0.005` |",
    ]
    for r in retrained:
        vo, vh = r["val_opt"], r["val_hold"]
        md.append(
            f"| `ddqn_optuna_v2_top{r['rank']}` | {vo['succ_pct']:.1f}% / {vo['col_pct']:.1f}% | {vo['score']:.2f} | "
            f"{vh['succ_pct']:.1f}% / {vh['col_pct']:.1f}% | **{vh['score']:.2f}** | `{r['params']}` |"
        )

    md.extend(
        [
            "",
            "## Full-Simulator Test Verification (`run_scenarios.py`, 180-Ray LiDAR + `wall_guard`)",
            "",
            "| Model | Scenario | Completed | Sim Time (s) | Distance (m) | Collision (s) | Pursuit Takeover (%) |",
            "|---|---|---:|---:|---:|---:|---:|",
        ]
    )
    for row in sim_rows:
        md.append(
            f"| `{row['name']}` | `{row['scenario']}` | {row['completed']} | {row['sim_s']:.1f} | "
            f"{row['dist_m']:.1f} | {row['col_s']:.2f} | {row['takeover_pct']:.1f} |"
        )
    md.append("")
    md.append(f"Total wall-clock time: `{time.time() - t_all:.1f}s`. Trial log: `results/optuna_ddqn_trials.csv`.")
    (RESULTS_DIR / "OPTUNA_DDQN_TUNING.md").write_text("\n".join(md) + "\n", encoding="utf-8")
    print(f"\nDone in {time.time() - t_all:.1f}s -> results/OPTUNA_DDQN_TUNING.md", flush=True)


if __name__ == "__main__":
    main()
