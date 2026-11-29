#!/usr/bin/env python3
"""BEMO Multi-Robot Fleet Control Panel (A1-style sidebar UI for Gazebo + ROS 2).

Run in WSL after sourcing ROS 2, arc_ws, and student_ws:
    source /opt/ros/jazzy/setup.bash
    source ~/arc_ws/install/setup.bash
    source install/setup.bash
    python3 tools/multi_control_panel.py          # open http://localhost:8766

Designed to sit right next to the Gazebo Harmonic window, matching the clean
A1 BEMO Control Panel workflow while controlling all 3 BEMO robots (bemo_1 Teal,
bemo_2 Orange, bemo_3 Purple) via Discrete PSO and /fleet/* topics.
"""
from __future__ import annotations

import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import threading
import time
from collections import deque
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "src", "robot_workshop"))

from robot_workshop.hospital_nav_core import PLACES  # noqa: E402
from robot_workshop.restricted_zones import RESTRICTED_ZONES, zone_for_place  # noqa: E402
from robot_workshop.swarm_core import DEFAULT_ROBOT_IDS  # noqa: E402

OBSTACLE_SCENARIOS = ("static", "dynamic", "high_traffic")
AUTH_LEVELS = (0, 1, 2, 3)

LEFTOVER_MARKERS = (
    "gz sim", "gz-sim", "gz_sim", "ruby", "ros_gz_bridge", "parameter_bridge",
    "fleet_node", "delivery_manager", "hospital_nav", "obstacle_mover",
    "multi_delivery.launch", "multi_spawn.launch", "robot_state_publisher",
    "controller_manager", "spawner", "amcl", "map_server", "lifecycle_manager",
    "ros_gz_sim", "rviz2",
)


def needed_authorization(*places: str) -> int:
    """Smallest authorization level that allows visiting all given places."""
    level = 1
    for place in places:
        if not place:
            continue
        zone = zone_for_place(place)
        if zone is not None:
            level = max(level, zone.required_authorization)
    return level


def choose_authorization(body: dict, *places: str) -> int:
    raw = body.get("authorization", "auto")
    if raw in ("auto", None, ""):
        return needed_authorization(*places)
    value = int(raw)
    return value if value in AUTH_LEVELS else 1


def kill_leftovers() -> int:
    """Stop leftover Gazebo/ROS 2 processes from an earlier run (Linux/WSL only)."""
    if not os.path.isdir("/proc"):
        return 0
    mine = set()
    pid = os.getpid()
    while pid > 1 and pid not in mine:
        mine.add(pid)
        try:
            with open(f"/proc/{pid}/stat", encoding="utf-8") as f:
                pid = int(f.read().rsplit(")", 1)[1].split()[1])
        except (OSError, ValueError, IndexError):
            break

    victims = []
    for name in os.listdir("/proc"):
        if not name.isdigit() or int(name) in mine:
            continue
        try:
            with open(f"/proc/{name}/cmdline", "rb") as f:
                cmd = f.read().replace(b"\0", b" ").decode("utf-8", "ignore")
        except OSError:
            continue
        if "multi_control_panel.py" in cmd or not cmd.strip():
            continue
        if any(m in cmd for m in LEFTOVER_MARKERS) and (
            "ros" in cmd or "gz" in cmd or "ruby" in cmd or "rviz" in cmd
        ):
            victims.append(int(name))

    for sig in (signal.SIGINT, signal.SIGKILL):
        for v in victims:
            try:
                os.kill(v, sig)
            except OSError:
                pass
        time.sleep(1.5 if sig == signal.SIGINT else 0.0)
    return len(victims)


def build_preset_tasks(preset: str, counter_fn) -> list[dict]:
    """One-click multi-robot demo task payloads."""
    if preset == "routine_batch":
        specs = [
            ("Pharmacy", "Ward", 1, 1, "medication"),
            ("Laboratory", "Reception", 1, 1, "lab_report"),
            ("Emergency", "Pharmacy", 2, 1, "trauma_kit"),
            ("Reception", "Laboratory", 1, 1, "intake_samples"),
            ("Ward", "Emergency", 2, 1, "iv_packs"),
            ("Pharmacy", "ICU", 2, 2, "icu_infusion"),
        ]
        return [
            {
                "id": f"B{counter_fn()}",
                "pickup": p,
                "destination": d,
                "priority": prio,
                "authorization": auth,
                "payload": pay,
            }
            for p, d, prio, auth, pay in specs
        ]
    if preset == "unauthorized_ot":
        return [{
            "id": f"UNAUTH-{counter_fn()}",
            "pickup": "Pharmacy",
            "destination": "Operating_Theatre",
            "priority": 2,
            "authorization": 1,
            "payload": "unauthorized_test",
        }]
    raise ValueError(f"Unknown preset: {preset}")


class MultiRosBackend:
    """Bridges the A1-style web UI with the live ROS 2 multi-robot fleet topics."""

    def __init__(self, mock: bool = False):
        self.mock = mock
        self.lock = threading.Lock()
        self.proc: subprocess.Popen | None = None
        self.cfg: dict = {}
        self.counter = 0

        self.beacons: dict[str, dict] = {}
        self.reservations: dict[str, dict] = {}
        self.assignments: deque = deque(maxlen=25)
        self.events: deque = deque(maxlen=40)
        self.summary: dict = {}
        self.last_wall = 0.0
        self.error: str | None = None

        if not mock:
            if not shutil.which("ros2"):
                self.error = "ros2 not found — source ROS 2 Jazzy, ~/arc_ws/install/setup.bash, and install/setup.bash"
                self.node = None
                self.task_pub = None
                return
            import rclpy
            from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
            from std_msgs.msg import String

            self.String = String
            rclpy.init()
            self.node = rclpy.create_node("bemo_multi_control_panel")
            self.task_pub = self.node.create_publisher(String, "/delivery_tasks", 10)

            latched_qos = QoSProfile(
                depth=20,
                reliability=ReliabilityPolicy.RELIABLE,
                durability=DurabilityPolicy.TRANSIENT_LOCAL,
            )
            self.node.create_subscription(String, "/fleet/state", self._on_beacon, 30)
            self.node.create_subscription(String, "/fleet/reservations", self._on_reservation, 30)
            self.node.create_subscription(String, "/fleet/assignments", self._on_assignment, latched_qos)
            self.node.create_subscription(String, "/fleet/status", self._on_status, 20)
            threading.Thread(target=rclpy.spin, args=(self.node,), daemon=True).start()
        else:
            self.node = None
            self.task_pub = None

    def _next_id(self) -> int:
        self.counter += 1
        return self.counter

    def _on_beacon(self, msg):
        try:
            data = json.loads(msg.data)
        except ValueError:
            return
        rid = data.get("robot_id")
        if not rid:
            return
        with self.lock:
            data["_wall"] = time.time()
            self.beacons[rid] = data
            self.last_wall = data["_wall"]

    def _on_reservation(self, msg):
        try:
            data = json.loads(msg.data)
        except ValueError:
            return
        rid = data.get("robot_id")
        if not rid:
            return
        with self.lock:
            data["_wall"] = time.time()
            self.reservations[rid] = data

    def _on_assignment(self, msg):
        try:
            data = json.loads(msg.data)
        except ValueError:
            return
        with self.lock:
            data["_wall"] = time.time()
            self.assignments.appendleft(data)

    def _on_status(self, msg):
        try:
            data = json.loads(msg.data)
        except ValueError:
            return
        with self.lock:
            if "summary" in data and isinstance(data["summary"], dict):
                self.summary = data["summary"]
            ev = data.get("event")
            if ev:
                self.events.appendleft({
                    "time": time.strftime("%H:%M:%S"),
                    "event": ev,
                    "detail": data.get("detail", ""),
                })

    def meta(self) -> dict:
        return {
            "places": list(PLACES.keys()),
            "scenarios": list(OBSTACLE_SCENARIOS),
            "restricted": {z.name: z.required_authorization for z in RESTRICTED_ZONES},
            "error": self.error,
        }

    def start_stack(self, body: dict) -> dict:
        scenario = body.get("scenario", body.get("obstacle_scenario", "dynamic"))
        if scenario not in OBSTACLE_SCENARIOS:
            scenario = "dynamic"
        rviz = "true" if body.get("rviz", True) else "false"
        headless = "true" if body.get("headless", False) else "false"

        if self.mock:
            self.cfg = {"scenario": scenario, "rviz": rviz, "headless": headless}
            self.events.appendleft({"time": time.strftime("%H:%M:%S"), "event": "MOCK_START", "detail": str(self.cfg)})
            return {"ok": True}

        if self.error:
            return {"ok": False, "error": self.error}

        self.stop_stack()
        killed = kill_leftovers()
        cmd = [
            "ros2", "launch", "robot_workshop", "multi_delivery.launch.py",
            f"obstacle_scenario:={scenario}",
            f"rviz:={rviz}",
            f"headless:={headless}",
        ]
        with self.lock:
            self.beacons.clear()
            self.reservations.clear()
            self.assignments.clear()
            self.summary = {}
            self.last_wall = 0.0
            self.cfg = {"scenario": scenario, "rviz": rviz, "headless": headless}
            self.proc = subprocess.Popen(cmd, start_new_session=True)
            self.events.appendleft({
                "time": time.strftime("%H:%M:%S"),
                "event": "LAUNCH",
                "detail": f"3-BEMO fleet (scenario={scenario}, rviz={rviz}, cleaned={killed})",
            })
        return {"ok": True}

    def stop_stack(self) -> dict:
        with self.lock:
            proc = self.proc
            self.proc = None
        if proc is not None and proc.poll() is None:
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGINT)
                proc.wait(timeout=6.0)
            except Exception:
                try:
                    os.killpg(os.getpgid(proc.pid), signal.SIGKILL)
                except Exception:
                    pass
        kill_leftovers()
        with self.lock:
            self.beacons.clear()
            self.reservations.clear()
            self.last_wall = 0.0
            self.events.appendleft({"time": time.strftime("%H:%M:%S"), "event": "STOP", "detail": "Stopped"})
        return {"ok": True}

    def send_tasks(self, tasks: list[dict]) -> dict:
        payload = json.dumps(tasks if len(tasks) > 1 else tasks[0])
        if not self.mock and self.task_pub is not None:
            msg = self.String()
            msg.data = payload
            self.task_pub.publish(msg)
        with self.lock:
            ids = ", ".join(t["id"] for t in tasks)
            self.events.appendleft({
                "time": time.strftime("%H:%M:%S"),
                "event": "ORDER",
                "detail": f"Sent {len(tasks)} task(s): {ids}",
            })
        return {"ok": True, "sent": len(tasks), "tasks": tasks}

    def submit_go(self, body: dict) -> dict:
        dest = body.get("destination", "")
        pickup = body.get("pickup") or None
        if dest not in PLACES or (pickup and pickup not in PLACES):
            return {"ok": False, "error": "unknown place"}
        prio = max(1, min(5, int(body.get("priority", 1))))
        auth = choose_authorization(body, pickup or "", dest)
        task = {
            "id": f"T{self._next_id()}",
            "pickup": pickup or "",
            "destination": dest,
            "priority": prio,
            "authorization": auth,
            "payload": str(body.get("payload", "supplies")).strip() or "supplies",
        }
        return self.send_tasks([task])

    def submit_emergency(self, body: dict) -> dict:
        dest = body.get("destination", "ICU")
        if dest not in PLACES:
            return {"ok": False, "error": "unknown place"}
        if body.get("approved") is not True:
            return {"ok": False, "error": "an emergency is only sent after you approve it"}
        auth = choose_authorization(body, dest)
        task = {
            "id": f"E{self._next_id()}",
            "pickup": body.get("pickup") or "",
            "destination": dest,
            "priority": 5,
            "authorization": auth,
            "payload": "emergency supplies",
        }
        return self.send_tasks([task])

    def submit_preset(self, preset: str) -> dict:
        try:
            tasks = build_preset_tasks(preset, self._next_id)
        except ValueError as exc:
            return {"ok": False, "error": str(exc)}
        return self.send_tasks(tasks)

    def snapshot(self) -> dict:
        now = time.time()
        with self.lock:
            alive = self.proc is not None and self.proc.poll() is None
            connected = (now - self.last_wall) < 3.0 if self.last_wall > 0 else False
            if self.mock:
                status = "running"
            elif connected:
                status = "running"
            elif alive:
                status = "starting"
            else:
                status = "stopped"

            robots = {}
            for rid in DEFAULT_ROBOT_IDS:
                b = self.beacons.get(rid)
                r = self.reservations.get(rid)
                robots[rid] = {
                    "beacon": b if (b and (now - b.get("_wall", 0)) < 3.0) else None,
                    "doorways": (r.get("doorways", []) if r and (now - r.get("_wall", 0)) < 2.5 else []),
                }
            return {
                "status": status,
                "error": self.error,
                "cfg": self.cfg,
                "robots": robots,
                "summary": self.summary,
                "assignments": list(self.assignments)[:10],
                "events": list(self.events)[:25],
            }


# ------------------------------------------------------------------ A1-Style Clean Sidebar UI
HTML_PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8">
<meta name="viewport" content="width=device-width, initial-scale=1">
<title>BEMO Fleet Control</title>
<style>
:root{
  --bg:#f3f5f2; --panel:#ffffff; --ink:#18201c; --mute:#66726c; --line:#dde2dd; --soft:#eef1ee;
  --accent:#0f6b5c; --accent-ink:#fff; --warn:#b45309; --emerg:#c01c1c; --ok:#15803d; --shadow:0 1px 2px rgba(0,0,0,.06);
  --teal:#0d9488; --orange:#ea580c; --purple:#7e22ce;
}
@media (prefers-color-scheme: dark){
  :root{
    --bg:#101412; --panel:#1a1f1c; --ink:#e8ece9; --mute:#93a09a; --line:#2b332f; --soft:#232a26;
    --accent:#3fb39d; --accent-ink:#06201b; --warn:#fb923c; --emerg:#ef4444; --ok:#4ade80; --shadow:none;
    --teal:#2dd4bf; --orange:#fb923c; --purple:#c084fc;
  }
}
*{box-sizing:border-box}
html{scroll-behavior:smooth}
body{margin:0;background:var(--bg);color:var(--ink);font:14px/1.45 system-ui,-apple-system,Segoe UI,Roboto,sans-serif;-webkit-font-smoothing:antialiased}
main{max-width:460px;margin:0 auto;padding:12px 12px 90px;display:grid;gap:12px}
header{display:flex;align-items:center;justify-content:space-between;padding:4px 2px}
header h1{font-size:17px;margin:0;font-weight:700;letter-spacing:.2px}
#pill{display:inline-flex;align-items:center;gap:7px;padding:4px 11px;border-radius:99px;background:var(--panel);border:1px solid var(--line);font-size:12.5px;font-weight:600;color:var(--mute);transition:all .25s}
#pill i{width:8px;height:8px;border-radius:50%;background:var(--mute);transition:background .25s}
#pill.running{color:var(--ok);border-color:var(--ok)} #pill.running i{background:var(--ok)}
#pill.starting{color:var(--warn);border-color:var(--warn)} #pill.starting i{background:var(--warn);animation:pulse 1s infinite}
@keyframes pulse{50%{opacity:.25}}
.card{background:var(--panel);border:1px solid var(--line);border-radius:12px;padding:14px;box-shadow:var(--shadow);transition:opacity .25s,filter .25s}
.card.locked{opacity:.5;filter:grayscale(.4);pointer-events:none}
.card h2{font-size:11px;text-transform:uppercase;letter-spacing:.9px;color:var(--mute);margin:0 0 10px;font-weight:700;display:flex;justify-content:space-between;align-items:center}
.row{display:flex;gap:8px;align-items:center;margin:8px 0}
.lbl{font-size:12px;color:var(--mute);flex:0 0 78px}
.cap{font-size:12px;color:var(--mute);margin:-2px 0 6px}
select,input[type=text]{flex:1;min-width:0;padding:8px 9px;border:1px solid var(--line);border-radius:8px;background:var(--soft);color:var(--ink);font:inherit}
select:focus,input:focus,button:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
button{padding:8px 13px;border-radius:9px;border:1px solid var(--line);background:var(--soft);color:var(--ink);font:inherit;cursor:pointer;transition:transform .08s,background .15s,border-color .15s,filter .15s}
button:hover{border-color:var(--accent)} button:active{transform:scale(.97)}
button:disabled{opacity:.5;cursor:not-allowed}
.primary{background:var(--accent);color:var(--accent-ink);border-color:var(--accent);font-weight:700}
.primary:hover{filter:brightness(1.08)}
.wide{width:100%;padding:11px;font-size:14.5px}
.seg{display:flex;flex:1}.seg button{flex:1;border-radius:0;margin-left:-1px;padding:8px 4px;font-size:13px}
.seg button:first-child{border-radius:9px 0 0 9px;margin-left:0}.seg button:last-child{border-radius:0 9px 9px 0}
.seg button.on{background:var(--accent);color:var(--accent-ink);border-color:var(--accent);font-weight:600;z-index:1}
.chips{display:flex;flex-wrap:wrap;gap:6px}
.chip{padding:6px 11px;border-radius:99px;font-size:13px}
.chip.on{background:var(--accent);color:var(--accent-ink);border-color:var(--accent);font-weight:600}
.chip.lock::after{content:" 🔒";font-size:11px}
.emerg{background:transparent;color:var(--emerg);border:1.5px solid var(--emerg);font-weight:700;letter-spacing:.3px}
.emerg:hover{background:var(--emerg);color:#fff}
.kv{display:grid;grid-template-columns:1fr 1fr;gap:4px 16px;margin-top:8px}
.kv div{display:flex;justify-content:space-between;border-bottom:1px dashed var(--line);padding:3px 0;font-size:13px}
.kv span:first-child{color:var(--mute)}
.bot{border:1px solid var(--line);border-left-width:4px;border-radius:10px;padding:9px 11px;margin-bottom:8px;background:var(--soft)}
.bot:last-child{margin-bottom:0}
.bot-head{display:flex;justify-content:space-between;align-items:center;font-weight:700;font-size:13.5px}
.bot-meta{font-size:12px;color:var(--mute);margin-top:3px;display:flex;justify-content:space-between;flex-wrap:wrap;gap:4px}
.tag{display:inline-block;padding:1px 8px;border-radius:99px;background:var(--panel);border:1px solid var(--line);font-size:11.5px;font-weight:600}
.tag.hi{border-color:var(--emerg);color:var(--emerg)}
.tag.ok{border-color:var(--ok);color:var(--ok)}
details summary{cursor:pointer;color:var(--mute);font-size:12.5px;margin-top:8px}
#log,#psoLog{font:12px/1.5 ui-monospace,Menlo,Consolas,monospace;max-height:220px;overflow:auto;margin-top:8px}
#log div,#psoLog div{padding:3px 0;border-bottom:1px solid var(--line)}
.ACCESS_DENIED,.FAILED,.REJECTED{color:var(--emerg)} .COMPLETED{color:var(--ok)} .PREEMPTED{color:var(--warn)}
#err{display:none;background:var(--emerg);color:#fff;padding:9px 12px;border-radius:10px;font-size:13px}
#toast{position:fixed;left:50%;bottom:18px;transform:translate(-50%,40px);background:var(--ink);color:var(--bg);padding:10px 16px;border-radius:10px;font-size:13.5px;opacity:0;transition:all .25s;pointer-events:none;max-width:90vw;z-index:20}
#toast.show{opacity:1;transform:translate(-50%,0)} #toast.bad{background:var(--emerg);color:#fff}
#modal{position:fixed;inset:0;background:rgba(0,0,0,.5);display:none;align-items:center;justify-content:center;z-index:10;padding:16px}
#modal.show{display:flex}
#box{background:var(--panel);border-radius:14px;padding:18px;max-width:380px;width:100%;border:1.5px solid var(--emerg)}
#box h3{margin:0 0 6px;color:var(--emerg);font-size:17px} #box p{margin:0 0 14px;color:var(--ink)}
#box .row{margin:0;justify-content:flex-end}
.danger{background:var(--emerg);color:#fff;border-color:var(--emerg);font-weight:700}
</style>
</head>
<body>
<main>
  <header><h1>BEMO Fleet Control (3x)</h1><span id="pill"><i></i><span id="pillTxt">stopped</span></span></header>
  <div id="err"></div>

  <section class="card" id="envCard">
    <h2>1 · Environment</h2>
    <div class="seg" id="sc"></div>
    <div class="cap" id="scCap" style="margin-top:6px"></div>
    <div class="row"><span class="lbl">RViz2 GUI</span><div class="seg" id="rv"><button data-v="true">Show RViz2</button><button data-v="false">No RViz2</button></div></div>
    <div class="row"><button class="primary wide" id="start">Launch 3-Robot Fleet</button></div>
    <div class="row" style="margin-top:0"><button class="wide" id="stop">Stop</button></div>
  </section>

  <section class="card locked" id="orderCard">
    <h2>2 · Orders <span id="orderHint" style="text-transform:none;letter-spacing:0;font-weight:500"></span></h2>
    <div class="cap">Discrete PSO assigns each order to the best BEMO automatically.</div>
    <div class="chips" id="dest"></div>
    <div class="row"><button class="primary wide" id="send">Send Fleet Order</button></div>
    <div class="row" style="margin-top:0"><button class="wide" id="batchBtn">Queue 6-Task Concurrent Batch (PSO)</button></div>
    <details><summary>More options</summary>
      <div class="row"><span class="lbl">Pick up at</span><select id="pick"></select></div>
      <div class="row"><span class="lbl">Access</span><select id="auth"></select></div>
      <div class="row"><button class="wide" id="unauthBtn">Test Unauthorized OT Delivery (Auth L1)</button></div>
    </details>
  </section>

  <section class="card locked" id="emCard">
    <h2>Emergency</h2>
    <div class="row" style="margin-top:0"><span class="lbl">Go to</span><select id="eDest"></select></div>
    <div class="row"><button class="emerg wide" id="emerg">🚨 Emergency…</button></div>
    <div class="cap">Needs your approval first. Preempts the closest routine BEMO, re-runs PSO on the remaining queue, and grants full doorway right-of-way.</div>
  </section>

  <section class="card">
    <h2>Fleet (3 BEMOs)</h2>
    <div id="fleetBots"></div>
    <div class="kv">
      <div><span>Completed</span><span id="mComp">0</span></div><div><span>Access denied</span><span id="mRej">0</span></div>
      <div><span>Doorway yields</span><span id="mYield">0</span></div><div><span>Deadlock breaks</span><span id="mDead">0</span></div>
      <div><span>Failed</span><span id="mFail">0</span></div><div><span>PSO fitness</span><span id="mFit">–</span></div>
    </div>
    <details><summary>PSO assignments</summary><div id="psoLog"></div></details>
    <details open><summary>Event log</summary><div id="log"></div></details>
  </section>
</main>

<div id="toast"></div>
<div id="modal"><div id="box">
  <h3>Approve emergency?</h3>
  <p id="mTxt"></p>
  <div class="row"><button id="mNo">Cancel</button><button class="danger" id="mYes">Approve emergency</button></div>
</div></div>

<script>
const $ = s => document.querySelector(s);
const api = (a, body) => fetch('/api/' + a, {method:'POST', headers:{'Content-Type':'application/json'}, body: JSON.stringify(body || {})}).then(r => r.json());
const nice = n => (n || '').replace(/_/g, ' ');
const BOT_STYLE = {
  bemo_1: {label:'bemo_1 (Teal)', color:'var(--teal)'},
  bemo_2: {label:'bemo_2 (Orange)', color:'var(--orange)'},
  bemo_3: {label:'bemo_3 (Purple)', color:'var(--purple)'},
};
const CAP = {
  static: 'No moving people — pure 3-robot parallelism & doorway coordination.',
  dynamic: 'Three people walking in the hospital corridor & Reception (clear of docks).',
  high_traffic: 'Busy hospital with corridor + room walkers across all departments.',
};
let meta, running = false, dest = 'Ward', sel = {scenario:'dynamic', rviz:'true'}, lastHtml = {};

function toast(msg, bad){
  const t = $('#toast'); t.textContent = msg; t.className = 'show' + (bad ? ' bad' : '');
  clearTimeout(toast.h); toast.h = setTimeout(() => t.className = '', 3200);
}
function setHtml(id, html){ if (lastHtml[id] !== html){ lastHtml[id] = html; $(id).innerHTML = html; } }

function paint(){
  document.querySelectorAll('#sc button').forEach(b => b.classList.toggle('on', b.dataset.v === sel.scenario));
  document.querySelectorAll('#rv button').forEach(b => b.classList.toggle('on', b.dataset.v === sel.rviz));
  $('#scCap').textContent = CAP[sel.scenario];
  document.querySelectorAll('#dest .chip').forEach(b => b.classList.toggle('on', b.dataset.v === dest));
  $('#send').textContent = 'Send BEMO to ' + nice(dest);
}

function render(s){
  const st = s.status || 'stopped';
  running = st === 'running';
  $('#pill').className = st;
  $('#pillTxt').textContent = st === 'starting' ? 'starting 3 BEMOs (~25 s)' : st;
  for (const id of ['#orderCard','#emCard']) $(id).classList.toggle('locked', !running);
  $('#orderHint').textContent = running ? '' : (st === 'starting' ? 'unlocks when fleet is ready' : 'launch fleet first');
  $('#start').textContent = st === 'stopped' ? 'Launch 3-Robot Fleet' : 'Restart 3-Robot Fleet';
  if (s.error){ $('#err').style.display = 'block'; $('#err').textContent = s.error; }

  const botsHtml = Object.keys(BOT_STYLE).map(rid => {
    const info = (s.robots || {})[rid] || {};
    const b = info.beacon;
    const doors = (info.doorways && info.doorways.length) ? 'Door: ' + info.doorways.join(', ') : 'No lock';
    const state = b ? (b.state || 'idle') : 'offline';
    const task = (b && b.task_id) ? `${b.task_id} → ${nice(b.target)} [P${b.priority}]` : (b ? 'Idle — waiting' : 'Not connected');
    const pose = b ? `(${b.x.toFixed(1)}, ${b.y.toFixed(1)}) · ${b.v.toFixed(2)} m/s` : '—';
    const cls = (b && b.priority >= 5) ? 'hi' : (state === 'moving' ? 'ok' : '');
    return `<div class="bot" style="border-left-color:${BOT_STYLE[rid].color}">
      <div class="bot-head"><span>${BOT_STYLE[rid].label}</span><span class="tag ${cls}">${state}</span></div>
      <div class="bot-meta"><span>${task}</span><span>${pose}</span></div>
      <div class="bot-meta"><span>Queue: ${b ? b.queue_len : 0}</span><span>${doors}</span></div>
    </div>`;
  }).join('');
  setHtml('#fleetBots', botsHtml);

  const m = s.summary || {};
  $('#mComp').textContent = m.completed ?? 0;
  $('#mRej').textContent = m.rejected ?? 0;
  $('#mYield').textContent = m.yield_count ?? 0;
  $('#mDead').textContent = m.deadlock_breaks ?? 0;
  $('#mFail').textContent = m.failed ?? 0;
  $('#mFit').textContent = (m.last_pso_fitness != null) ? Number(m.last_pso_fitness).toFixed(1) : '–';

  setHtml('#psoLog', (s.assignments || []).map(a =>
    `<div><b>${a.task_id}</b> → ${a.robot_id} [P${a.priority}] · fit=${Number(a.fitness).toFixed(1)} (${a.iteration_count} it)</div>`
  ).join('') || '<div style="color:var(--mute)">No PSO allocations yet</div>');

  setHtml('#log', (s.events || []).map(e =>
    `<div class="${e.event}">${e.time} · <b>${e.event}</b> — ${e.detail}</div>`
  ).join('') || '<div style="color:var(--mute)">Waiting for events…</div>');
}

async function poll(){
  try { render(await (await fetch('/api/state')).json()); } catch(e){ $('#pillTxt').textContent = 'panel offline'; }
  setTimeout(poll, 400);
}

async function init(){
  meta = await (await fetch('/api/meta')).json();
  if (meta.error){ $('#err').style.display = 'block'; $('#err').textContent = meta.error; }
  const labels = {static:'Static', dynamic:'Dynamic', high_traffic:'High Traffic'};
  $('#sc').innerHTML = meta.scenarios.map(v => `<button data-v="${v}">${labels[v]||v}</button>`).join('');
  document.querySelectorAll('#sc button').forEach(b => b.onclick = () => { sel.scenario = b.dataset.v; paint(); });
  document.querySelectorAll('#rv button').forEach(b => b.onclick = () => { sel.rviz = b.dataset.v; paint(); });

  const names = meta.places.filter(n => n !== 'Dock');
  $('#dest').innerHTML = names.map(n => `<button class="chip ${meta.restricted[n] ? 'lock' : ''}" data-v="${n}">${nice(n)}</button>`).join('');
  document.querySelectorAll('#dest .chip').forEach(b => b.onclick = () => { dest = b.dataset.v; paint(); });
  $('#eDest').innerHTML = names.map(n => `<option value="${n}">${nice(n)}${meta.restricted[n] ? ' (restricted)' : ''}</option>`).join('');
  $('#eDest').value = names.includes('ICU') ? 'ICU' : names[0];
  $('#pick').innerHTML = '<option value="">— none (go straight there) —</option>' + names.map(n => `<option value="${n}">${nice(n)}</option>`).join('');
  const AUTHN = {auto:'auto (what the places need)', 1:'1 · ordinary (ICU / OT closed)', 2:'2 · ICU allowed', 3:'3 · ICU + OT allowed', 0:'0 · override (all open)'};
  $('#auth').innerHTML = ['auto',1,2,3,0].map(a => `<option value="${a}">${AUTHN[a]}</option>`).join('');
  paint(); poll();
}

$('#start').onclick = async () => {
  const r = await api('start', {scenario: sel.scenario, rviz: sel.rviz === 'true'});
  r.ok ? toast('Launching 3 BEMOs + RViz2… orders unlock in ~25 s') : toast(r.error || 'Launch failed', true);
};
$('#stop').onclick = () => api('stop').then(() => toast('Stopped'));
$('#send').onclick = async () => {
  const r = await api('go', {destination: dest, pickup: $('#pick').value, authorization: $('#auth').value, priority: 1});
  r.ok ? toast('Order dispatched via PSO → ' + nice(dest)) : toast(r.error || 'Failed', true);
};
$('#batchBtn').onclick = async () => {
  const r = await api('preset', {preset: 'routine_batch'});
  r.ok ? toast('Sent 6 concurrent deliveries to Discrete PSO!') : toast(r.error || 'Failed', true);
};
$('#unauthBtn').onclick = async () => {
  const r = await api('preset', {preset: 'unauthorized_ot'});
  r.ok ? toast('Sent Unauthorized OT test (Auth L1) — check Event Log for ACCESS_DENIED') : toast(r.error || 'Failed', true);
};

const modal = $('#modal');
$('#emerg').onclick = () => {
  $('#mTxt').textContent = `Dispatch a Priority-5 emergency delivery to ${nice($('#eDest').value)}? The closest routine BEMO will be preempted immediately and PSO will rebalance the queue.`;
  modal.classList.add('show');
};
$('#mNo').onclick = () => modal.classList.remove('show');
$('#mYes').onclick = async () => {
  modal.classList.remove('show');
  const d = $('#eDest').value;
  const r = await api('emergency', {destination: d, authorization: 'auto', approved: true});
  r.ok ? toast('🚨 Emergency dispatched → ' + nice(d)) : toast(r.error || 'Failed', true);
};

init();
</script>
</body>
</html>
"""


def make_handler(backend: MultiRosBackend):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, fmt, *args):
            return

        def _send(self, code: int, body: bytes, ctype: str):
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(body)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                self._send(200, HTML_PAGE.encode("utf-8"), "text/html; charset=utf-8")
            elif self.path == "/api/meta":
                self._send(200, json.dumps(backend.meta()).encode("utf-8"), "application/json")
            elif self.path == "/api/state":
                self._send(200, json.dumps(backend.snapshot()).encode("utf-8"), "application/json")
            else:
                self._send(404, b"not found", "text/plain")

        def do_POST(self):
            length = int(self.headers.get("Content-Length", "0"))
            raw = self.rfile.read(length) if length > 0 else b"{}"
            try:
                body = json.loads(raw.decode("utf-8")) if raw else {}
            except ValueError:
                body = {}
            action = self.path.rsplit("/", 1)[-1]
            if action == "start":
                out = backend.start_stack(body)
            elif action == "stop":
                out = backend.stop_stack()
            elif action in ("go", "task"):
                out = backend.submit_go(body)
            elif action == "emergency":
                out = backend.submit_emergency(body)
            elif action == "preset":
                out = backend.submit_preset(str(body.get("preset", "")))
            else:
                self._send(404, b"not found", "text/plain")
                return
            self._send(200, json.dumps(out).encode("utf-8"), "application/json")

    return Handler


def main():
    parser = argparse.ArgumentParser(description="BEMO Multi-Robot Fleet Control Panel")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--mock", action="store_true", help="Run UI preview without ROS 2")
    args = parser.parse_args()

    backend = MultiRosBackend(mock=args.mock)
    server = ThreadingHTTPServer((args.host, args.port), make_handler(backend))
    print(f"BEMO Fleet Control Panel running at http://{args.host}:{args.port} (mock={args.mock})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down control panel...")
    finally:
        if not args.mock:
            backend.stop_stack()
        server.server_close()


if __name__ == "__main__":
    main()
