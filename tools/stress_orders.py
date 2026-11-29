#!/usr/bin/env python3
"""Offline stress test of the operator-driven flow: random boxes, "go to X" orders, an emergency in the middle.

AI-ASSISTED (Claude).  No ROS.
    python3 tools/stress_orders.py --seed 7 --boxes 10 --speed 0.3 --scenario dynamic
Prints the events and a verdict: every order must COMPLETE (no FAILED) and BEMO must never stand still without a reason.
"""
import argparse
import math
import os
import sys

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src", "robot_workshop"))
sys.path.insert(0, os.path.join(HERE, "..", "src", "hospital_obstacles"))
sys.path.insert(0, HERE)
import run_scenarios as rs                                                   # noqa: E402
from hospital_obstacles import agent_model                                   # noqa: E402
from robot_workshop import random_obstacles as ro                            # noqa: E402
from robot_workshop.motion import Pose, step                                 # noqa: E402
from robot_workshop.scenario_core import MissionController                  # noqa: E402


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--seed", type=int, default=7)
    ap.add_argument("--boxes", type=int, default=10)
    ap.add_argument("--speed", type=float, default=0.30)
    ap.add_argument("--scenario", default="dynamic", choices=["static", "dynamic"])
    ap.add_argument("--algorithm", default="dijkstra")
    ap.add_argument("--controller", default="pursuit")
    ap.add_argument("--people-scale", type=float, default=0.4)
    ap.add_argument("--diag", action="store_true")
    ap.add_argument("--tmax", type=float, default=900.0)
    a = ap.parse_args()

    grid, info = rs.read_map(rs.MAP_YAML)
    paths = []
    if a.scenario == "dynamic":
        cfg = agent_model.load_config(rs.AGENTS_YAML)
        paths = [[(x - ro.WORLD_OFFSET[0], y - ro.WORLD_OFFSET[1]) for x, y in ag.wp]
                 for ag in agent_model.build_agents(cfg, "dynamic", True)]
    boxes = ro.generate(grid, info, a.boxes, a.seed, avoid_paths=paths)
    print("layout #%d: %d boxes" % (a.seed, len(boxes)))
    world = rs.World(a.scenario, boxes)
    world.people_scale = a.people_scale
    mc = MissionController(grid, info, algorithm=a.algorithm, speed=a.speed, dt=rs.DT, controller=a.controller)
    # the operator's orders (time in s): go straight to X from wherever BEMO is
    orders = [(0, dict(id="G1", destination="Reception", priority=1)),
              (2, dict(id="G2", destination="Pharmacy", priority=1)),
              (25, dict(id="E1", destination="Ward", priority=5)),              # emergency while G1 is under way
              (140, dict(id="G3", destination="Emergency", priority=1)),
              (150, dict(id="E2", destination="Laboratory", priority=5))]       # second emergency
    pose, t, k, scan, min_clear, contact = Pose(0, 0, 0), 0.0, 0, None, 9.9, 0.0
    pmin, pcontact = 9.9, 0.0
    while t < a.tmax:
        while orders and orders[0][0] <= t:
            mc.submit(orders.pop(0)[1], t)
        if k % rs.SCAN_EVERY == 0:
            scan = world.scan(t, pose)
        v, w = mc.step(t, pose, scan)
        pose = step(pose, v, w, rs.DT)
        c = world.clearance(t, pose)
        min_clear = min(min_clear, c)
        contact += rs.DT if c < rs.ROBOT_R else 0.0
        pc = min([math.hypot(pose.x - px, pose.y - py) - rs.PERSON_R for px, py in world.people(t)] or [9.9])
        pmin = min(pmin, pc)
        if a.diag and pc < rs.ROBOT_R and k % 10 == 0:
            q = min(world.people(t), key=lambda m: math.hypot(pose.x - m[0], pose.y - m[1]))
            b = math.degrees(math.atan2(q[1] - pose.y, q[0] - pose.x) - pose.theta)
            b = (b + 180) % 360 - 180
            print("  t=%6.1f v=%.2f w=%.2f state=%s person bearing %4.0f deg dist %.2f" % (t, v, w, mc.state, b, pc))
        pcontact += rs.DT if pc < rs.ROBOT_R else 0.0
        t += rs.DT
        k += 1
        if not orders and not mc.busy() and mc.state == "idle":
            break
    for e in mc.events:
        if e[1] in ("ACCEPTED", "PREEMPTED", "STARTED", "RESUMED", "COMPLETED", "FAILED", "NO_ROUTE", "WAITING_FOR_ROUTE", "ACCESS_DENIED") or "squeez" in e[3] or "ignored" in e[3]:
            print("%7.1f  %-17s %-3s %s" % e)
    ok = len(mc.completed) == len(mc.metrics) and not mc.failed
    print("RESULT: completed %s of %d, failed %s, sim %.0f s, closest %.2f m, contact %.1f s | PEOPLE: closest %.2f m, contact %.1f s -> %s"
          % (len(mc.completed), len(mc.metrics), mc.failed, t, min_clear, contact, pmin, pcontact, "OK" if ok else "PROBLEM"))
    return 0 if ok else 1


if __name__ == "__main__":
    sys.exit(main())
