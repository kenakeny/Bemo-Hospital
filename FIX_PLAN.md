# Fix plan (from CODEBASE_AUDIT.md)

Repo: `C:\Users\user\ros\student_ws` (ROS 2 Jazzy, ament_python). RL is the only hard requirement;
multi-robot and swarm are bonus. Style: **ponytail** — the smallest complete change, no new
abstractions/options, keep the codebase's structure, one small test per non-trivial branch,
`shortcut: <limit>, <when to upgrade>` comments for known limits.

## Hard rules for every worker

- **Do not run WSL, Gazebo, ROS launch files or `colcon`.** Pure-Python tests only.
- **Do not commit, push, or switch branches.** Leave changes in the working tree.
- **Touch only the files you own** (listed per worker). Another worker owns the rest.
- **Do not touch** `results/`, `src/robot_workshop/models/` (shipped `.npz`), `models/baseline/`,
  `CODEBASE_AUDIT.md`, or the existing uncommitted benchmark files.
- Test command (from the repo root, PowerShell):
  ```
  $env:PYTHONPATH="src/robot_workshop;src/hospital_obstacles;tools"; python -m pytest -q src
  ```
  It must stay green (90 tests passed before these changes).

---

## Worker `quickfix` — three small bugs

Owns: `src/robot_workshop/robot_workshop/delivery_manager.py`,
`src/robot_workshop/robot_workshop/scenario_core.py`, `tools/run_scenarios.py`,
`src/robot_workshop/test/test_scenario_core.py`.

1. **Scan timestamps** — `delivery_manager.py:234-238`. `on_scan` / `on_rear_scan` call
   `scan_from_msg(msg, stamp=self.now())`, which throws away the LaserScan header stamp, so a stale
   scan looks fresh. Drop `stamp=self.now()` so `scan_from_msg` (`scenario_core.py:49`) uses the
   header stamp. First read `scan_from_msg` and every place `scan.stamp` is compared against
   `self.now()` (grep `stamp`) and confirm both are on the same clock (sim time, `use_sim_time`).
   If `scan_from_msg` falls back to something else when the header stamp is zero, keep that fallback.
2. **Ghost-wall flush runs every 2 s** — `scenario_core.py:802-806`. Once `NO_ROUTE` has lasted
   10 s, `self.layer.cells.clear()` runs on every replan (every 2 s) for the rest of the wait,
   wiping real obstacles too. Make it run **once per no-route episode**: a boolean set when the flush
   runs and reset wherever `self.no_route_since` is reset to `None`. Add one unit test in
   `test_scenario_core.py` (follow the existing `CoreTests` style) proving the flush happens once.
3. **CLI** — `tools/run_scenarios.py:353`: `choices=["pursuit", "pid"]` → add `"ddqn", "ppo"`
   (the `run()` function already accepts them).

Done = tests green; post the diff summary and pytest tail to the board.

---

## Worker `rlalign` — make the live RL inputs match training

Owns: `tools/rl_env.py`, `src/robot_workshop/robot_workshop/hospital_nav_core.py`,
`src/robot_workshop/robot_workshop/rl_policy.py`, `src/robot_workshop/test/test_rl.py`.

The policy is trained in `tools/rl_env.py` (`HospitalRLEnv`) but runs live/offline through
`Navigator.step` (`hospital_nav_core.py:315-332`). Three mismatches:

| What | Training (`rl_env.py`) | Deploy (`Navigator`) |
|---|---|---|
| Lookahead of the RL target | 0.60 | `self.lookahead` = 0.486 offline, 0.756 live (scaled with speed) |
| Decision rate | 10 Hz (`dt=0.10`, 2 × 0.05 s substeps) | 20 Hz (every 0.05 s tick) |
| Command smoothing | none — `motion_step` uses raw (v, w) | `delivery_manager.send()` slew limits `ACCEL_UP, ACCEL_DOWN, ANG_ACCEL = 0.7, 2.0, 3.5` |

Changes:

1. Add one constant `RL_LOOKAHEAD = 0.60` in `rl_policy.py`. Use it in `rl_env.py` as the
   default `lookahead`, and in the `Navigator` RL branch instead of `self.lookahead` for
   `find_lookahead` (pursuit/PID and the RL stall fallback keep `self.lookahead`).
2. **Hold each RL action for 2 ticks** in `Navigator` (query the policy on every other 0.05 s tick,
   reuse the last (v, w) otherwise). Reset the hold in `set_path` and when leaving fallback.
   The front-stop / slow-down code after the branch still runs every tick.
3. **Speed cap**: the RL policy must not be driven faster than the env's training max speed. Read
   `HospitalRLEnv`'s `speed` default; cap `RLPolicyController.speed` at that value in
   `Navigator.__init__` and `set_speed` (one `min`). Put the value next to `RL_LOOKAHEAD`.
4. **Env smoothing**: in `HospitalRLEnv.step`, apply the same slew limits as
   `delivery_manager.send()` (read it first: 0.7 m/s² up, 2.0 m/s² down, 3.5 rad/s² angular) per
   0.05 s substep to the robot's actual `self.cur_v / self.cur_w`, moving toward the commanded
   (v, w); integrate `motion_step` with the actual values. Zero them in `reset()` and `__init__`.
   Keep `self.prev_v` meaning what the live controller feeds as `prev_v` (check
   `RLPolicyController` — keep both sides identical).
5. Check whether the offline simulator (`tools/run_scenarios.py` / `MissionController`) applies the
   same slew limits. **Do not edit `run_scenarios.py`** (owned by `quickfix`); just report it.
6. Tests in `test_rl.py`: (a) the Navigator RL branch calls the policy once per 2 ticks;
   (b) the env slew limit holds (`|Δv| ≤ 0.7*0.05` up per substep from rest);
   (c) the RL target uses 0.60 whatever `Navigator(lookahead=...)` is. Keep tests tiny, use the
   existing helpers/fixtures in that file (random-weight `.npz` in `tmp_path`).

Do **not** retrain and do not touch the shipped models. Done = tests green; post the diff summary,
the pytest tail, and the answer to item 5.

---

## Worker `verifier` — check, don't fix

Owns nothing. When `quickfix` or `rlalign` posts `[done]`, read the diff (`git diff -- <their files>`),
run the test command, and check: smallest change? edge cases (zero stamps, hold reset on new path,
fallback path untouched)? nothing outside the owned files? Post concrete problems to the author by
`@name`; post `@coordinator [done]` with a verdict when both pass.

---

## Phase 2 (after the verifier passes) — retrain, never promote blindly

Coordinator hands this to a `trainer` worker:

- Train into `results/rl_experiments/` only (`tools/train_24sector.py` with `TUNED_DIR` overridden,
  or `tools/train_rl.py --out-dir results/rl_experiments`), DDQN 24-sector and PPO, run in the
  background, log to a file.
- Evaluate the new models offline against the shipped ones on static + dynamic
  (`run_scenarios.run(sc, "astar", speed=0.35, controller=...)` with the model path env override).
- **Promote (`--promote` / copy into `src/robot_workshop/models/`) only if completion is equal and
  collisions/time are not worse.** Otherwise leave the shipped models and report the numbers.
- No Gazebo.

## Skipped on purpose

- Panel helper de-duplication (risky right before submission).
- SLAM odometry interpolation (bonus; only if maps smear).
- Heavy-traffic tuning (a test, not a requirement).
