# Previous shipped RL models

Kept for comparison. The live code loads `../bemo_{ddqn,ppo}.npz`; point it at one of these with
`BEMO_DDQN_MODEL=...` / `BEMO_PPO_MODEL=...`.

| File | What it is |
|---|---|
| `head_ddqn.{npz,pt}` | DDQN shipped before the sim-to-live alignment (24-sector, trained at 0.40 m/s, no slew limiter) |
| `head_ppo.{npz,pt}` | PPO shipped before the alignment (12-sector Optuna 2x64, trained at 0.40 m/s, no slew limiter) |
| `1f0badc_{ddqn,ppo}.{npz,pt}` | The first RL models (commit 1f0badc, Phase 3 baseline: 12-sector, 2x128, 7 DDQN actions) |
| `phase2_ddqn.{npz,pt}` | DDQN retrained with the slew limiter at 0.40 m/s (briefly shipped; replaced by the 0.35 m/s model) |

Older versions that are already in the repo are not copied here: `../baseline/` holds the v2 models
(commit 7a09778) and `../tuned/` the tuning runs (`tuned/ddqn_24sector` = `head_ddqn`, `tuned/ppo_optuna_best` = `head_ppo`).

The current models come from `results/rl_experiments/retrain_035/train_all.py` (0.35 m/s, slew limiter).
