#!/usr/bin/env python3
"""BEMO Multi-Robot Fleet Control Panel (A1-style sidebar UI for Gazebo + ROS 2).

Run in WSL after sourcing ROS 2 and student_ws:
    source /opt/ros/jazzy/setup.bash
    source install/setup.bash
    python3 tools/multi_control_panel.py          # open http://localhost:8766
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
from robot_workshop.llm_dispatcher import parse_order  # noqa: E402
from robot_workshop.restricted_zones import RESTRICTED_ZONES, has_access, zone_for_place  # noqa: E402
from robot_workshop.swarm_core import ALLOCATORS, DEFAULT_ROBOT_IDS  # noqa: E402

PANEL_SCENARIOS = ("static", "dynamic", "emergency_reroute")
ALGORITHMS = ("astar8", "astar", "dijkstra")
CONTROLLERS = ("pursuit", "pid", "ddqn", "ppo", "hybrid_ddqn", "hybrid_ppo")
AUTH_LEVELS = (0, 1, 2, 3)
SPEED_MIN, SPEED_MAX = 0.05, 1.00
MAX_POST_BYTES = 65536

LEFTOVER_MARKERS = (
    "gz sim", "gz-sim", "gz_sim", "ros_gz_bridge", "parameter_bridge",
    "fleet_node", "delivery_manager", "obstacle_mover",
    "multi_delivery.launch", "multi_spawn.launch", "robot_state_publisher",
    "controller_manager", "spawner", "lifecycle_manager",
    "ros_gz_sim",
)


def needed_authorization(*places: str) -> int:
    """Smallest authorization level allowing a task to visit all given places."""
    level = 1
    for place in places:
        if place:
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
    """Stop leftover Gazebo/ROS 2 processes from an earlier session (Linux/WSL only)."""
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
        if any(m in cmd for m in LEFTOVER_MARKERS) and ("ros" in cmd or "gz" in cmd):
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
    """Bridges the A1-style web panel to the live 3-BEMO ROS 2 fleet topics."""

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
        self.sim_t: float | None = None
        self.want_speed = 0.35
        self.speed_sent = False
        self.zone_s = 0.0
        self.last_wall = 0.0
        self._last_zone_t: float | None = None
        self.error: str | None = None

        if not mock:
            if not shutil.which("ros2"):
                self.error = "ros2 not found — source /opt/ros/jazzy/setup.bash and install/setup.bash"
                self.node = None
                self.task_pub = None
                self.speed_pub = None
                return
            import rclpy
            from rclpy.qos import DurabilityPolicy, QoSProfile, ReliabilityPolicy
            from std_msgs.msg import Float32, String

            self.String, self.Float32 = String, Float32
            rclpy.init()
            self.node = rclpy.create_node("bemo_multi_control_panel")
            self.task_pub = self.node.create_publisher(String, "/delivery_tasks", 10)
            self.speed_pub = self.node.create_publisher(Float32, "/bemo_speed", 10)

            latched_qos = QoSProfile(
                depth=20,
                reliability=ReliabilityPolicy.RELIABLE,
                durability=DurabilityPolicy.TRANSIENT_LOCAL,
            )
            self.node.create_subscription(String, "/fleet/state", self._on_beacon, 30)
            self.node.create_subscription(String, "/fleet/reservations", self._on_reservation, 30)
            self.node.create_subscription(String, "/fleet/assignments", self._on_assignment, latched_qos)
            self.node.create_subscription(String, "/fleet/status", self._on_status, latched_qos)
            threading.Thread(target=rclpy.spin, args=(self.node,), daemon=True).start()
        else:
            self.node = None
            self.task_pub = None
            self.speed_pub = None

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
        resend = False
        with self.lock:
            t = data.get("t")
            if t is not None:
                t = float(t)
                if self._last_zone_t is not None and 0 < (t - self._last_zone_t) < 2.0:
                    violating = any(
                        b.get("task_id") and any(
                            z.contains(b["x"], b["y"]) and not has_access(b.get("authorization", 1), z.required_authorization)
                            for z in RESTRICTED_ZONES
                        )
                        for b in self.beacons.values()
                    )
                    if violating:
                        self.zone_s += t - self._last_zone_t
                self._last_zone_t = t
                self.sim_t = t
            if "summary" in data and isinstance(data["summary"], dict) and data["summary"]:
                self.summary = data["summary"]
                self.last_wall = time.time()
            srv_speed = data.get("speed")
            if srv_speed is not None and not self.speed_sent and abs(float(srv_speed) - self.want_speed) > 0.01:
                resend = True
            self.speed_sent = True
            ev = data.get("event")
            if ev:
                self.events.appendleft({
                    "t": round(float(self.sim_t or 0.0), 1),
                    "time": time.strftime("%H:%M:%S"),
                    "event": ev,
                    "detail": data.get("detail", ""),
                })
        if resend and self.speed_pub is not None:
            self.speed_pub.publish(self.Float32(data=float(self.want_speed)))

    def meta(self) -> dict:
        return {
            "places": list(PLACES.keys()),
            "scenarios": list(PANEL_SCENARIOS),
            "algorithms": list(ALGORITHMS),
            "controllers": list(CONTROLLERS),
            "allocators": list(ALLOCATORS),
            "speed": [SPEED_MIN, SPEED_MAX],
            "restricted": {z.name: z.required_authorization for z in RESTRICTED_ZONES},
            "error": self.error,
        }

    def start_stack(self, body: dict) -> dict:
        scenario = body.get("scenario", "dynamic")
        algorithm = body.get("algorithm", "astar8")
        controller = body.get("controller", "pursuit")
        allocator = body.get("allocator", "pso")
        speed = max(SPEED_MIN, min(SPEED_MAX, float(body.get("speed", 0.35))))
        rviz = "true" if body.get("rviz", True) else "false"
        if scenario not in PANEL_SCENARIOS or algorithm not in ALGORITHMS \
                or controller not in CONTROLLERS or allocator not in ALLOCATORS:
            return {"ok": False, "error": "invalid scenario, algorithm, controller, or allocator"}

        if self.mock:
            self.cfg = dict(scenario=scenario, algorithm=algorithm, controller=controller, allocator=allocator, rviz=rviz)
            self.want_speed = speed
            return {"ok": True}
        if self.error:
            return {"ok": False, "error": self.error}

        self.stop_stack()
        killed = kill_leftovers()
        cmd = [
            "ros2", "launch", "robot_workshop", "multi_delivery.launch.py",
            f"scenario:={scenario}", f"algorithm:={algorithm}",
            f"controller:={controller}", f"allocator:={allocator}",
            f"speed:={speed:.2f}", f"rviz:={rviz}",
        ]
        with self.lock:
            self.beacons.clear()
            self.reservations.clear()
            self.assignments.clear()
            self.summary = {}
            self.sim_t = None
            self.zone_s = 0.0
            self._last_zone_t = None
            self.last_wall = 0.0
            self.want_speed = speed
            self.speed_sent = False
            self.cfg = dict(scenario=scenario, algorithm=algorithm, controller=controller, allocator=allocator, rviz=rviz)
            self.proc = subprocess.Popen(cmd, start_new_session=True)
            self.events.appendleft({
                "t": 0.0, "time": time.strftime("%H:%M:%S"),
                "event": "LAUNCH",
                "detail": f"3-BEMO ({scenario}, {algorithm}+{controller}, {allocator}, v={speed:.2f}, cleaned={killed})",
            })
        return {"ok": True}

    def stop_stack(self) -> dict:
        with self.lock:
            proc = self.proc
            self.proc = None
        if proc is not None and proc.poll() is None:
            try:
                os.killpg(os.getpgid(proc.pid), signal.SIGINT)
                proc.wait(timeout=8.0)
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
            self.events.appendleft({"t": round(float(self.sim_t or 0.0), 1), "time": time.strftime("%H:%M:%S"), "event": "STOP", "detail": "Stopped"})
        return {"ok": True}

    def set_speed(self, speed: float) -> dict:
        v = max(SPEED_MIN, min(SPEED_MAX, float(speed)))
        self.want_speed = v
        if not self.mock and self.speed_pub is not None:
            self.speed_pub.publish(self.Float32(data=v))
        return {"ok": True}

    def _can_send(self) -> bool:
        return self.mock or (self.proc is not None and self.proc.poll() is None)

    def send_tasks(self, tasks: list[dict]) -> dict:
        if not self._can_send():
            return {"ok": False, "error": "start a fleet first"}
        payload = json.dumps(tasks if len(tasks) > 1 else tasks[0])
        if not self.mock and self.task_pub is not None:
            self.task_pub.publish(self.String(data=payload))
        with self.lock:
            ids = ", ".join(t["id"] for t in tasks)
            self.events.appendleft({
                "t": round(float(self.sim_t or 0.0), 1),
                "time": time.strftime("%H:%M:%S"),
                "event": "ORDER",
                "detail": f"Sent {len(tasks)} task(s): {ids}",
            })
        return {"ok": True, "sent": len(tasks)}

    def submit_go(self, body: dict) -> dict:
        dest = body.get("destination", "")
        pickup = body.get("pickup") or None
        if dest not in PLACES or (pickup and pickup not in PLACES):
            return {"ok": False, "error": "unknown place"}
        task = {
            "id": f"T{self._next_id()}",
            "pickup": pickup or "",
            "destination": dest,
            "priority": max(1, min(5, int(body.get("priority", 1)))),
            "authorization": choose_authorization(body, pickup or "", dest),
            "payload": str(body.get("payload", "supplies")).strip() or "supplies",
        }
        return self.send_tasks([task])

    def submit_emergency(self, body: dict) -> dict:
        dest = body.get("destination", "ICU")
        if dest not in PLACES:
            return {"ok": False, "error": "unknown place"}
        if body.get("approved") is not True:
            return {"ok": False, "error": "an emergency is only sent after you approve it"}
        task = {
            "id": f"E{self._next_id()}",
            "pickup": body.get("pickup") or "",
            "destination": dest,
            "priority": 5,
            "authorization": choose_authorization(body, dest),
            "payload": "emergency supplies",
        }
        return self.send_tasks([task])

    def submit_preset(self, preset: str) -> dict:
        try:
            tasks = build_preset_tasks(preset, self._next_id)
        except ValueError as exc:
            return {"ok": False, "error": str(exc)}
        return self.send_tasks(tasks)

    def submit_nl_order(self, body: dict) -> dict:
        text = str(body.get("text", "") or "").strip()
        if not text:
            return {"ok": False, "tasks": [], "backend": "none", "note": "", "error": "enter a natural-language order"}
        dispatch = bool(body.get("dispatch", False))
        backend = str(body.get("backend", "auto") or "auto").strip().lower()
        if dispatch:
            id_fn = lambda: f"NL{self._next_id()}"
        else:
            preview_n = self.counter

            def id_fn() -> str:
                nonlocal preview_n
                preview_n += 1
                return f"NL{preview_n}"

        parsed = parse_order(text, next_id_fn=id_fn, backend=backend)
        if not parsed.get("ok"):
            return {
                "ok": False,
                "dispatched": False,
                "tasks": parsed.get("tasks") or [],
                "backend": parsed.get("backend", "offline"),
                "note": parsed.get("note", ""),
                "error": parsed.get("error") or "could not parse order",
            }
        tasks = parsed.get("tasks") or []
        if not dispatch:
            return {
                "ok": True,
                "dispatched": False,
                "tasks": tasks,
                "backend": parsed.get("backend", "offline"),
                "note": parsed.get("note", ""),
                "error": None,
            }
        if not tasks:
            return {
                "ok": False,
                "dispatched": False,
                "tasks": [],
                "backend": parsed.get("backend", "offline"),
                "note": parsed.get("note", ""),
                "error": "no tasks parsed from order",
            }
        res = self.send_tasks(tasks)
        return {
            "ok": bool(res.get("ok")),
            "dispatched": bool(res.get("ok")),
            "sent": res.get("sent", 0),
            "tasks": tasks,
            "backend": parsed.get("backend", "offline"),
            "note": parsed.get("note", ""),
            "error": res.get("error"),
        }

    def snapshot(self) -> dict:
        now = time.time()
        with self.lock:
            alive = self.proc is not None and self.proc.poll() is None
            connected = (now - self.last_wall) < 3.5 if self.last_wall > 0 else False
            if self.mock:
                status = "running"
            elif not alive:
                status = "stopped" if not self.summary and not self.beacons else "launch ended"
            elif connected:
                status = "running"
            else:
                status = "starting"

            robots = {}
            for rid in DEFAULT_ROBOT_IDS:
                b = self.beacons.get(rid)
                r = self.reservations.get(rid)
                robots[rid] = {
                    "beacon": b if (b and (now - b.get("_wall", 0)) < 3.5) else None,
                    "doorways": (r.get("doorways", []) if r and (now - r.get("_wall", 0)) < 2.5 else []),
                }
            return {
                "status": status,
                "error": self.error,
                "t": self.sim_t,
                "speed": self.want_speed if not self.summary else self.summary.get("speed", self.want_speed),
                "restricted_s": round(self.zone_s, 1),
                "cfg": self.cfg,
                "robots": robots,
                "summary": self.summary,
                "assignments": list(self.assignments)[:10],
                "events": list(self.events)[:25],
            }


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
select,input[type=text]{flex:1;min-width:0;padding:8px 9px;border:1px solid var(--line);border-radius:8px;background:var(--soft);color:var(--ink);font:inherit;transition:border-color .15s}
select:focus,input:focus,button:focus-visible{outline:2px solid var(--accent);outline-offset:1px}
input[type=range]{flex:1;min-width:0;accent-color:var(--accent);height:26px}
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
.kv{display:grid;grid-template-columns:1fr 1fr;gap:4px 16px;margin-top:10px}
.kv div{display:flex;justify-content:space-between;border-bottom:1px dashed var(--line);padding:3px 0;font-size:13px}
.kv span:first-child{color:var(--mute)}
.bot{border:1px solid var(--line);border-left-width:4px;border-radius:10px;padding:8px 10px;margin-bottom:7px;background:var(--soft)}
.bot:last-child{margin-bottom:0}
.bot-head{display:flex;justify-content:space-between;align-items:center;font-weight:700;font-size:13px}
.bot-meta{font-size:12px;color:var(--mute);margin-top:2px;display:flex;justify-content:space-between;flex-wrap:wrap;gap:4px}
.tag{display:inline-block;padding:1px 8px;border-radius:99px;background:var(--panel);border:1px solid var(--line);font-size:11.5px;font-weight:600}
.tag.hi{border-color:var(--emerg);color:var(--emerg)}
.tag.ok{border-color:var(--ok);color:var(--ok)}
details summary{cursor:pointer;color:var(--mute);font-size:12.5px;margin-top:8px}
#log,#psoLog{font:12px/1.5 ui-monospace,Menlo,Consolas,monospace;max-height:240px;overflow:auto;margin-top:8px}
#log div,#psoLog div{padding:3px 0;border-bottom:1px solid var(--line)}
.PREEMPTED,.BLOCKED,.STUCK,.WAITING_FOR_ROUTE,.FLEET_PREEMPT{color:var(--warn)} .COMPLETED{color:var(--ok)} .ACCESS_DENIED,.FAILED,.REJECTED{color:var(--emerg)}
#err{display:none;background:var(--emerg);color:#fff;padding:9px 12px;border-radius:10px;font-size:13px}
a{color:var(--accent)}
#toast{position:fixed;left:50%;bottom:18px;transform:translate(-50%,40px);background:var(--ink);color:var(--bg);padding:10px 16px;border-radius:10px;font-size:13.5px;opacity:0;transition:all .25s;pointer-events:none;max-width:90vw;z-index:20}
#toast.show{opacity:1;transform:translate(-50%,0)} #toast.bad{background:var(--emerg);color:#fff}
#modal{position:fixed;inset:0;background:rgba(0,0,0,.5);display:none;align-items:center;justify-content:center;z-index:10;padding:16px}
#modal.show{display:flex;animation:fade .15s}
@keyframes fade{from{opacity:0}}
#box{background:var(--panel);border-radius:14px;padding:18px;max-width:380px;width:100%;border:1.5px solid var(--emerg)}
#box h3{margin:0 0 6px;color:var(--emerg);font-size:17px} #box p{margin:0 0 14px;color:var(--ink)}
#box .row{margin:0;justify-content:flex-end}
.danger{background:var(--emerg);color:#fff;border-color:var(--emerg);font-weight:700}
.nl-out{margin:6px 0 0;padding:8px 10px;border-radius:8px;background:var(--soft);border:1px solid var(--line);font:12px/1.45 ui-monospace,Menlo,Consolas,monospace;white-space:pre-wrap;word-break:break-word;max-height:200px;overflow:auto}
.mic-btn{flex:0 0 auto;display:inline-flex;align-items:center;justify-content:center;width:36px;height:36px;padding:0;border-radius:9px}
.mic-btn.listening{background:var(--emerg);color:#fff;border-color:var(--emerg);animation:micPulse 1.1s ease-in-out infinite}
.mic-btn.listening:hover{border-color:var(--emerg);filter:brightness(1.08)}
@keyframes micPulse{0%,100%{box-shadow:0 0 0 0 rgba(239,68,68,.55)}50%{box-shadow:0 0 0 7px rgba(239,68,68,0)}}
.voice-hint{font-size:12px;color:var(--mute);margin:-2px 0 4px;display:flex;align-items:center;gap:6px}
.voice-hint.listening{color:var(--emerg);font-weight:600}
.voice-hint.listening::before{content:"";width:7px;height:7px;border-radius:50%;background:var(--emerg);animation:pulse 1s infinite;flex:0 0 auto}
.voice-hint.err{color:var(--warn)}
</style>
</head>
<body>
<main>
  <header><h1>BEMO Fleet Control (3×)</h1><span id="pill"><i></i><span id="pillTxt">stopped</span></span></header>
  <div id="err"></div>

  <section class="card" id="envCard">
    <h2>1 · Environment</h2>
    <div class="seg" id="sc"></div>
    <div class="cap" id="scCap" style="margin-top:6px"></div>
    <div class="row"><span class="lbl">Algorithm</span><div class="seg" id="alg"></div></div>
    <div class="row"><span class="lbl">Controller</span><div class="seg" id="ctl"></div></div>
    <div class="cap">Presets: <a href="#" data-p="dijkstra,pursuit">Dijkstra + Pure Pursuit</a> · <a href="#" data-p="astar,pid">A* + PID</a> · <a href="#" data-p="astar,ddqn">A* + DDQN</a> · <a href="#" data-p="astar,ppo">A* + PPO</a></div>
    <div class="row"><span class="lbl">Allocator</span><div class="seg" id="alc"></div></div>
    <div class="row"><span class="lbl">RViz2 GUI</span><div class="seg" id="rv"><button data-v="true">Show RViz2</button><button data-v="false">No RViz2</button></div></div>
    <div class="row"><button class="primary wide" id="start">Launch Gazebo Fleet</button></div>
    <div class="row" style="margin-top:0"><button class="wide" id="stop">Stop</button></div>
  </section>

  <section class="card locked" id="orderCard">
    <h2>2 · Orders <span id="orderHint" style="text-transform:none;letter-spacing:0;font-weight:500"></span></h2>
    <div class="cap" id="ordCap">Discrete PSO assigns orders across all 3 BEMOs from wherever they are now.</div>
    <div class="chips" id="dest"></div>
    <div class="row"><button class="primary wide" id="send">Send BEMO</button></div>
    <details><summary>More options</summary>
      <div class="row"><span class="lbl">Pick up first at</span><select id="pick"></select></div>
      <div class="row"><span class="lbl">Access</span><select id="auth"></select></div>
      <div class="row"><button class="wide" id="batch">Queue 6-Task Concurrent Batch</button></div>
      <div class="row"><button class="wide" id="unauth">Test Unauthorized OT (Auth L1)</button></div>
    </details>
  </section>

  <section class="card" id="nlCard">
    <h2>Voice &amp; Natural-Language Order <span id="nlBadge" class="tag" style="display:none;text-transform:none;letter-spacing:0"></span></h2>
    <div class="cap">Speak or type one or more deliveries in plain English. Preview first, then click Send.</div>
    <div class="row" style="margin-top:4px">
      <input type="text" id="nlText" placeholder="e.g. Urgent blood pack from Pharmacy to ICU">
      <button type="button" id="nlMic" class="mic-btn" title="Voice input — click to speak" aria-label="Voice input" aria-pressed="false"><svg width="16" height="16" viewBox="0 0 24 24" fill="none" stroke="currentColor" stroke-width="2" stroke-linecap="round" stroke-linejoin="round" aria-hidden="true"><path d="M12 2a3 3 0 0 0-3 3v7a3 3 0 0 0 6 0V5a3 3 0 0 0-3-3Z"/><path d="M19 10v2a7 7 0 0 1-14 0v-2"/><line x1="12" y1="19" x2="12" y2="22"/></svg></button>
    </div>
    <div id="nlVoiceHint" class="voice-hint" style="display:none"></div>
    <div class="row">
      <button id="nlParse" style="flex:1">Parse</button>
      <button class="primary" id="nlSend" style="flex:1">Send</button>
    </div>
    <div id="nlNote" class="cap" style="display:none;margin-top:2px"></div>
    <pre id="nlOut" class="nl-out" style="display:none"></pre>
  </section>

  <section class="card locked" id="emCard">
    <h2>Emergency</h2>
    <div class="row" style="margin-top:0"><span class="lbl">Go to</span><select id="eDest"></select></div>
    <div class="row"><button class="emerg wide" id="emerg">🚨 Emergency…</button></div>
    <div class="cap">Needs your approval first. Preempts a routine BEMO, prioritizes the emergency, and resumes interrupted tasks across the fleet.</div>
  </section>

  <section class="card locked" id="spCard">
    <h2>Speed</h2>
    <div class="row" style="margin-top:0"><span class="lbl"><b id="vTxt">0.35</b> m/s</span><button id="vDown">−</button><input type="range" id="v" step="0.05"><button id="vUp">+</button></div>
    <div class="chips"><button class="chip" data-v="0.25">Slow</button><button class="chip" data-v="0.35">Normal</button><button class="chip" data-v="0.70">Fast</button><button class="chip" data-v="1.00">Max</button></div>
    <div class="cap">Applies live to all 3 BEMOs. They slow down near people and peers automatically.</div>
  </section>

  <section class="card">
    <h2>Fleet (3 BEMOs)</h2>
    <div id="fleetBots"></div>
    <div class="kv">
      <div><span>Time</span><span id="mT">–</span></div><div><span>Distance</span><span id="mD">–</span></div>
      <div><span>Completed</span><span id="mComp">0</span></div><div><span>Access denied</span><span id="mRej">0</span></div>
      <div><span>Replans</span><span id="mR">–</span></div><div><span>Waited</span><span id="mW">–</span></div>
      <div><span>Forbidden zone</span><span id="mZ">–</span></div><div><span>Yields / Deadlocks</span><span id="mYD">0 / 0</span></div>
      <div><span>Allocator</span><span id="mAlc">–</span></div><div><span>Fitness</span><span id="mFit">–</span></div>
    </div>
    <details><summary>Allocation log</summary><div id="psoLog"></div></details>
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
const store = {
  get(k, d){ try { const v = localStorage.getItem('bemo_multi.' + k); return v === null ? d : JSON.parse(v); } catch(e){ return d; } },
  set(k, v){ try { localStorage.setItem('bemo_multi.' + k, JSON.stringify(v)); } catch(e){} },
};
let meta, running = false, speedTouched = 0, dest = 'Ward', lastHtml = {};
const sel = {
  scenario: store.get('scenario', 'dynamic'),
  algorithm: store.get('algorithm', 'astar8'),
  controller: store.get('controller', 'pursuit'),
  allocator: store.get('allocator', 'pso'),
  rviz: store.get('rviz', 'true'),
};
const CAP = {
  static: 'No moving people — pure 3-robot parallelism and doorway coordination.',
  dynamic: 'Three people walking in corridors & Reception (clear of west docks).',
  emergency_reroute: 'Same traffic as Dynamic. Trigger the emergency yourself when ready.',
};
const BOT_META = {
  bemo_1: {label:'bemo_1 (Teal)', color:'var(--teal)'},
  bemo_2: {label:'bemo_2 (Orange)', color:'var(--orange)'},
  bemo_3: {label:'bemo_3 (Purple)', color:'var(--purple)'},
};
const nice = n => (n || '').replace(/_/g, ' ');
function toast(msg, bad){ const t = $('#toast'); t.textContent = msg; t.className = 'show' + (bad ? ' bad' : '');
  clearTimeout(toast.h); toast.h = setTimeout(() => t.className = '', 3200); }
function setHtml(id, html){ if (lastHtml[id] !== html){ lastHtml[id] = html; $(id).innerHTML = html; } }
function seg(el, values, key, labels){
  el.innerHTML = '';
  values.forEach(v => { const b = document.createElement('button'); b.textContent = labels[v] || v;
    b.onclick = () => { sel[key] = v; store.set(key, v); paint(); }; b.dataset.v = v; el.appendChild(b); });
}
function paint(){
  for (const [id,key] of [['sc','scenario'],['alg','algorithm'],['ctl','controller'],['alc','allocator'],['rv','rviz']])
    document.querySelectorAll('#'+id+' button').forEach(b => b.classList.toggle('on', b.dataset.v === sel[key]));
  $('#scCap').textContent = CAP[sel.scenario] || '';
  $('#ordCap').textContent = (sel.allocator === 'priority_distance' ? 'Priority Queue + Distance' : 'Discrete PSO') +
    ' assigns orders across all 3 BEMOs from wherever they are now.';
  document.querySelectorAll('#dest .chip').forEach(b => b.classList.toggle('on', b.dataset.v === dest));
  $('#send').textContent = 'Send BEMO to ' + nice(dest);
}
const reply = (r, ok) => r.ok ? toast(ok) : toast(r.error || 'Refused: see the event log.', true);

function render(s){
  const st = s.status || 'stopped';
  running = st === 'running';
  $('#pill').className = st;
  $('#pillTxt').textContent = st === 'starting' ? 'starting 3 BEMOs (~25 s)' : st;
  for (const id of ['#orderCard','#emCard','#spCard']) $(id).classList.toggle('locked', !running);
  $('#nlSend').disabled = !running;
  $('#nlSend').title = running ? '' : 'Launch Gazebo first';
  $('#orderHint').textContent = running ? '' : (st === 'starting' ? 'unlocks when fleet is ready' : 'launch Gazebo first');
  $('#start').textContent = (st === 'stopped' || st === 'launch ended') ? 'Launch Gazebo Fleet' : 'Restart Gazebo Fleet';
  if (s.error){ $('#err').style.display = 'block'; $('#err').textContent = s.error; }

  const botsHtml = Object.keys(BOT_META).map(rid => {
    const info = (s.robots || {})[rid] || {};
    const b = info.beacon;
    const doors = (info.doorways && info.doorways.length) ? 'Door: ' + info.doorways.join(', ') : 'No lock';
    const state = b ? (b.state || 'idle') : 'offline';
    const task = (b && b.task_id) ? `${b.task_id} → ${nice(b.target)} [P${b.priority}]` : (b ? 'Idle — waiting for orders' : 'Not connected');
    const pose = b ? `(${b.x.toFixed(1)}, ${b.y.toFixed(1)}) · ${b.v.toFixed(2)} m/s` : '—';
    const cls = (b && b.priority >= 5) ? 'hi' : (state === 'moving' ? 'ok' : '');
    return `<div class="bot" style="border-left-color:${BOT_META[rid].color}">
      <div class="bot-head"><span>${BOT_META[rid].label}</span><span class="tag ${cls}">${state}</span></div>
      <div class="bot-meta"><span>${task}</span><span>${pose}</span></div>
      <div class="bot-meta"><span>Queue: ${b ? b.queue_len : 0}</span><span>${doors}</span></div>
    </div>`;
  }).join('');
  setHtml('#fleetBots', botsHtml);

  const m = s.summary || {};
  $('#mT').textContent = s.t != null ? Math.round(s.t) + ' s' : '–';
  $('#mD').textContent = m.distance_m != null ? m.distance_m + ' m' : '–';
  $('#mComp').textContent = m.completed_count ?? 0;
  $('#mRej').textContent = m.rejected_count ?? 0;
  $('#mR').textContent = m.replans != null ? m.replans : '–';
  $('#mW').textContent = m.wait_s != null ? m.wait_s + ' s' : '–';
  $('#mZ').textContent = s.restricted_s != null ? s.restricted_s + ' s' : '–';
  $('#mYD').textContent = `${m.yield_count ?? 0} / ${m.deadlock_breaks ?? 0}`;
  $('#mAlc').textContent = m.allocator === 'priority_distance' ? 'Priority+Dist' : (m.allocator ? 'Discrete PSO' : '–');
  $('#mFit').textContent = m.last_pso_fitness != null ? Number(m.last_pso_fitness).toFixed(1) : '–';

  setHtml('#psoLog', (s.assignments || []).map(a =>
    `<div><b>${a.task_id}</b> → ${a.robot_id} [P${a.priority}] · ${a.allocator||'pso'} fit=${Number(a.fitness).toFixed(1)}</div>`
  ).join('') || '<div style="color:var(--mute)">No allocations yet</div>');

  setHtml('#log', (s.events || []).map(e =>
    `<div class="${e.event}">${e.t} s · <b>${e.event}</b> — ${e.detail}</div>`
  ).join('') || '<div style="color:var(--mute)">Waiting for events…</div>');

  if (s.speed != null && Date.now() - speedTouched > 1500){
    $('#v').value = s.speed; $('#vTxt').textContent = (+s.speed).toFixed(2);
  }
}

async function poll(){
  try { render(await (await fetch('/api/state')).json()); } catch(e){ $('#pillTxt').textContent = 'panel offline'; }
  setTimeout(poll, 400);
}

async function init(){
  meta = await (await fetch('/api/meta')).json();
  if (meta.error){ $('#err').style.display = 'block'; $('#err').textContent = meta.error; }
  seg($('#sc'), meta.scenarios, 'scenario', {static:'Static', dynamic:'Dynamic', emergency_reroute:'Emergency'});
  seg($('#alg'), meta.algorithms, 'algorithm', {astar8:'A* 8-dir', astar:'A* 4-dir', dijkstra:'Dijkstra'});
  seg($('#ctl'), meta.controllers, 'controller', {pursuit:'Pure Pursuit', pid:'PID', ddqn:'DDQN', ppo:'PPO'});
  seg($('#alc'), meta.allocators, 'allocator', {pso:'Discrete PSO', priority_distance:'Priority + Dist'});
  document.querySelectorAll('#rv button').forEach(b => b.onclick = () => { sel.rviz = b.dataset.v; store.set('rviz', sel.rviz); paint(); });

  const names = meta.places.filter(n => n !== 'Dock');
  $('#dest').innerHTML = names.map(n => `<button class="chip ${meta.restricted[n] ? 'lock' : ''}" data-v="${n}">${nice(n)}</button>`).join('');
  document.querySelectorAll('#dest .chip').forEach(b => b.onclick = () => { dest = b.dataset.v; paint(); });
  $('#eDest').innerHTML = names.map(n => `<option value="${n}">${nice(n)}${meta.restricted[n] ? ' (restricted)' : ''}</option>`).join('');
  $('#eDest').value = 'Ward';
  $('#pick').innerHTML = '<option value="">— none (go straight there) —</option>' + names.map(n => `<option value="${n}">${nice(n)}</option>`).join('');
  const AUTHN = {auto:'auto (what the places need)', 1:'1 · ordinary (ICU / OT closed)', 2:'2 · ICU allowed', 3:'3 · ICU + OT allowed', 0:'0 · override (all open)'};
  $('#auth').innerHTML = ['auto',1,2,3,0].map(a => `<option value="${a}">${AUTHN[a]}</option>`).join('');
  $('#v').min = meta.speed[0]; $('#v').max = meta.speed[1]; $('#v').value = 0.35;
  paint(); poll();
}

const setSpeed = v => {
  v = Math.max(meta.speed[0], Math.min(meta.speed[1], +v));
  speedTouched = Date.now();
  $('#v').value = v; $('#vTxt').textContent = v.toFixed(2);
  api('speed', {speed: v});
};

$('#start').onclick = async () => {
  const r = await api('start', {...sel, speed: +$('#v').value, rviz: sel.rviz === 'true'});
  r.ok ? toast('Launching 3 BEMOs… orders unlock in ~25 s') : toast(r.error || 'Could not start', true);
};
$('#stop').onclick = () => api('stop').then(() => toast('Stopped'));
$('#send').onclick = async () => {
  const r = await api('go', {destination: dest, pickup: $('#pick').value, authorization: $('#auth').value, priority: 1});
  reply(r, 'Order sent: ' + nice(dest));
};
$('#batch').onclick = async () => { const r = await api('preset', {preset:'routine_batch'}); reply(r, 'Queued ' + (r.sent || 0) + ' concurrent tasks'); };
$('#unauth').onclick = async () => { const r = await api('preset', {preset:'unauthorized_ot'}); reply(r, 'Sent unauthorized OT test — check event log'); };

function showNlResult(r){
  if (r.backend && r.backend !== 'none'){
    $('#nlBadge').textContent = r.backend;
    $('#nlBadge').style.display = '';
  } else {
    $('#nlBadge').style.display = 'none';
  }
  const noteParts = [];
  if (r.note) noteParts.push(r.note);
  if (r.tasks && r.tasks.length){
    const summary = r.tasks.map(t => `${t.id}: ${(t.pickup ? nice(t.pickup) + ' → ' : '')}${nice(t.destination)} [P${t.priority}, A${t.authorization}] (${t.payload})`).join(' · ');
    noteParts.push(summary);
    $('#nlOut').textContent = JSON.stringify(r.tasks, null, 2);
    $('#nlOut').style.display = '';
  } else {
    $('#nlOut').style.display = 'none';
  }
  if (r.error) noteParts.push('Error: ' + r.error);
  $('#nlNote').textContent = noteParts.join(' — ');
  $('#nlNote').style.display = noteParts.length ? '' : 'none';
}
let nlListening = false, nlRec = null;
function setVoiceHint(msg, cls){
  const el = $('#nlVoiceHint');
  el.textContent = msg || '';
  el.className = 'voice-hint' + (cls ? ' ' + cls : '');
  el.style.display = msg ? '' : 'none';
}
function stopVoice(){
  if (nlListening && nlRec){ try { nlRec.stop(); } catch(_){} }
}
async function runNl(dispatch){
  stopVoice();
  const text = ($('#nlText').value || '').trim();
  if (!text){ toast('Enter a natural-language order first', true); $('#nlText').focus(); return; }
  $('#nlParse').disabled = true;
  $('#nlSend').disabled = true;
  try {
    const r = await api('nl_order', {text, dispatch, backend: 'auto'});
    showNlResult(r);
    if (dispatch){
      reply(r, `Sent ${r.sent || 0} task(s) via ${r.backend || 'offline'}`);
    } else {
      reply(r, `Parsed ${(r.tasks || []).length} task(s) via ${r.backend || 'offline'}`);
    }
  } catch (e){
    toast('Request failed', true);
  } finally {
    $('#nlParse').disabled = false;
    $('#nlSend').disabled = !running;
  }
}
$('#nlParse').onclick = () => runNl(false);
$('#nlSend').onclick = () => runNl(true);
$('#nlText').addEventListener('keydown', e => { if (e.key === 'Enter'){ e.preventDefault(); runNl(false); } });

(function initVoice(){
  const SpeechRec = window.SpeechRecognition || window.webkitSpeechRecognition;
  const btn = $('#nlMic');
  if (!SpeechRec){
    btn.disabled = true;
    btn.title = 'Voice input unavailable — browser does not support Web Speech API (try Chrome or Edge)';
    setVoiceHint('Voice input unavailable in this browser (Web Speech API required). Typing still works.', '');
    return;
  }
  const rec = new SpeechRec();
  rec.lang = 'en-US';
  rec.interimResults = true;
  rec.continuous = false;
  rec.maxAlternatives = 1;
  nlRec = rec;
  let finalTranscript = '', autoParsed = false;

  rec.onstart = () => {
    nlListening = true;
    btn.classList.add('listening');
    btn.setAttribute('aria-pressed', 'true');
    btn.title = 'Listening… click to stop';
    setVoiceHint('Listening… speak your delivery order (click mic to stop)', 'listening');
  };
  rec.onresult = e => {
    let fin = '', interim = '';
    for (let i = 0; i < e.results.length; i++){
      const res = e.results[i];
      const txt = (res[0] && res[0].transcript) ? res[0].transcript : '';
      if (res.isFinal) fin += txt;
      else interim += txt;
    }
    finalTranscript = fin.trim();
    const combined = (finalTranscript + (interim ? (finalTranscript ? ' ' : '') + interim.trim() : '')).trim();
    if (combined) $('#nlText').value = combined;
    if (finalTranscript && !autoParsed){
      autoParsed = true;
      setVoiceHint('Heard order — preview parsed below. Review before clicking Send.', '');
      runNl(false);
    }
  };
  rec.onerror = e => {
    nlListening = false;
    btn.classList.remove('listening');
    btn.setAttribute('aria-pressed', 'false');
    const code = e && e.error;
    if (code === 'not-allowed' || code === 'service-not-allowed'){
      btn.title = 'Microphone permission denied — allow mic access in browser settings';
      setVoiceHint('Microphone permission denied. Allow mic access in browser settings or type your order.', 'err');
      toast('Microphone permission denied', true);
    } else if (code === 'no-speech'){
      btn.title = 'Voice input — click to speak';
      setVoiceHint('No speech detected. Click the mic and try again.', 'err');
    } else if (code === 'audio-capture'){
      btn.title = 'Voice input — click to speak';
      setVoiceHint('No microphone found. Check your audio input or type your order.', 'err');
    } else if (code === 'network'){
      btn.title = 'Voice input — click to speak';
      setVoiceHint('Speech recognition service unavailable (network error).', 'err');
    } else if (code !== 'aborted'){
      btn.title = 'Voice input — click to speak';
      setVoiceHint('Voice input error: ' + (code || 'unknown'), 'err');
    } else {
      btn.title = 'Voice input — click to speak';
      setVoiceHint('', '');
    }
  };
  rec.onend = () => {
    nlListening = false;
    btn.classList.remove('listening');
    btn.setAttribute('aria-pressed', 'false');
    if (btn.title === 'Listening… click to stop') btn.title = 'Voice input — click to speak';
    if (!autoParsed && finalTranscript){
      autoParsed = true;
      setVoiceHint('Heard order — preview parsed below. Review before clicking Send.', '');
      runNl(false);
    } else if ($('#nlVoiceHint').classList.contains('listening')){
      setVoiceHint('', '');
    }
  };
  btn.onclick = () => {
    if (nlListening){
      try { rec.stop(); } catch(_){}
      return;
    }
    finalTranscript = '';
    autoParsed = false;
    try {
      rec.start();
    } catch(err){
      setVoiceHint('Could not start voice input: ' + (err && err.message ? err.message : 'unavailable'), 'err');
    }
  };
})();

$('#v').oninput = e => setSpeed(e.target.value);
$('#vUp').onclick = () => setSpeed(+$('#v').value + 0.05);
$('#vDown').onclick = () => setSpeed(+$('#v').value - 0.05);
document.querySelectorAll('[data-v].chip').forEach(b => { if (b.closest('#spCard')) b.onclick = () => setSpeed(+b.dataset.v); });
document.querySelectorAll('[data-p]').forEach(a => a.onclick = e => {
  e.preventDefault();
  [sel.algorithm, sel.controller] = a.dataset.p.split(',');
  store.set('algorithm', sel.algorithm); store.set('controller', sel.controller); paint();
});

const modal = $('#modal');
$('#emerg').onclick = () => {
  const d = $('#eDest').value;
  $('#mTxt').textContent = `Send an emergency delivery (priority 5) to ${nice(d)}? A busy BEMO will pause its routine task, handle this first, then resume.`;
  modal.classList.add('show'); $('#mNo').focus();
};
$('#mNo').onclick = () => modal.classList.remove('show');
modal.onclick = e => { if (e.target === modal) modal.classList.remove('show'); };
document.addEventListener('keydown', e => { if (e.key === 'Escape') modal.classList.remove('show'); });
$('#mYes').onclick = async () => {
  modal.classList.remove('show');
  const d = $('#eDest').value;
  const r = await api('emergency', {destination: d, authorization: $('#auth').value, approved: true});
  reply(r, '🚨 Emergency sent: ' + nice(d));
};

init();
</script>
</body>
</html>
"""


def make_handler(backend: MultiRosBackend):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *args):
            return

        def _send(self, code: int, body: bytes | dict, ctype: str = "application/json"):
            if not isinstance(body, bytes):
                body = json.dumps(body).encode("utf-8")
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
                self._send(200, backend.meta())
            elif self.path == "/api/state":
                self._send(200, backend.snapshot())
            else:
                self._send(404, {"error": "not found"})

        def do_POST(self):
            ctype = (self.headers.get("Content-Type") or "").split(";", 1)[0].strip().lower()
            if ctype != "application/json":
                self._send(415, {"ok": False, "error": "Content-Type must be application/json"})
                return
            try:
                length = int(self.headers.get("Content-Length", "0") or 0)
            except ValueError:
                self._send(400, {"ok": False, "error": "invalid Content-Length"})
                return
            if length < 0:
                self._send(400, {"ok": False, "error": "invalid Content-Length"})
                return
            if length > MAX_POST_BYTES:
                self._send(413, {"ok": False, "error": "request body too large"})
                return
            raw = self.rfile.read(length) if length > 0 else b"{}"
            try:
                body = json.loads(raw.decode("utf-8")) if raw else {}
            except ValueError:
                self._send(400, {"ok": False, "error": "invalid JSON body"})
                return
            if not isinstance(body, dict):
                self._send(400, {"ok": False, "error": "JSON body must be an object"})
                return
            action = self.path.rsplit("/", 1)[-1]
            try:
                if action == "start":
                    out = backend.start_stack(body)
                elif action == "stop":
                    out = backend.stop_stack()
                elif action == "speed":
                    out = backend.set_speed(float(body.get("speed", 0.35)))
                elif action in ("go", "task"):
                    out = backend.submit_go(body)
                elif action == "emergency":
                    out = backend.submit_emergency(body)
                elif action == "preset":
                    out = backend.submit_preset(str(body.get("preset", "")))
                elif action == "nl_order":
                    out = backend.submit_nl_order(body)
                else:
                    self._send(404, {"error": "not found"})
                    return
            except (ValueError, TypeError) as exc:
                self._send(400, {"ok": False, "error": str(exc)})
                return
            self._send(200, out)

    return Handler


def main():
    parser = argparse.ArgumentParser(description="BEMO Multi-Robot Fleet Control Panel")
    parser.add_argument("--host", default="127.0.0.1")
    parser.add_argument("--port", type=int, default=8766)
    parser.add_argument("--mock", action="store_true", help="Run UI preview without ROS 2")
    args = parser.parse_args()

    killed = 0 if args.mock else kill_leftovers()
    if killed:
        print(f"stopped {killed} leftover processes from an earlier run")

    backend = MultiRosBackend(mock=args.mock)
    server = ThreadingHTTPServer((args.host, args.port), make_handler(backend))
    print(f"BEMO Fleet Control Panel: http://{args.host}:{args.port} (mock={args.mock})")
    if backend.error:
        print("WARNING:", backend.error)

    if not args.mock:
        signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
        if hasattr(signal, "SIGHUP"):
            signal.signal(signal.SIGHUP, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
    try:
        server.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        if not args.mock:
            backend.stop_stack()
            kill_leftovers()
        server.server_close()


if __name__ == "__main__":
    main()
