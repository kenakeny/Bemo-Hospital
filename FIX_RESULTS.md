# Fix Results (`FIX_PLAN.md`)

Executed Phases 1 and 2 of `FIX_PLAN.md` in `C:\Users\user\ros\student_ws` without running WSL, Gazebo, ROS launch, `colcon`, or any git commit/push/branch operations. All changes remain in the working tree.

---

## Phase 1 — Code Fixes and Verification

### Worker `quickfix`
Owned files: `src/robot_workshop/robot_workshop/delivery_manager.py`, `src/robot_workshop/robot_workshop/scenario_core.py`, `tools/run_scenarios.py`, `src/robot_workshop/test/test_scenario_core.py`.

1. **Scan timestamps (`delivery_manager.py`, +2/-2)**:
   - Dropped `stamp=self.now()` in `on_scan` and `on_rear_scan` so `scan_from_msg(msg)` preserves the LaserScan header timestamp instead of stamping stale scans as fresh.
   - Confirmed clock alignment: `spawn.launch.py` bridges `/clock`, `/scan`, `/scan_rear` with `use_sim_time: True`, and `delivery_scenario.launch.py` launches `delivery_manager` with `use_sim_time: True`, so `msg.header.stamp` and `DeliveryManager.now()` share Gazebo sim time.
   - Preserved `scan_from_msg`'s zero-stamp fallback (`stamp = s if s > 0.0 else None`), where `scan_is_valid` skips the age check and `DynamicLayer.update_from_scan` skips duplicate-stamp deduplication.
   - *Known limitation outside owned files*: `fleet_node.py:206,209` and `tools/auto_map_tour.py:69` still call `scan_from_msg(msg, stamp=...)` and were left untouched per file ownership rules.
2. **One-shot ghost-wall flush (`scenario_core.py`, +6/-2)**:
   - Added `self._no_route_flushed = False` alongside every `self.no_route_since = None` reset (`__init__`, `_start_next`, `_plan` success) and gated the `waited >= 10.0` `DynamicLayer` clear on `not self._no_route_flushed` so the flush runs at most once per `NO_ROUTE` episode.
3. **CLI controller choices (`tools/run_scenarios.py`, +1/-1)**:
   - Updated `--controller` choices to `["pursuit", "pid", "ddqn", "ppo"]` (verified via `--help`).
4. **Unit tests (`test_scenario_core.py`, +51/-2)**:
   - Added `test_scan_from_msg_uses_header_stamp_and_zero_fallback` and `test_no_route_ghost_wall_flush_runs_once_per_episode`.

### Worker `rlalign`
Owned files: `tools/rl_env.py`, `src/robot_workshop/robot_workshop/hospital_nav_core.py`, `src/robot_workshop/robot_workshop/rl_policy.py`, `src/robot_workshop/test/test_rl.py`.

1. **Shared RL constants (`rl_policy.py`, +2/-0)**:
   - Added `RL_LOOKAHEAD = 0.60` and `RL_MAX_SPEED = 0.40`.
2. **Navigator RL alignment (`hospital_nav_core.py`, +20/-5)**:
   - Capped `RLPolicyController.speed` with `min(..., RL_MAX_SPEED)` in both `Navigator.__init__` and `Navigator.set_speed`.
   - Switched the RL branch in `Navigator.step` to use `RL_LOOKAHEAD` for `find_lookahead` while keeping `self.lookahead` for pursuit, PID, and the RL stall fallback (`fallback_for > 0.0`).
   - Added a 2-tick RL action hold (`_rl_hold`, `_rl_vw`, querying the policy at 10 Hz on every other 0.05 s tick) that resets in `set_path`, `set_speed`, and during/leaving fallback. Front-stop and slow-down logic still runs every tick without mutating `_rl_vw`.
3. **Training env slew smoothing (`tools/rl_env.py`, +18/-4)**:
   - Wired default `speed = RL_MAX_SPEED` and `lookahead = RL_LOOKAHEAD`.
   - Applied the same slew limits as `delivery_manager.send()` (`ACCEL_UP = 0.7`, `ACCEL_DOWN = 2.0`, `ANG_ACCEL = 3.5`, plus immediate `(0.0, 0.0)` stop) per 0.05 s substep on `self.cur_v / self.cur_w` (zeroed in `__init__` and `reset()`), integrating `motion_step` with actual slewed values. Kept `self.prev_v` as commanded `v` so it matches `RLPolicyController.prev_v`.
4. **Offline simulator slew check (Item 5)**:
   - **No**: neither `tools/run_scenarios.py` (lines 225 and 238 pass raw `MissionController.step` `(v, w)` directly into `motion.step`) nor `MissionController` (`scenario_core.py`) applies slew limits. Slew limiting exists only in `DeliveryManager.send()` (`delivery_manager.py:254-270`). `tools/run_scenarios.py` was not edited by `rlalign`.
5. **Unit tests (`test_rl.py`, +73/-1)**:
   - Added speed-cap assertions in `test_rl_controller_and_navigator_wiring`, plus `test_navigator_rl_holds_action_for_two_ticks`, `test_rl_env_slew_limit_from_rest`, and `test_navigator_rl_uses_fixed_lookahead`.

### Worker `verifier` Verdict: **PASS**
- Confirmed file ownership hygiene: only the 8 Phase 1 owned files were modified (all pre-existing uncommitted benchmark files, `results/`, `CODEBASE_AUDIT.md`, `FIX_PLAN.md`, and shipped models were untouched).
- Reviewed diffs and edge cases (zero stamps, single ghost-wall flush and reset sites, 2-tick hold resets, fallback path isolation, env slew matching `delivery_manager.send()`).
- **Pure-Python test suite** (`$env:PYTHONPATH="src/robot_workshop;src/hospital_obstacles;tools"; python -m pytest -q src --ignore=src/robot_workshop/test/test_copyright.py --ignore=src/robot_workshop/test/test_flake8.py --ignore=src/robot_workshop/test/test_pep257.py`):
  - **100 passed, 1 failed** (21.22 s).
  - The 3 ignored files are ROS `ament_*` lint tests unavailable on Windows Python.
  - The 1 failure (`test_rl.py::test_gazebo_benchmark_single_eval_outcomes_and_timing`) is pre-existing and unrelated: it expects `R1/R2/X1/U1` while pre-existing uncommitted `tools/gazebo_benchmark.py` (`SINGLE_EXPECTED_OUTCOMES["emergency"]`) expects `M1/E1`.
  - All 100 unit, scenario, and RL tests — including all 5 new tests — pass.

---

## Phase 2 — Retraining, Offline Evaluation, and Selective Promotion

### Setup and Training (`trainer`)
- **Shipped model resolution**: `FIX_PLAN.md` refers to `src/robot_workshop/models/`, which does not exist in this workspace; `rl_policy.default_model_path()` resolves shipped models to `src/bemo_control/models/bemo_ddqn.npz` (pre-promotion `obs_dim=30`, 24-sector) and `src/bemo_control/models/bemo_ppo.npz` (`obs_dim=18`, 12-sector), both with companion `.pt` checkpoints.
- **Training run**: Executed `tools/train_24sector.py` (`_train_ddqn_24` and `_train_ppo_24`) in parallel with `TUNED_DIR` overridden at runtime to `results/rl_experiments/` (without editing `tools/train_24sector.py` or overwriting `results/RL_24SECTOR.md`).
- **Device & wall time**: CPU (`4` threads/worker per `train_24sector.py`), `883.2 s` total (`ddqn_24sector`: `664.8 s`; `ppo_24sector`: `878.1 s`).
- **Artifacts**: `results/rl_experiments/train_phase2.log`, `results/rl_experiments/train_summary.json`, `results/rl_experiments/eval_summary.json`, `results/rl_experiments/{ddqn,ppo}_24sector.{npz,pt}`.
- **Env validation metrics**:
  - `ddqn_24sector` (`obs_dim=30`): `val-opt` 80.0% success / 20.0% collision (mean return 57.31, score 75.73); `val-hold` 76.7% success / 23.3% collision (mean return 53.02, score 70.30).
  - `ppo_24sector` (`obs_dim=30`): `val-opt` 83.3% success / 16.7% collision (mean return 61.58, score 81.16); `val-hold` 73.3% success / 26.7% collision (mean return 48.94, score 64.89).

### Offline Evaluation (`run_scenarios.run(sc, "astar", speed=0.35, controller=ctl)`)
Evaluated with `BEMO_RL_SHIELD` unset (effective default `'1'` in `Navigator`) and explicit `BEMO_DDQN_MODEL` / `BEMO_PPO_MODEL` overrides. Total collision time is `static_contact_s + person_front_s + person_rear_s` (`0.0 / 0.0 / 0.0` across all runs).

| Model | Obs Dim | Scenario | Completed | Sim Time (s) | Distance (m) | Collision Total (s) | Takeover (%) | Min Clear (m) |
|---|---:|---|---:|---:|---:|---:|---:|---:|
| `shipped_ddqn` | 30 | `static` | 3/3 | 159.3 | 45.8 | 0.0 | 0.0 | 0.47 |
| `new_ddqn_24s` | 30 | `static` | 3/3 | **156.6** | 45.8 | 0.0 | 0.0 | 0.55 |
| `shipped_ddqn` | 30 | `dynamic` | 3/3 | 182.6 | 50.7 | 0.0 | 0.0 | 0.45 |
| `new_ddqn_24s` | 30 | `dynamic` | 3/3 | **178.3** | 50.9 | 0.0 | 0.0 | 0.53 |
| `shipped_ddqn` | 30 | `emergency` | 3/4 (1 denied) | 258.5 | 72.3 | 0.0 | 0.0 | 0.45 |
| `new_ddqn_24s` | 30 | `emergency` | 3/4 (1 denied) | **225.1** | 67.4 | 0.0 | 0.0 | 0.49 |
| `shipped_ppo` | 18 | `static` | 3/3 | 151.6 | 47.4 | 0.0 | 0.0 | 0.47 |
| `new_ppo_24s` | 30 | `static` | 3/3 | 160.6 | 46.8 | 0.0 | 2.0 | 0.62 |
| `shipped_ppo` | 18 | `dynamic` | 3/3 | 177.8 | 52.6 | 0.0 | 0.0 | 0.46 |
| `new_ppo_24s` | 30 | `dynamic` | 3/3 | 178.5 | 52.0 | 0.0 | 1.8 | 0.57 |
| `shipped_ppo` | 18 | `emergency` | 3/4 (1 denied) | 226.0 | 69.9 | 0.0 | 0.0 | 0.50 |
| `new_ppo_24s` | 30 | `emergency` | 3/4 (1 denied) | 221.5 | 66.4 | 0.0 | 0.0 | 0.60 |

### Promote Rule Decision (evaluated strictly on `static` + `dynamic`)
- **DDQN — PROMOTED**: Completion stayed `3/3` and collisions stayed `0.0 s` on both `static` and `dynamic`, while sim time improved from `159.3 s` to `156.6 s` (-2.7 s) on `static` and from `182.6 s` to `178.3 s` (-4.3 s) on `dynamic` (with zero shield takeover and higher minimum clearance, plus a 33.4 s reduction on `emergency`). Promoted `results/rl_experiments/ddqn_24sector.{npz,pt}` to `src/bemo_control/models/bemo_ddqn.{npz,pt}` (SHA256 verified).
- **PPO — NOT PROMOTED (kept shipped)**: Completion (`3/3`) and collisions (`0.0 s`) matched, but sim time was slower on both `static` (`160.6 s` vs `151.6 s`, +9.0 s) and `dynamic` (`178.5 s` vs `177.8 s`, +0.7 s), and safety-shield takeover rose from `0.0%` to `2.0%` / `1.8%`. Left `src/bemo_control/models/bemo_ppo.{npz,pt}` untouched.

### Post-Promotion Test Check
- Re-ran the pure-Python `pytest` suite after promoting `bemo_ddqn.{npz,pt}`: **100 passed, 1 failed** (20.11 s), identical to the pre-promotion verifier result (same single pre-existing `test_gazebo_benchmark_single_eval_outcomes_and_timing` mismatch).

---

## Limits and Caveats
- **No live Gazebo / ROS 2 / colcon check**: Per hard rules, neither ROS 2 build/launch nor Gazebo closed-loop execution was run. Note also that `install/bemo_control/share/bemo_control/models/` is not rebuilt without `colcon`, so when running in ROS 2 later you should rebuild or reinstall `bemo_control` (or ensure `default_model_path` resolves the source tree) to pick up the promoted `bemo_ddqn.npz`.
- **Offline simulator slew gap**: Because `tools/run_scenarios.py` does not apply `DeliveryManager.send()` slew limits, the offline comparison above does not measure slew-limited dynamics directly; Gazebo validation is still needed to confirm the live sim-to-real improvement of the slew-aligned DDQN policy.
- **Uncommitted working tree**: Nothing was committed, pushed, or branched. Pre-existing uncommitted benchmark files, `CODEBASE_AUDIT.md`, `FIX_PLAN.md`, and `models/baseline/` remain untouched.
