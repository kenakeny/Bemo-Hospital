# AI Assistance Disclosure

In accordance with course academic integrity guidelines, this project transparently discloses the use of AI coding assistance during development.

## Scope of Assistance
- **Phase 1 / Assignment 1 Refinements:** Safety hardening (rear LiDAR integration, scan validity checks, room-specific exit exemptions, dynamic ray clearing, and rollout obstacle evasion) and regression tests.
- **Phase 2 — Multi-Robot Environment:** Parameterized BEMO URDF (`bemo.urdf.xacro`), namespaced multi-robot controller configuration (`bemo_controllers_multi.yaml`), multi-robot Gazebo Harmonic launch (`multi_spawn.launch.py`), and RViz2 multi-robot setup (`multi_bemo.rviz`).
- **Phase 3 — Reinforcement Learning:** the training environment (`tools/rl_env.py`), the DDQN and PPO trainers (`tools/train_24sector.py`, `tools/train_rl.py`), Optuna tuning scripts, the NumPy inference controller (`rl_policy.py`), the safety layer around the policy (front stop, `wall_guard`, stall fallback), the Lab 9 style hybrid option (`hybrid_ddqn` / `hybrid_ppo` in `hospital_nav_core.py`), the reproduction script (`results/rl_experiments/retrain_035/train_shipped.py`), benchmarks and tests. Code reviews were also run with Gemini; its findings were checked one by one and only the confirmed ones were applied.
- **Phase 4 — Swarm Intelligence & Coordination:** Pure-Python Discrete PSO task scheduler (aligned with Lectures 8 & 9), inter-robot `/fleet/*` communication schemas, 3-layer collision/deadlock control (`swarm_core.py`), ROS 2 fleet node (`fleet_node.py`), multi-robot launch (`multi_delivery.launch.py`), unit tests, and offline parallelism benchmarks.
- **Natural-language orders (proof of concept):** `llm_dispatcher.py` turns a typed order ("bring blood from the lab to ICU asap") into delivery tasks using Gemini or a local Ollama model, plus the `/api/nl_order` endpoint in the control panels. Whatever the model returns is clamped and checked against the same place list and access rules as a hand-typed task, and there's a regex fallback that works with no network at all.
- **Documentation & Diagrams:** High-Level Design (HLD), Low-Level Design (LLD), and sequence diagrams.

## Course starter code
Some modules are adapted from the course lab solutions, not written from scratch:

| Our file | Adapted from (course repo) |
| --- | --- |
| `robot_workshop/controllers.py` (PID, pure pursuit, lookahead) | `starters/algorithms/control.py` |
| `robot_workshop/motion.py` (robot spec, unicycle step, slew limits) | `starters/algorithms/motion.py` |
| `robot_workshop/grid_tools.py` (occupancy grid conversion, inflation) | `starters/lab04/grid_tools.py` |
| hybrid switching rule (`hybrid_*` controllers) | `starters/lab09/hybrid.py` |

The changes on top are mostly hospital-specific: rear LiDAR, the access-controlled rooms, the RL observation and the safety layer.

All architecture decisions, parameter choices, testing, and verification were reviewed and directed by the student.
