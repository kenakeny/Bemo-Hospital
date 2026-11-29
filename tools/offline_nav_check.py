#!/usr/bin/env python3
"""Offline end-to-end check: map -> inflate -> A* -> controller -> unicycle model.

AI-ASSISTED (Claude). No ROS or Gazebo needed. It builds a ground-truth occupancy
grid of the compact hospital (from tools/make_world_compact.py), pretends SLAM
produced it, and drives every department-to-department route with the workshop's
own planner and controllers.  What it does NOT model: SLAM noise/drift, LiDAR
gaps between shelf items, wheel slip, moving people.

    python3 tools/offline_nav_check.py                    # pursuit, all 56 routes
    python3 tools/offline_nav_check.py --controller pid
    python3 tools/offline_nav_check.py --route Pharmacy Ward --png route.png
"""
import argparse
import math
import os
import sys
import time

import numpy as np

HERE = os.path.dirname(os.path.abspath(__file__))
sys.path.insert(0, os.path.join(HERE, "..", "src", "robot_workshop"))
sys.path.insert(0, HERE)

import make_world_compact as mw                                        # noqa: E402
from robot_workshop.grid_tools import GridInfo                          # noqa: E402
from robot_workshop.hospital_nav_core import (PLACES, Navigator,        # noqa: E402
                                              plan_route, summarize)
from robot_workshop.motion import ROBOT, Pose, step                    # noqa: E402
from robot_workshop.restricted_zones import RESTRICTED_ZONES           # noqa: E402

RES = 0.05
OFFX, OFFY = mw.SPAWN   # map = world - spawn (the dock, 1.5 / 7.0)


def build_truth():
    mw.build_walls(); mw.build_floor(); mw.build_props()
    info = GridInfo(RES, -3.0, -9.0, int(28 / RES), int(18 / RES))
    grid = np.full((info.height, info.width), -1, dtype=np.int8)
    # inside the building = known free, solids = occupied (map frame)
    def cells(x0, y0, x1, y1):
        c0 = int(math.floor((x0 - OFFX - info.origin_x) / RES)); c1 = int(math.ceil((x1 - OFFX - info.origin_x) / RES))
        r0 = int(math.floor((y0 - OFFY - info.origin_y) / RES)); r1 = int(math.ceil((y1 - OFFY - info.origin_y) / RES))
        return slice(max(r0, 0), r1), slice(max(c0, 0), c1)
    grid[cells(0, 0, mw.W, mw.H)] = 0
    for _, x0, y0, x1, y1 in mw.OBST:
        grid[cells(x0, y0, x1, y1)] = 100
    return grid, info


def truth_distance_fn(grid, info):
    """Distance from a world point (map frame) to the nearest occupied cell, in m."""
    from scipy import ndimage
    occ = grid >= 65
    dist = ndimage.distance_transform_edt(~occ) * RES
    def d(x, y):
        c = int((x - info.origin_x) / RES); r = int((y - info.origin_y) / RES)
        return dist[r, c] if 0 <= r < dist.shape[0] and 0 <= c < dist.shape[1] else 0.0
    return d


def run_route(grid, info, dist, a, b, controller, radius, speed, lookahead, auth=3, max_s=400, smooth=True):
    start = PLACES[a]; goal = PLACES[b]
    plan = plan_route(grid, info, start, goal, radius, True, authorization=auth, smooth=smooth)
    if not plan["ok"]:
        return {"ok": False, "why": plan["message"][:60]}
    path = plan["path_xy"]
    nav = Navigator(speed=speed, lookahead=lookahead, controller=controller)
    nav.set_path(path)
    d0 = path[1] - path[0] if len(path) > 1 else np.array([1.0, 0.0])
    pose = Pose(path[0][0], path[0][1], math.atan2(d0[1], d0[0]))
    traj = [(0.0, pose.x, pose.y, pose.theta)]
    min_clear, t, status = 9.0, 0.0, "moving"
    while t < max_s:
        v, w, status = nav.step(pose)
        if status == "arrived":
            break
        pose = step(pose, v, w, nav.dt)
        t += nav.dt
        traj.append((t, pose.x, pose.y, pose.theta))
        min_clear = min(min_clear, dist(pose.x, pose.y))
    rep = summarize(path, traj, status if status == "arrived" else "timeout", t, {})
    rep.update(ok=status == "arrived", min_clearance_m=round(min_clear, 3),
               collided=min_clear < ROBOT.footprint_radius, path=path, traj=traj, blocked=plan["blocked"])
    return rep


def main():
    ap = argparse.ArgumentParser()
    ap.add_argument("--controller", default="pursuit", choices=["pursuit", "pid"])
    ap.add_argument("--radius", type=float, default=0.40)
    ap.add_argument("--speed", type=float, default=0.20)
    ap.add_argument("--lookahead", type=float, default=0.45)
    ap.add_argument("--route", nargs=2)
    ap.add_argument("--auth", type=int, default=3, help="task authorization (1 = no ICU/OT, 2 = +ICU, 3 = +OT, 0 = override)")
    ap.add_argument("--no-smooth", action="store_true", help="old 4-connected A* only")
    ap.add_argument("--png")
    a = ap.parse_args()
    grid, info = build_truth()
    dist = truth_distance_fn(grid, info)
    if a.route:
        r = run_route(grid, info, dist, *a.route, a.controller, a.radius, a.speed, a.lookahead, auth=a.auth, smooth=not a.no_smooth)
        print({k: v for k, v in r.items() if k not in ("path", "traj", "blocked")})
        if a.png and r.get("ok") is not None and "path" in r:
            from robot_workshop.hospital_nav_core import save_plot
            save_plot(a.png, grid, info, r["blocked"], r["path"], r["traj"], f"{a.route[0]} -> {a.route[1]} ({a.controller})")
        return
    names = list(PLACES)
    ok = n = coll = 0
    tot_len = tot_time = 0.0; wiggle = []
    worst_ct, worst = 0.0, None
    t0 = time.time()
    fails = []
    for s in names:
        for g in names:
            if s == g:
                continue
            n += 1
            r = run_route(grid, info, dist, s, g, a.controller, a.radius, a.speed, a.lookahead, auth=a.auth, smooth=not a.no_smooth)
            if r["ok"] and not r["collided"]:
                ok += 1
                tot_len += r["driven_distance_m"]; tot_time += r["duration_s"]
                if r["max_cross_track_error_m"] > worst_ct:
                    worst_ct, worst = r["max_cross_track_error_m"], (s, g)
            else:
                coll += bool(r.get("collided"))
                fails.append((s, g, r.get("why") or ("collision, min clearance %.2f m" % r.get("min_clearance_m", -1)
                                                       if r.get("collided") else "timeout")))
    print(f"controller={a.controller} radius={a.radius} speed={a.speed} lookahead={a.lookahead}")
    print(f"mean driven distance {tot_len / max(ok, 1):.2f} m, mean time {tot_time / max(ok, 1):.1f} s")
    print(f"{ok}/{n} routes drove to the goal without touching anything; {coll} collisions; "
          f"worst cross-track {worst_ct:.3f} m on {worst}; {time.time() - t0:.0f} s")
    for f in fails[:15]:
        print("  FAIL", f)


if __name__ == "__main__":
    main()
