# AI Assistance Disclosure

In accordance with course academic integrity guidelines, this project transparently discloses the use of AI coding assistance during development.

## Scope of Assistance
- **Phase 1 / Assignment 1 Refinements:** Safety hardening (rear LiDAR integration, scan validity checks, room-specific exit exemptions, dynamic ray clearing, and rollout obstacle evasion) and regression tests.
- **Phase 2 — Multi-Robot Environment:** Parameterized BEMO URDF (`bemo.urdf.xacro`), namespaced multi-robot controller configuration (`bemo_controllers_multi.yaml`), multi-robot Gazebo Harmonic launch (`multi_spawn.launch.py`), and RViz2 multi-robot setup (`multi_bemo.rviz`).
- **Phase 4 — Swarm Intelligence & Coordination:** Pure-Python Discrete PSO task scheduler (aligned with Lectures 8 & 9), inter-robot `/fleet/*` communication schemas, 3-layer collision/deadlock control (`swarm_core.py`), ROS 2 fleet node (`fleet_node.py`), multi-robot launch (`multi_delivery.launch.py`), unit tests, and offline parallelism benchmarks.
- **Documentation & Diagrams:** High-Level Design (HLD), Low-Level Design (LLD), and sequence diagrams.

All architecture decisions, parameter choices, testing, and verification were reviewed and directed by the student.
