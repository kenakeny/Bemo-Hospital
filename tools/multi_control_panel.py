#!/usr/bin/env python3
"""Multi-Robot BEMO Swarm Control Panel (web UI for Gazebo Harmonic + ROS 2).

Run in WSL after sourcing ROS 2 and the workspace:
    source /opt/ros/jazzy/setup.bash && source install/setup.bash
    python3 tools/multi_control_panel.py          # open http://localhost:8766

What it controls and monitors:
  * Start / Stop ``ros2 launch robot_workshop multi_delivery.launch.py``
  * One-click multi-robot demo batches (6-task routine, ICU/OT emergencies, unauthorized OT test)
  * Custom single-task dispatcher (pickup, destination, priority, authorization, payload)
  * Live cards for bemo_1 (Teal), bemo_2 (Orange), bemo_3 (Purple) from ``/fleet/state``
  * Live doorway/corridor reservations from ``/fleet/reservations``
  * Live Discrete PSO task awards & fitness from ``/fleet/assignments``
  * Live fleet metrics & event log from ``/fleet/status``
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
from robot_workshop.restricted_zones import zone_for_place  # noqa: E402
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


# ------------------------------------------------------------------ Preset Demo Batches
def build_preset_tasks(preset: str, counter_fn) -> list[dict]:
    """Return one-click multi-robot demo task payloads for live Gazebo demos."""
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
    if preset == "emergency_icu":
        return [{
            "id": f"URG-ICU-{counter_fn()}",
            "pickup": "Pharmacy",
            "destination": "ICU",
            "priority": 5,
            "authorization": 2,
            "payload": "emergency_epinephrine",
        }]
    if preset == "emergency_ot":
        return [{
            "id": f"URG-OT-{counter_fn()}",
            "pickup": "Laboratory",
            "destination": "Operating_Theatre",
            "priority": 5,
            "authorization": 3,
            "payload": "surgical_blood_pack",
        }]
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


# ------------------------------------------------------------------ ROS 2 Backend
class MultiRosBackend:
    """Bridges the web UI with the live ROS 2 multi-robot fleet topics."""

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

        if not mock:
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

    # ---- incoming callbacks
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

    # ---- actions
    def start_stack(self, body: dict) -> dict:
        scenario = body.get("obstacle_scenario", "dynamic")
        if scenario not in OBSTACLE_SCENARIOS:
            scenario = "dynamic"
        rviz = "true" if body.get("rviz", True) else "false"
        headless = "true" if body.get("headless", False) else "false"

        if self.mock:
            self.cfg = {"obstacle_scenario": scenario, "rviz": rviz, "headless": headless}
            self.events.appendleft({"time": time.strftime("%H:%M:%S"), "event": "MOCK_START", "detail": str(self.cfg)})
            return {"ok": True, "detail": "Mock mode: launch skipped"}

        if not shutil.which("ros2"):
            return {"ok": False, "detail": "ros2 not found in PATH — source ROS 2 Jazzy first"}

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
            self.cfg = {"obstacle_scenario": scenario, "rviz": rviz, "headless": headless}
            self.proc = subprocess.Popen(cmd, start_new_session=True)
            self.events.appendleft({
                "time": time.strftime("%H:%M:%S"),
                "event": "LAUNCH",
                "detail": f"multi_delivery.launch.py (scenario={scenario}, rviz={rviz}, cleaned={killed})",
            })
        return {"ok": True, "detail": " ".join(cmd)}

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
            self.events.appendleft({"time": time.strftime("%H:%M:%S"), "event": "STOP", "detail": "Fleet stopped"})
        return {"ok": True, "detail": "Stopped"}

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
                "event": "SUBMIT",
                "detail": f"Sent {len(tasks)} task(s): {ids}",
            })
        return {"ok": True, "tasks": tasks}

    def submit_custom(self, body: dict) -> dict:
        dest = body.get("destination", "")
        pickup = body.get("pickup", "") or ""
        if dest not in PLACES:
            return {"ok": False, "detail": f"Unknown destination: {dest}"}
        if pickup and pickup not in PLACES:
            return {"ok": False, "detail": f"Unknown pickup: {pickup}"}
        prio = max(1, min(5, int(body.get("priority", 1))))
        auth = choose_authorization(body, pickup, dest)
        task = {
            "id": f"T{self._next_id()}",
            "pickup": pickup,
            "destination": dest,
            "priority": prio,
            "authorization": auth,
            "payload": str(body.get("payload", "supplies")).strip() or "supplies",
        }
        return self.send_tasks([task])

    def submit_preset(self, preset: str) -> dict:
        try:
            tasks = build_preset_tasks(preset, self._next_id)
        except ValueError as exc:
            return {"ok": False, "detail": str(exc)}
        return self.send_tasks(tasks)

    def snapshot(self) -> dict:
        now = time.time()
        with self.lock:
            running = self.proc is not None and self.proc.poll() is None
            connected = (now - self.last_wall) < 3.0 if self.last_wall > 0 else False
            robots = {}
            for rid in DEFAULT_ROBOT_IDS:
                b = self.beacons.get(rid)
                r = self.reservations.get(rid)
                robots[rid] = {
                    "beacon": b,
                    "doorways": (r.get("doorways", []) if r and (now - r.get("_wall", 0)) < 2.5 else []),
                }
            return {
                "running": running,
                "connected": connected,
                "mock": self.mock,
                "cfg": self.cfg,
                "places": sorted(PLACES.keys()),
                "robots": robots,
                "summary": self.summary,
                "assignments": list(self.assignments)[:12],
                "events": list(self.events)[:20],
            }


# ------------------------------------------------------------------ HTML / CSS / JS UI
HTML_PAGE = r"""<!doctype html>
<html lang="en">
<head>
<meta charset="utf-8" />
<meta name="viewport" content="width=device-width,initial-scale=1" />
<title>BEMO Multi-Robot Fleet Control Panel</title>
<style>
  :root {
    --bg: #0b1220; --card: #121c2f; --border: #23324d; --text: #e2e8f0; --muted: #94a3b8;
    --teal: #14b8a6; --orange: #f97316; --purple: #a855f7; --red: #ef4444; --green: #22c55e; --blue: #3b82f6;
  }
  * { box-sizing: border-box; font-family: system-ui, -apple-system, Segoe UI, Roboto, sans-serif; }
  body { margin: 0; background: var(--bg); color: var(--text); padding: 16px; }
  h1 { margin: 0; font-size: 20px; display: flex; align-items: center; gap: 10px; }
  .sub { color: var(--muted); font-size: 12px; margin-top: 2px; }
  .topbar { display: flex; justify-content: space-between; align-items: center; flex-wrap: wrap; gap: 12px; margin-bottom: 14px; }
  .pill { padding: 4px 10px; border-radius: 999px; font-size: 12px; font-weight: 600; border: 1px solid var(--border); }
  .pill.ok { background: rgba(34,197,94,.15); color: #86efac; border-color: rgba(34,197,94,.4); }
  .pill.warn { background: rgba(249,115,22,.15); color: #fdba74; border-color: rgba(249,115,22,.4); }
  .grid { display: grid; grid-template-columns: repeat(12, 1fr); gap: 12px; }
  .card { background: var(--card); border: 1px solid var(--border); border-radius: 10px; padding: 12px; }
  .card h2 { margin: 0 0 10px 0; font-size: 13px; text-transform: uppercase; letter-spacing: .05em; color: var(--muted); }
  .span-4 { grid-column: span 4; } .span-6 { grid-column: span 6; } .span-8 { grid-column: span 8; } .span-12 { grid-column: span 12; }
  @media (max-width: 980px) { .span-4, .span-6, .span-8 { grid-column: span 12; } }
  .row { display: flex; gap: 8px; flex-wrap: wrap; align-items: center; }
  label { font-size: 12px; color: var(--muted); display: flex; flex-direction: column; gap: 4px; flex: 1; min-width: 110px; }
  select, input[type=text] { background: #0b1220; color: var(--text); border: 1px solid var(--border); border-radius: 6px; padding: 7px 8px; font-size: 13px; }
  button { cursor: pointer; border: 0; border-radius: 7px; padding: 8px 12px; font-weight: 600; font-size: 13px; color: #fff; background: var(--blue); transition: opacity .15s; }
  button:hover { opacity: .9; }
  button.green { background: #16a34a; } button.red { background: #dc2626; } button.orange { background: #ea580c; }
  button.purple { background: #7e22ce; } button.slate { background: #334155; }
  .robot-head { display: flex; justify-content: space-between; align-items: center; margin-bottom: 8px; }
  .dot { width: 11px; height: 11px; border-radius: 50%; display: inline-block; margin-right: 6px; }
  .kv { display: grid; grid-template-columns: 1fr 1fr; gap: 6px; font-size: 12px; }
  .kv div { background: rgba(15,23,42,.6); padding: 6px 8px; border-radius: 6px; }
  .kv span { display: block; color: var(--muted); font-size: 10px; text-transform: uppercase; }
  .kpis { display: grid; grid-template-columns: repeat(6, 1fr); gap: 8px; }
  @media (max-width: 900px) { .kpis { grid-template-columns: repeat(3, 1fr); } }
  .kpi { background: rgba(15,23,42,.65); border: 1px solid var(--border); border-radius: 8px; padding: 8px; text-align: center; }
  .kpi .v { font-size: 20px; font-weight: 700; } .kpi .k { font-size: 11px; color: var(--muted); }
  table { width: 100%; border-collapse: collapse; font-size: 12px; }
  th, td { text-align: left; padding: 5px 6px; border-bottom: 1px solid var(--border); }
  th { color: var(--muted); font-weight: 600; }
  .log { max-height: 210px; overflow-y: auto; font-family: ui-monospace, Consolas, monospace; font-size: 11.5px; }
  .log-item { padding: 4px 0; border-bottom: 1px solid rgba(35,50,77,.5); }
  .badge { padding: 2px 7px; border-radius: 999px; font-size: 11px; font-weight: 700; }
  .b-p5 { background: rgba(239,68,68,.2); color: #fca5a5; }
  .b-p1 { background: rgba(59,130,246,.2); color: #93c5fd; }
  .b-idle { background: rgba(148,163,184,.18); color: #cbd5e1; }
  .b-move { background: rgba(34,197,94,.2); color: #86efac; }
</style>
</head>
<body>
  <div class="topbar">
    <div>
      <h1>BEMO Multi-Robot Swarm Control Panel</h1>
      <div class="sub">3x BEMO (Teal / Orange / Purple) &middot; Discrete PSO Scheduler &middot; /fleet/* Comms &middot; ICU (L2) &amp; OT (L3)</div>
    </div>
    <div class="row">
      <span id="connPill" class="pill warn">Waiting for /fleet/state</span>
      <span id="procPill" class="pill warn">Stack Stopped</span>
    </div>
  </div>

  <div class="grid">
    <!-- Stack Launcher -->
    <div class="card span-6">
      <h2>1. Gazebo Harmonic + RViz2 Stack</h2>
      <div class="row" style="margin-bottom:10px;">
        <label>Moving People Scenario
          <select id="obsScenario">
            <option value="dynamic" selected>dynamic (3 people)</option>
            <option value="static">static (0 people)</option>
            <option value="high_traffic">high_traffic (4 people)</option>
          </select>
        </label>
        <label style="max-width:120px;">RViz2 GUI
          <select id="useRviz">
            <option value="true" selected>Show RViz2</option>
            <option value="false">No RViz2</option>
          </select>
        </label>
        <label style="max-width:120px;">Gazebo GUI
          <select id="useHeadless">
            <option value="false" selected>GUI</option>
            <option value="true">Headless</option>
          </select>
        </label>
      </div>
      <div class="row">
        <button class="green" onclick="startStack()">Launch 3-Robot Fleet</button>
        <button class="red" onclick="stopStack()">Stop All</button>
      </div>
    </div>

    <!-- One-Click Demo Presets -->
    <div class="card span-6">
      <h2>2. One-Click Swarm Demo Batches</h2>
      <div class="row" style="gap:8px;">
        <button onclick="sendPreset('routine_batch')">6-Task Concurrent Batch (PSO)</button>
        <button class="red" onclick="sendPreset('emergency_icu')">Emergency ICU (P5, L2)</button>
        <button class="orange" onclick="sendPreset('emergency_ot')">Emergency OT (P5, L3)</button>
        <button class="purple" onclick="sendPreset('unauthorized_ot')">Unauthorized OT Test (L1)</button>
      </div>
      <div class="sub" style="margin-top:8px;">Tip: Click <b>6-Task Concurrent Batch</b>, wait 10s, then click <b>Emergency ICU</b> to demonstrate mid-run preemption + PSO re-optimization.</div>
    </div>

    <!-- KPI Strip -->
    <div class="card span-12">
      <h2>Fleet Performance &amp; Discrete PSO Telemetry</h2>
      <div class="kpis">
        <div class="kpi"><div class="v" id="kComp">0</div><div class="k">Completed</div></div>
        <div class="kpi"><div class="v" id="kFail">0</div><div class="k">Failed</div></div>
        <div class="kpi"><div class="v" id="kRej">0</div><div class="k">Access Denied</div></div>
        <div class="kpi"><div class="v" id="kYield">0</div><div class="k">Doorway Yields</div></div>
        <div class="kpi"><div class="v" id="kDead">0</div><div class="k">Deadlock Breaks</div></div>
        <div class="kpi"><div class="v" id="kFit">—</div><div class="k">PSO Best Fitness</div></div>
      </div>
    </div>

    <!-- 3 Robot Live Cards -->
    <div class="card span-4" id="card-bemo_1" style="border-top:3px solid var(--teal);"></div>
    <div class="card span-4" id="card-bemo_2" style="border-top:3px solid var(--orange);"></div>
    <div class="card span-4" id="card-bemo_3" style="border-top:3px solid var(--purple);"></div>

    <!-- Custom Task Form -->
    <div class="card span-12">
      <h2>3. Dispatch Custom Delivery Task (/delivery_tasks)</h2>
      <div class="row">
        <label>Pickup (optional)
          <select id="pickup"><option value="">(None — direct)</option></select>
        </label>
        <label>Destination
          <select id="dest"></select>
        </label>
        <label style="max-width:140px;">Priority
          <select id="prio">
            <option value="1">1 — Routine</option>
            <option value="2">2 — Standard</option>
            <option value="3">3 — Urgent</option>
            <option value="5">5 — Emergency</option>
          </select>
        </label>
        <label style="max-width:160px;">Access Level
          <select id="auth">
            <option value="auto" selected>Auto (room min)</option>
            <option value="1">Level 1 (General)</option>
            <option value="2">Level 2 (+ICU)</option>
            <option value="3">Level 3 (+OT)</option>
          </select>
        </label>
        <label>Payload
          <input id="payload" type="text" value="medication" />
        </label>
        <button style="margin-top:16px;" onclick="sendCustom()">Send Task</button>
      </div>
    </div>

    <!-- PSO Assignments -->
    <div class="card span-6">
      <h2>Discrete PSO Task Assignments (/fleet/assignments)</h2>
      <table>
        <thead><tr><th>Task</th><th>Robot</th><th>Prio</th><th>PSO Fitness</th><th>Iters</th></tr></thead>
        <tbody id="assgnBody"><tr><td colspan="5" style="color:var(--muted);">No PSO assignments yet</td></tr></tbody>
      </table>
    </div>

    <!-- Live Event Log -->
    <div class="card span-6">
      <h2>Live Fleet Event Log (/fleet/status)</h2>
      <div class="log" id="eventLog"><div style="color:var(--muted);">Waiting for events...</div></div>
    </div>
  </div>

<script>
const COLORS = {
  bemo_1: { name: "bemo_1 (Teal)", hex: "#14b8a6" },
  bemo_2: { name: "bemo_2 (Orange)", hex: "#f97316" },
  bemo_3: { name: "bemo_3 (Purple)", hex: "#a855f7" },
};
let placesLoaded = false;

async function post(url, body={}) {
  const res = await fetch(url, { method: "POST", headers: {"Content-Type":"application/json"}, body: JSON.stringify(body) });
  return await res.json();
}
function startStack() {
  post("/api/start", {
    obstacle_scenario: document.getElementById("obsScenario").value,
    rviz: document.getElementById("useRviz").value === "true",
    headless: document.getElementById("useHeadless").value === "true",
  });
}
function stopStack() { post("/api/stop"); }
function sendPreset(name) { post("/api/preset", { preset: name }); }
function sendCustom() {
  post("/api/task", {
    pickup: document.getElementById("pickup").value,
    destination: document.getElementById("dest").value,
    priority: Number(document.getElementById("prio").value),
    authorization: document.getElementById("auth").value,
    payload: document.getElementById("payload").value,
  });
}

function renderRobotCard(rid, info) {
  const meta = COLORS[rid];
  const b = info && info.beacon;
  const doors = (info && info.doorways && info.doorways.length) ? info.doorways.join(", ") : "None";
  const st = b ? (b.state || "idle").toUpperCase() : "OFFLINE";
  const badgeCls = st === "MOVING" ? "b-move" : "b-idle";
  const taskTxt = (b && b.task_id) ? `${b.task_id} [P${b.priority}]` : "—";
  const poseTxt = b ? `(${b.x.toFixed(2)}, ${b.y.toFixed(2)})` : "—";
  const velTxt = b ? `v=${b.v.toFixed(2)} m/s` : "—";
  const targetTxt = (b && b.target) ? b.target : "—";
  const qLen = b ? b.queue_len : 0;
  document.getElementById("card-" + rid).innerHTML = `
    <div class="robot-head">
      <strong><span class="dot" style="background:${meta.hex}"></span>${meta.name}</strong>
      <span class="badge ${badgeCls}">${st}</span>
    </div>
    <div class="kv">
      <div><span>Active Task</span>${taskTxt}</div>
      <div><span>Target</span>${targetTxt}</div>
      <div><span>Map Pose</span>${poseTxt}</div>
      <div><span>Velocity</span>${velTxt}</div>
      <div><span>Queued Tasks</span>${qLen}</div>
      <div><span>Doorway Lock</span>${doors}</div>
    </div>`;
}

async function poll() {
  try {
    const res = await fetch("/api/state");
    const s = await res.json();
    if (!placesLoaded && s.places && s.places.length) {
      const pSel = document.getElementById("pickup");
      const dSel = document.getElementById("dest");
      for (const p of s.places) {
        pSel.add(new Option(p, p));
        dSel.add(new Option(p, p));
      }
      dSel.value = s.places.includes("Ward") ? "Ward" : s.places[0];
      placesLoaded = true;
    }
    const cPill = document.getElementById("connPill");
    cPill.textContent = s.connected ? "ROS 2 Fleet Live" : (s.mock ? "UI Preview (Mock)" : "Waiting for /fleet/state");
    cPill.className = "pill " + (s.connected ? "ok" : "warn");
    const pPill = document.getElementById("procPill");
    pPill.textContent = s.running ? `Running (${s.cfg.obstacle_scenario || "dynamic"})` : "Stack Stopped";
    pPill.className = "pill " + (s.running ? "ok" : "warn");

    const sum = s.summary || {};
    document.getElementById("kComp").textContent = sum.completed ?? 0;
    document.getElementById("kFail").textContent = sum.failed ?? 0;
    document.getElementById("kRej").textContent = sum.rejected ?? 0;
    document.getElementById("kYield").textContent = sum.yield_count ?? 0;
    document.getElementById("kDead").textContent = sum.deadlock_breaks ?? 0;
    document.getElementById("kFit").textContent = (sum.last_pso_fitness != null) ? Number(sum.last_pso_fitness).toFixed(1) : "—";

    for (const rid of Object.keys(COLORS)) renderRobotCard(rid, (s.robots || {})[rid]);

    const ab = document.getElementById("assgnBody");
    if (s.assignments && s.assignments.length) {
      ab.innerHTML = s.assignments.map(a => `
        <tr>
          <td><b>${a.task_id}</b></td>
          <td>${a.robot_id}</td>
          <td><span class="badge ${a.priority >= 5 ? 'b-p5' : 'b-p1'}">P${a.priority}</span></td>
          <td>${Number(a.fitness).toFixed(2)}</td>
          <td>${a.iteration_count}</td>
        </tr>`).join("");
    }
    const el = document.getElementById("eventLog");
    if (s.events && s.events.length) {
      el.innerHTML = s.events.map(e => `<div class="log-item"><b>[${e.time}] ${e.event}</b> — ${e.detail}</div>`).join("");
    }
  } catch (err) {}
}
setInterval(poll, 350);
poll();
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
            self.end_headers()
            self.wfile.write(body)

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                self._send(200, HTML_PAGE.encode("utf-8"), "text/html; charset=utf-8")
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
            if self.path == "/api/start":
                out = backend.start_stack(body)
            elif self.path == "/api/stop":
                out = backend.stop_stack()
            elif self.path == "/api/task":
                out = backend.submit_custom(body)
            elif self.path == "/api/preset":
                out = backend.submit_preset(str(body.get("preset", "")))
            else:
                self._send(404, b"not found", "text/plain")
                return
            self._send(200, json.dumps(out).encode("utf-8"), "application/json")

    return Handler


def main():
    parser = argparse.ArgumentParser(description="BEMO Multi-Robot Swarm Control Panel")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--mock", action="store_true", help="Run UI preview without ROS 2")
    args = parser.parse_args()

    backend = MultiRosBackend(mock=args.mock)
    server = ThreadingHTTPServer((args.host, args.port), make_handler(backend))
    print(f"BEMO Multi-Robot Control Panel running at http://{args.host}:{args.port} (mock={args.mock})")
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        print("\nShutting down control panel...")
    finally:
        server.server_close()


if __name__ == "__main__":
    main()
