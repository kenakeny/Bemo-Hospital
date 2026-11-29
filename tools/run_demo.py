#!/usr/bin/env python3
"""Offline run of the 3 demo scenarios with both combinations (no ROS needed).

AI-ASSISTED (Claude).
    python3 tools/run_demo.py            ->  results/demo/{dijkstra_pursuit,astar_pid}/ + results/demo/COMPARISON.md
"""
import csv
import os
import subprocess
import sys

ROOT = os.path.join(os.path.dirname(os.path.abspath(__file__)), "..")
COMBOS = (("dijkstra", "pursuit"), ("astar", "pid"))
SCENARIOS = ("static", "dynamic", "emergency_reroute")


def main():
    procs = []
    for algo, ctl in COMBOS:
        out = os.path.join(ROOT, "results", "demo", "%s_%s" % (algo, ctl))
        for sc in SCENARIOS:
            procs.append(subprocess.Popen(
                [sys.executable, os.path.join(ROOT, "tools", "run_scenarios.py"), "--scenario", sc,
                 "--algorithm", algo, "--controller", ctl, "--out", os.path.join(out, sc)],
                stdout=subprocess.DEVNULL))
    for p in procs:
        p.wait()
    rows = []
    for algo, ctl in COMBOS:
        for sc in SCENARIOS:
            f = os.path.join(ROOT, "results", "demo", "%s_%s" % (algo, ctl), sc, "summary.csv")
            if os.path.exists(f):
                for r in csv.DictReader(open(f)):
                    rows.append(dict(r, controller=ctl))
    cols = ["scenario", "algorithm", "controller", "completed", "tasks", "sim_s", "distance_m", "replans",
            "wait_s", "expanded", "plan_ms", "static_contact_s", "person_front_s", "near_miss_s", "min_clearance_m", "restricted_zone_s"]
    with open(os.path.join(ROOT, "results", "demo", "COMPARISON.md"), "w") as f:
        f.write("# Demo scenarios: Dijkstra + Pure Pursuit vs A* + PID (offline, saved map)\n\n")
        f.write("| " + " | ".join(cols) + " |\n|" + "---|" * len(cols) + "\n")
        for r in rows:
            f.write("| " + " | ".join(str(r.get(c, "")) for c in cols) + " |\n")
    print(open(os.path.join(ROOT, "results", "demo", "COMPARISON.md")).read())


if __name__ == "__main__":
    main()
