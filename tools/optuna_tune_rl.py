#!/usr/bin/env python3
"""Optuna (TPE + MedianPruner) hyperparameter optimization for BEMO DDQN and PPO.

Workflow:
1. Evaluates saved unoptimized baselines (src/bemo_control/models/baseline/) on:
   - Val-Opt split: 30 fixed episodes (seeds 1000..1029) used by Optuna + checkpointing.
   - Val-Holdout split: 30 fresh episodes (seeds 2000..2029) never seen by Optuna.
2. Runs parallel Optuna TPE search with MedianPruner for DDQN (12 trials) and PPO (12 trials).
3. Retrains the Optuna winner for each algorithm at full budget (1200 DDQN eps / 400k PPO steps)
   with periodic deterministic validation checkpointing, saving to src/bemo_control/models/tuned/.
4. Writes results/OPTUNA_RL_TUNING.md, results/optuna_rl_trials.csv, and
   results/optuna_rl_comparison.png. Never modifies src/bemo_control/models/baseline/.
"""

from __future__ import annotations

import argparse
import csv
import math
import sys
import time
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

from rl_env import HospitalRLEnv  # noqa: E402
from robot_workshop.rl_policy import (  # noqa: E402
    RL_MAX_SPEED,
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
DB_PATH = RESULTS_DIR / "optuna_rl.db"

VAL_MODES = ("static",) * 10 + ("dynamic",) * 10 + ("high_traffic",) * 10
VAL_OPT_SEEDS = tuple(1000 + i for i in range(len(VAL_MODES)))
VAL_HOLD_SEEDS = tuple(2000 + i for i in range(len(VAL_MODES)))


def _eval_actor_fn(act_fn, speed: float, seeds: tuple[int, ...], env: HospitalRLEnv) -> dict:
    successes = 0
    collisions = 0
    returns: list[float] = []
    steps_list: list[int] = []
    for mode, seed in zip(VAL_MODES, seeds):
        env.rng = np.random.default_rng(seed)
        obs = env.reset(scenario_mode=mode)
        ep_ret = 0.0
        ep_len = 0
        outcome = "timeout"
        while True:
            v, w = act_fn(obs)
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
    assert len(returns) == n
    succ_pct = 100.0 * successes / n
    col_pct = 100.0 * collisions / n
    mean_ret = float(np.mean(returns))
    mean_steps = float(np.mean(steps_list))
    score = succ_pct - 0.5 * col_pct + 0.1 * mean_ret
    return dict(
        succ_pct=round(succ_pct, 1),
        col_pct=round(col_pct, 1),
        mean_ret=round(mean_ret, 2),
        mean_steps=round(mean_steps, 1),
        score=round(score, 2),
    )


def evaluate_npz(algo: str, npz_path: Path, seeds: tuple[int, ...], speed: float = RL_MAX_SPEED) -> dict:
    if not npz_path.is_file():
        raise FileNotFoundError(f"Missing policy weights: {npz_path}")
    policy = RLPolicyController(algo, speed=speed, model_path=str(npz_path))
    env = HospitalRLEnv(speed=speed, seed=seeds[0])

    def _act(obs: np.ndarray) -> tuple[float, float]:
        return policy.act_from_obs(obs, rear_ok=True)

    return _eval_actor_fn(_act, speed, seeds, env)


def _train_ddqn_once(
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
    online = DDQNNet(hidden=hidden).to(device)
    target = DDQNNet(hidden=hidden).to(device)
    target.load_state_dict(online.state_dict())
    opt = torch.optim.Adam(online.parameters(), lr=float(params["lr"]))
    buf = ReplayBuffer(50_000, OBS_DIM)

    gamma = float(params["gamma"])
    tau = float(params["tau"])
    batch_size = int(params["batch_size"])
    train_freq = int(params["train_freq"])
    decay_eps = max(1, int(float(params["decay_frac"]) * episodes))
    warmup = 1000

    best_val = dict(succ_pct=0.0, col_pct=100.0, mean_ret=-100.0, mean_steps=450.0, score=-1e9)
    total_steps = 0

    def _val_act(obs: np.ndarray) -> tuple[float, float]:
        with torch.no_grad():
            a = int(online(torch.from_numpy(obs).unsqueeze(0)).argmax(dim=1).item())
        return ddqn_action_to_vw(a, speed, rear_ok=True)

    for ep in range(1, episodes + 1):
        obs = env.reset()
        eps = max(0.05, 1.0 - 0.95 * (ep - 1) / decay_eps)
        while True:
            if rng.random() < eps:
                action = int(rng.integers(NUM_DDQN_ACTIONS))
            else:
                with torch.no_grad():
                    action = int(online(torch.from_numpy(obs).unsqueeze(0)).argmax(dim=1).item())
            v, w = ddqn_action_to_vw(action, speed, rear_ok=True)
            next_obs, rew, done, _ = env.step(v, w)
            buf.push(obs, action, rew, next_obs, done)
            obs = next_obs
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
                break

        if ep % eval_every == 0 or ep == episodes:
            val = _eval_actor_fn(_val_act, speed, VAL_OPT_SEEDS, val_env)
            if val["score"] >= best_val["score"]:
                best_val = val
                if save_stem is not None:
                    save_stem.parent.mkdir(parents=True, exist_ok=True)
                    torch.save(online.state_dict(), save_stem.with_suffix(".pt"))
                    export_npz(save_stem.with_suffix(".npz"), (online.fc0, online.fc1, online.fc2))
            if trial is not None:
                trial.report(best_val["score"], step=ep)
                if trial.should_prune():
                    raise optuna.TrialPruned()

    return best_val["score"], best_val


def _train_ppo_once(
    params: dict,
    total_steps_budget: int,
    speed: float,
    seed: int,
    eval_every_upd: int,
    trial: optuna.Trial | None = None,
    save_stem: Path | None = None,
) -> tuple[float, dict]:
    torch.set_num_threads(2)
    device = torch.device("cpu")
    torch.manual_seed(seed)
    rng = np.random.default_rng(seed)
    env = HospitalRLEnv(speed=speed, seed=seed + 100)
    val_env = HospitalRLEnv(speed=speed, seed=VAL_OPT_SEEDS[0])

    hidden = int(params["hidden"])
    net = PPOActorCritic(hidden=hidden).to(device)
    opt = torch.optim.Adam(net.parameters(), lr=float(params["lr"]))

    rollout_len = 2048
    epochs = int(params["epochs"])
    minibatch = int(params["minibatch"])
    gamma = float(params["gamma"])
    lam = float(params["gae_lambda"])
    clip_eps = float(params["clip_eps"])
    ent_coef = float(params["ent_coef"])

    s_buf = np.zeros((rollout_len, OBS_DIM), dtype=np.float32)
    a_buf = np.zeros((rollout_len, 2), dtype=np.float32)
    lp_buf = np.zeros(rollout_len, dtype=np.float32)
    r_buf = np.zeros(rollout_len, dtype=np.float32)
    d_buf = np.zeros(rollout_len, dtype=np.float32)
    v_buf = np.zeros(rollout_len, dtype=np.float32)

    obs = env.reset()
    best_val = dict(succ_pct=0.0, col_pct=100.0, mean_ret=-100.0, mean_steps=450.0, score=-1e9)
    n_updates = max(1, math.ceil(total_steps_budget / rollout_len))

    def _val_act(o: np.ndarray) -> tuple[float, float]:
        with torch.no_grad():
            mean = net.actor_mean(torch.from_numpy(o).unsqueeze(0)).squeeze(0).numpy()
        return ppo_action_to_vw(mean, speed, rear_ok=True)

    for upd in range(1, n_updates + 1):
        for i in range(rollout_len):
            s_t = torch.from_numpy(obs).unsqueeze(0)
            with torch.no_grad():
                dist = net.dist(s_t)
                act = dist.sample()
                lp = dist.log_prob(act).sum(dim=-1)
                val = net.critic(s_t)
            act_np = act.squeeze(0).numpy()
            v_cmd, w_cmd = ppo_action_to_vw(act_np, speed, rear_ok=True)
            next_obs, rew, done, _ = env.step(v_cmd, w_cmd)

            s_buf[i] = obs
            a_buf[i] = act_np
            lp_buf[i] = float(lp.item())
            r_buf[i] = rew
            d_buf[i] = 1.0 if done else 0.0
            v_buf[i] = float(val.item())
            obs = env.reset() if done else next_obs

        with torch.no_grad():
            last_val = float(net.critic(torch.from_numpy(obs).unsqueeze(0)).item())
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

        s_all = torch.from_numpy(s_buf)
        a_all = torch.from_numpy(a_buf)
        lp_all = torch.from_numpy(lp_buf)
        adv_all = torch.from_numpy(adv)
        ret_all = torch.from_numpy(ret)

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

        if upd % eval_every_upd == 0 or upd == n_updates:
            val = _eval_actor_fn(_val_act, speed, VAL_OPT_SEEDS, val_env)
            if val["score"] >= best_val["score"]:
                best_val = val
                if save_stem is not None:
                    save_stem.parent.mkdir(parents=True, exist_ok=True)
                    torch.save(net.state_dict(), save_stem.with_suffix(".pt"))
                    export_npz(save_stem.with_suffix(".npz"), (net.a0, net.a1, net.a2))
            if trial is not None:
                trial.report(best_val["score"], step=upd)
                if trial.should_prune():
                    raise optuna.TrialPruned()

    return best_val["score"], best_val


def _optuna_worker(args_tuple: tuple) -> None:
    algo, study_name, storage_url, n_trials, budget, speed, base_seed = args_tuple
    study = optuna.load_study(study_name=study_name, storage=storage_url)

    def objective(trial: optuna.Trial) -> float:
        t0 = time.time()
        seed = base_seed + trial.number
        if algo == "ddqn":
            params = dict(
                lr=trial.suggest_float("lr", 5e-5, 1e-3, log=True),
                gamma=trial.suggest_categorical("gamma", [0.97, 0.985, 0.99, 0.995]),
                tau=trial.suggest_float("tau", 0.002, 0.03, log=True),
                batch_size=trial.suggest_categorical("batch_size", [64, 128, 256]),
                train_freq=trial.suggest_categorical("train_freq", [2, 4, 8]),
                decay_frac=trial.suggest_float("decay_frac", 0.35, 0.75),
                hidden=trial.suggest_categorical("hidden", [64, 128, 256]),
            )
            score, val = _train_ddqn_once(params, budget, speed, seed, eval_every=150, trial=trial)
        else:
            params = dict(
                lr=trial.suggest_float("lr", 5e-5, 8e-4, log=True),
                gamma=trial.suggest_categorical("gamma", [0.97, 0.985, 0.99, 0.995]),
                gae_lambda=trial.suggest_float("gae_lambda", 0.90, 0.98),
                clip_eps=trial.suggest_float("clip_eps", 0.12, 0.28),
                ent_coef=trial.suggest_float("ent_coef", 0.001, 0.02, log=True),
                epochs=trial.suggest_int("epochs", 4, 12),
                minibatch=trial.suggest_categorical("minibatch", [128, 256, 512]),
                hidden=trial.suggest_categorical("hidden", [64, 128, 256]),
            )
            score, val = _train_ppo_once(params, budget, speed, seed, eval_every_upd=25, trial=trial)

        for k, v in val.items():
            trial.set_user_attr(k, v)
        trial.set_user_attr("wall_s", round(time.time() - t0, 1))
        print(
            f"  [OPT-{algo.upper()}] trial {trial.number:2d} ({time.time()-t0:5.1f}s) | "
            f"succ {val['succ_pct']:5.1f}% | col {val['col_pct']:4.1f}% | "
            f"ret {val['mean_ret']:6.2f} | score {score:6.2f}",
            flush=True,
        )
        return score

    study.optimize(objective, n_trials=n_trials)


def _retrain_worker(args_tuple: tuple) -> dict:
    algo, params, budget, speed, seed, stem_str = args_tuple
    stem = Path(stem_str)
    t0 = time.time()
    if algo == "ddqn":
        _, val_opt = _train_ddqn_once(params, budget, speed, seed, eval_every=100, save_stem=stem)
    else:
        _, val_opt = _train_ppo_once(params, budget, speed, seed, eval_every_upd=15, save_stem=stem)
    val_hold = evaluate_npz(algo, stem.with_suffix(".npz"), VAL_HOLD_SEEDS, speed=speed)
    wall_s = round(time.time() - t0, 1)
    print(
        f"  [FINAL-{algo.upper()}] ({wall_s:5.1f}s) | "
        f"val-opt {val_opt['succ_pct']:.1f}%/{val_opt['col_pct']:.1f}% (score {val_opt['score']:.2f}) | "
        f"val-hold {val_hold['succ_pct']:.1f}%/{val_hold['col_pct']:.1f}% (score {val_hold['score']:.2f})",
        flush=True,
    )
    return dict(algo=algo, params=params, wall_s=wall_s, val_opt=val_opt, val_hold=val_hold, npz=str(stem.with_suffix(".npz")))


def main() -> None:
    ap = argparse.ArgumentParser(description="Optuna TPE RL hyperparameter optimization.")
    ap.add_argument("--ddqn-trials", type=int, default=12)
    ap.add_argument("--ppo-trials", type=int, default=12)
    ap.add_argument("--ddqn-trial-eps", type=int, default=600)
    ap.add_argument("--ppo-trial-steps", type=int, default=180_000)
    ap.add_argument("--ddqn-final-eps", type=int, default=1200)
    ap.add_argument("--ppo-final-steps", type=int, default=400_000)
    ap.add_argument("--workers", type=int, default=4)
    ap.add_argument("--speed", type=float, default=RL_MAX_SPEED)
    ap.add_argument("--seed", type=int, default=42)
    args = ap.parse_args()

    for fname in ("bemo_ddqn.npz", "bemo_ppo.npz"):
        if not (BASELINE_DIR / fname).is_file():
            raise FileNotFoundError(f"Missing baseline backup: {BASELINE_DIR / fname}")

    t_all = time.time()
    RESULTS_DIR.mkdir(parents=True, exist_ok=True)
    if DB_PATH.is_file():
        DB_PATH.unlink()
    storage_url = f"sqlite:///{DB_PATH.as_posix()}"

    print("Evaluating saved baselines on Val-Opt (30 eps) and Val-Holdout (30 fresh eps)...", flush=True)
    baselines: dict[str, dict] = {}
    for algo in ("ddqn", "ppo"):
        p = BASELINE_DIR / f"bemo_{algo}.npz"
        vo = evaluate_npz(algo, p, VAL_OPT_SEEDS, speed=args.speed)
        vh = evaluate_npz(algo, p, VAL_HOLD_SEEDS, speed=args.speed)
        baselines[algo] = dict(val_opt=vo, val_hold=vh)
        print(
            f"  [BASE-{algo.upper()}] val-opt {vo['succ_pct']:.1f}%/{vo['col_pct']:.1f}% (score {vo['score']:.2f}) | "
            f"val-hold {vh['succ_pct']:.1f}%/{vh['col_pct']:.1f}% (score {vh['score']:.2f})",
            flush=True,
        )

    best_params: dict[str, dict] = {}
    all_trials_rows: list[dict] = []

    for algo, n_trials, budget in (
        ("ddqn", args.ddqn_trials, args.ddqn_trial_eps),
        ("ppo", args.ppo_trials, args.ppo_trial_steps),
    ):
        study_name = f"bemo_{algo}_optuna"
        optuna.create_study(
            study_name=study_name,
            storage=storage_url,
            direction="maximize",
            sampler=optuna.samplers.TPESampler(seed=args.seed),
            pruner=optuna.pruners.MedianPruner(n_startup_trials=4, n_warmup_steps=1),
        )
        per_worker = [n_trials // args.workers + (1 if i < n_trials % args.workers else 0) for i in range(args.workers)]
        print(f"\nRunning Optuna TPE search for {algo.upper()} ({n_trials} trials across {args.workers} workers)...", flush=True)
        with ProcessPoolExecutor(max_workers=args.workers) as pool:
            jobs = [
                (algo, study_name, storage_url, cnt, budget, args.speed, args.seed + 1000 * (algo == "ppo"))
                for cnt in per_worker
                if cnt > 0
            ]
            list(pool.map(_optuna_worker, jobs))

        study = optuna.load_study(study_name=study_name, storage=storage_url)
        best_params[algo] = dict(study.best_trial.params)
        print(f"  => Best {algo.upper()} trial #{study.best_trial.number}: score={study.best_value:.2f}, params={best_params[algo]}", flush=True)
        for tr in study.trials:
            all_trials_rows.append(
                dict(
                    algo=algo,
                    trial=tr.number,
                    state=tr.state.name,
                    val_opt_score=round(tr.value, 2) if tr.value is not None else "",
                    succ_pct=tr.user_attrs.get("succ_pct", ""),
                    col_pct=tr.user_attrs.get("col_pct", ""),
                    mean_ret=tr.user_attrs.get("mean_ret", ""),
                    wall_s=tr.user_attrs.get("wall_s", ""),
                    params=str(tr.params),
                )
            )

    print("\nRetraining Optuna winners at full budget in parallel (1200 DDQN eps, 400k PPO steps)...", flush=True)
    retrain_jobs = [
        ("ddqn", best_params["ddqn"], args.ddqn_final_eps, args.speed, args.seed, str(TUNED_DIR / "ddqn_optuna_best")),
        ("ppo", best_params["ppo"], args.ppo_final_steps, args.speed, args.seed, str(TUNED_DIR / "ppo_optuna_best")),
    ]
    with ProcessPoolExecutor(max_workers=2) as pool:
        final_res = {r["algo"]: r for r in pool.map(_retrain_worker, retrain_jobs)}

    # Save CSV
    csv_path = RESULTS_DIR / "optuna_rl_trials.csv"
    with open(csv_path, "w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(all_trials_rows[0].keys()))
        w.writeheader()
        w.writerows(all_trials_rows)

    # Save Markdown report
    md = [
        "# Optuna RL Hyperparameter Optimization (TPE + MedianPruner)",
        "",
        "- **Optimizer:** Optuna `TPESampler` + `MedianPruner`, 12 trials per algorithm (4 parallel CPU workers).",
        "- **Splits:**",
        "  - **Val-Opt (30 episodes, seeds `1000..1029`):** used by Optuna objective and periodic validation checkpointing.",
        "  - **Val-Holdout (30 fresh episodes, seeds `2000..2029`):** never seen by Optuna; used to verify no overfitting to Val-Opt.",
        "- **Selection Score:** `score = succ_pct - 0.5 * col_pct + 0.1 * mean_ret`.",
        "",
        "## Baseline vs. Optuna Full-Budget Winners",
        "",
        "| Model | Budget | Val-Opt Succ / Col | Val-Opt Score | Val-Holdout Succ / Col | Val-Holdout Score |",
        "|---|---|---:|---:|---:|---:|",
    ]
    for algo, b_budget, t_budget in (
        ("ddqn", "1000 eps", f"{args.ddqn_final_eps} eps"),
        ("ppo", "350k steps", f"{args.ppo_final_steps // 1000}k steps"),
    ):
        bo, bh = baselines[algo]["val_opt"], baselines[algo]["val_hold"]
        fo, fh = final_res[algo]["val_opt"], final_res[algo]["val_hold"]
        md.append(
            f"| `{algo}_baseline` | {b_budget} | {bo['succ_pct']:.1f}% / {bo['col_pct']:.1f}% | {bo['score']:.2f} | "
            f"{bh['succ_pct']:.1f}% / {bh['col_pct']:.1f}% | **{bh['score']:.2f}** |"
        )
        md.append(
            f"| `{algo}_optuna_best` | {t_budget} | {fo['succ_pct']:.1f}% / {fo['col_pct']:.1f}% | {fo['score']:.2f} | "
            f"{fh['succ_pct']:.1f}% / {fh['col_pct']:.1f}% | **{fh['score']:.2f}** |"
        )

    md.extend(
        [
            "",
            "## Best Hyperparameters Found",
            "",
            f"- **DDQN:** `{best_params['ddqn']}`",
            f"- **PPO:** `{best_params['ppo']}`",
            "",
            f"Total wall-clock time: `{time.time() - t_all:.1f}s`. Full trial log: `results/optuna_rl_trials.csv`.",
        ]
    )
    (RESULTS_DIR / "OPTUNA_RL_TUNING.md").write_text("\n".join(md) + "\n", encoding="utf-8")

    # Plot comparison
    import matplotlib

    matplotlib.use("Agg")
    import matplotlib.pyplot as plt

    fig, axes = plt.subplots(1, 2, figsize=(12, 4.5))
    for ax, (algo, title, color) in zip(
        axes, (("ddqn", "Double DQN (Val-Holdout)", "#0d9488"), ("ppo", "PPO (Val-Holdout)", "#ea580c"))
    ):
        bh = baselines[algo]["val_hold"]
        fh = final_res[algo]["val_hold"]
        x = np.arange(2)
        ax.bar(x - 0.18, [bh["succ_pct"], fh["succ_pct"]], 0.36, label="Success %", color=color)
        ax.bar(x + 0.18, [bh["col_pct"], fh["col_pct"]], 0.36, label="Collision %", color="#dc2626")
        ax.set_xticks(x)
        ax.set_xticklabels([f"{algo}_baseline", f"{algo}_optuna_best"])
        ax.set_ylim(0, 108)
        ax.set_ylabel("Rate (%)")
        ax.set_title(title)
        ax.grid(True, axis="y", alpha=0.3)
        ax.legend()
    fig.suptitle("Optuna HPO vs. Baseline on Fresh Held-Out Validation Split", fontweight="bold")
    fig.tight_layout()
    fig.savefig(RESULTS_DIR / "optuna_rl_comparison.png", dpi=140)
    plt.close(fig)
    print(f"\nDone in {time.time() - t_all:.1f}s -> results/OPTUNA_RL_TUNING.md", flush=True)


if __name__ == "__main__":
    main()
