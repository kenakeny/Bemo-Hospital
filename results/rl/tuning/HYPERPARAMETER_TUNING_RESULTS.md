# Hyperparameter Tuning & RL Ablation Results (BEMO Hospital Delivery)

> **Update (Dec 2):** the shipped models are no longer the ones this file calls "promoted". After the sim-to-live alignment (fixed 0.60 m RL lookahead, 10 Hz policy, shared command slew limiter, 0.35 m/s) both were retrained at 0.35 m/s by `results/rl_experiments/retrain_035/train_all.py` (DDQN 24-sector seed 7, PPO 12-sector seed 42, picked on validation). The models described here are kept in `src/bemo_control/models/previous/` and `tuned/`. Current numbers: [`RL_COMPARISON.md`](RL_COMPARISON.md), [`GAZEBO_BENCHMARK.md`](GAZEBO_BENCHMARK.md).

Master summary of all PSO and RL (Tabular Q, Double DQN, PPO) tuning experiments, ablations, and final model selection. Original unoptimized models are preserved untouched in `src/bemo_control/models/baseline/`; all experimental checkpoints are archived in `src/bemo_control/models/tuned/`.

---

## 1. PSO Task-Allocation Fitness & Hyperparameters (`results/PSO_TUNING.md`)

Evaluated across 3 multi-robot hospital batches (`routine_6_dock`, `emerg_6_dock`, `emerg_6_busy`; 5 seeds each):

- **Fitness Policy Weights (`w_total`, `w_emerg`):** Every combination in `w_total ∈ [0.05, 0.30]` and `w_emerg ∈ [1.0, 5.0]` (9/20 configs) sits on a **flat optimal plateau**, producing the exact same assignment (`57.95 s` mean makespan, `131.37 s` total busy time, `39.07 s` emergency finish sum). Setting `w_total = 0.0` wastes `14.1 s` of extra driving (`145.45 s`), `w_total = 0.50` worsens makespan (`60.72 s`), and `w_emerg = 0.0` delays emergencies (`42.83 s`). **Decision:** keep default `w_total = 0.15, w_emerg = 2.5`.
- **PSO Algorithm Hyperparameters:** `cognitive (24x35, c1=2.0, c2=1.0)` achieved the best mean fitness (`175.38`, makespan `58.15 s`, `14.85 ms`) — edging out `default (24x35, c1=1.5, c2=1.5)` (`176.00`, `58.57 s`, `15.32 ms`) and `large (48x60)` (`175.73`, `58.45 s`, `49.88 ms`).

---

## 2. RL Hyperparameter Optimization (`results/OPTUNA_RL_TUNING.md`, `results/OPTUNA_DDQN_TUNING.md`)

- **Method:** Optuna 4.9.0 (`TPESampler` + `MedianPruner`, 4 parallel CPU workers), checkpointed on **Val-Opt** (30 fixed `HospitalRLEnv` episodes, `seeds 1000..1029`) and verified on fresh **Val-Holdout** (30 unseen episodes, `seeds 2000..2029`) before running the 3 real full-simulator test scenarios (`static`, `dynamic`, `emergency`).
- **PPO Optuna Winner (`ppo_optuna_best` -> promoted to `models/bemo_ppo.npz`):**
  - Hyperparameters: `hidden=64, lr=2.19e-4, gamma=0.985, gae_lambda=0.902, clip_eps=0.232, ent_coef=0.017, epochs=9, minibatch=128` (400k steps).
  - Beat `ppo_baseline` (`2×128`) on Val-Opt (`81.06` vs `75.82`), fresh Val-Holdout (`81.16` vs `70.32`, **`+10.84` points**), `static` (`151.1 s` vs `157.0 s`), and `dynamic` (`178.2 s` vs `181.0 s`) while shrinking network size 4× (`23 KB` vs `78 KB`).
  - Note: on the single `emergency` test seed, `ppo_baseline` was `17.1 s` faster (`222.2 s` vs `239.3 s`), so `ppo_optuna_best` is selected on **validation** (`81.16` vs `70.28`), not test-set peeking.
- **DDQN Optuna v1 & v2 (Loss, N-Step, LR Decay, Depth):**
  - Offline proxy (`36-ray` `HospitalRLEnv`) rewarded `huber_0.5 + n_step=3 + 3 hidden layers` (`84.96` Val-Opt vs `75.75` baseline) and `hidden=64` (`70.31` Val-Holdout vs `64.85`), **but** all three regressed on full 180-ray multi-stop simulator safety (`5.3–29.6 s` collisions or `2/3` timeout in `static`). This exposed a clear **sim-to-eval gap** when training discrete DDQN on coarse 36-ray scans.

---

## 3. Lab 7–9 Bug Fixes & RL Variant Ablation (`results/RL_ABLATION.md`)

Comparing our trainer against Course Labs 7–9 caught and fixed 4 concrete issues:
1. Restored rear-LiDAR-gated safe reverse (`-0.25 m/s`) as **action `7`** in `DDQN_ACTIONS` (preserving indices `0..6` for 100% backwards compatibility with 7-action `baseline/bemo_ddqn.npz`).
2. Fixed **Lab 7 timeout bootstrapping** (`terminated` vs `truncated`) so hitting `max_steps` still bootstraps `Q_target` / `critic(next_obs)`.
3. Passed live `rear_ok` (`> 0.50 m`) during training/validation instead of hardcoded `True`.
4. Upgraded training front LiDAR from `36 → 180` rays (`3,234 steps/s`, only `1.4×` slower) and added `obs_dim` auto-detection in `RLPolicyController` so both 12-sector (18-dim) and 24-sector (30-dim) models run side-by-side.

| RL Variant | Fresh Val-Holdout Score | Full-Sim Key Takeaway (`run_scenarios.py`) |
|---|---:|---|
| **0. Tabular Q-Learning** (`135 states × 8 act`) | `62.80` (`66.7% / 16.7%`) | Lecture 5 / Lab 6 dumb baseline; coarse discretization caps well below neural RL. |
| **1. Lab 7 DDQN** (`8-act`, no prox penalty, shield OFF) | `81.07` (`83.3% / 16.7%`) | Strong offline, but stalls (`2/3`) in `static`/`dynamic` and collides `4.10 s` in `high_traffic` raw. |
| **2. Safety DDQN** (`8-act`, `<0.48 m` penalty, shield OFF) | `62.96` (`70.0% / 23.3%`) | **`0.00 s` collisions across all scenarios even raw** (`188.0 s` in `dynamic`), proving reward safety shaping works. |
| **3. Hybrid Shielded DDQN** (`shield=ON`) | — | Eliminates `static` stalls (`3/3` in `175.5–184.5 s`), showing value of Lab 9 `wall_guard` + 4 s Pure Pursuit handover. |
| **PPO Optuna v2 Raw** (`shield=OFF`, ZERO shield/fallback) | **`81.16`** (`83.3% / 16.7%`) | **`151.1 s` static, `176.6 s` dynamic, `307.2 s` high_traffic, `0.00 s` collisions, `0.0%` takeover** — proves PPO is NOT carried by the shield. |

---

## 4. 12-Sector (18-Dim) vs. 24-Sector (30-Dim) LiDAR Sectors (`results/RL_24SECTOR.md`)

Increasing front LiDAR sectors from `12 → 24` (matching Lab 7/8 angular resolution) on the 180-ray env produced our **strongest DDQN model (`ddqn_24sector` -> promoted to `models/bemo_ddqn.npz`)**:

- **`ddqn_24sector` (`24-sector`, 8-act, `2×128`, `lr=1e-4`):** cut total 3-scenario time by **`-42.6 s`** vs `ddqn_baseline` (`582.0 s` vs `624.6 s`), with **`0.00 s` collisions**, **`0.0%` takeover** in both `static` (`160.3 s`) and `emergency` (`240.8 s`, `-27.6 s` faster than baseline), and higher Val-Holdout (`66.77` vs `64.85`).
- **`ppo_24sector` (`24-sector`, `2×64`):** slower than 12-sector `ppo_optuna_v2` (`593.7 s` vs `568.6 s` total; `66.78` vs `81.16` Val-Holdout), because the compact `2×64` continuous actor generalizes better on denser 12-sector inputs.

---

## 5. Final Active Controller Standings (`results/RL_COMPARISON.md`)

Evaluated on the **3 real hospital scenarios** (`static`, `dynamic`, `emergency`; `3/4` in `emergency` = 100% of authorized tasks since unauthorized OT L3 task `X1` is denied):

| Rank | Controller | Active Model | `static` | `dynamic` | `emergency` | **3-Scenario Total** | Collisions |
|---:|---|---|---:|---:|---:|---:|---:|
| **#1** | **PPO** | `models/bemo_ppo.npz` (`12-sector`, Optuna `2×64`) | **151.1 s** | **178.2 s** | **239.3 s** (`5` replans) | **568.6 s** | **0.00 s** |
| **#2** | **DDQN** | `models/bemo_ddqn.npz` (`24-sector`, 8-act, `2×128`) | 160.3 s | 180.9 s | **240.8 s** (`7` replans) | **582.0 s** | **0.00 s** |
| #3 | PID | A1 classical | 158.5 s | 180.0 s | 272.9 s (`10` replans) | 611.4 s | 0.00 s |
| #4 | Pure Pursuit | A1 classical | 181.7 s | 188.3 s | 288.7 s (`13` replans) | 658.7 s | 0.00 s |

## 6. Stated Limitations

- Single training seed (`42`) was used for final retraining runs; multi-seed variance bands were not computed.
- Offline validation (`Val-Opt` / `Val-Holdout`) uses single-leg `HospitalRLEnv` episodes without replanning or `wall_guard`, which does not capture multi-stop doorway/blocker interactions identically to `run_scenarios.py`.
- All models above were trained as single-robot policies; multi-robot coordination is handled by the Phase 4 swarm layer (`swarm_core.py`).
