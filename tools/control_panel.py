#!/usr/bin/env python3
"""BEMO control panel: a controls-only web page for the Gazebo simulation.


    source /opt/ros/jazzy/setup.bash && source install/setup.bash
    python3 tools/control_panel.py            # then open http://localhost:8765

The simulation runs ONLY in Gazebo.  This page draws no map and simulates nothing; it is a remote
control that you place next to the Gazebo window.  It can

  * start / stop Gazebo with a scenario   static | dynamic | emergency  (+ N random fixed obstacles)
  * choose the algorithm               astar8 | astar | dijkstra
  * choose the controller              pursuit | pid | ddqn | ppo
    (Pure Pursuit, PID, Double DQN, or PPO)
  * change BEMO's speed while it drives
  * ORDERS: "go to X" (from wherever BEMO is now; an optional pickup stop first).  BEMO does
    NOTHING that you did not order: no task is started automatically.
  * EMERGENCY (priority-5 task): sent only after you approve it in the confirmation box
  * show the active task, the queue, the metrics and the event log

How it talks to ROS 2 (same topics the delivery manager already uses)
  start  -> runs ``ros2 launch robot_workshop delivery_scenario.launch.py scenario:=.. algorithm:=..
            controller:=.. speed:=..`` (Gazebo + AMCL + delivery manager + the scenario's tasks)
  tasks  -> /delivery_tasks   (std_msgs/String, JSON)
  speed  -> /bemo_speed       (std_msgs/Float32, m/s)
  status <- /bemo_state       (std_msgs/String, JSON, 5 Hz, published by delivery_manager)

Access level of a task ("Access" box): ``auto`` gives the task exactly the clearance its pickup and
destination need (ICU = 2, Operating Theatre = 3, everything else = 1).  It never grants more, so the
robot still cannot drive THROUGH a restricted room it has no business in.
"""
import argparse
import json
import os
import random
import shutil
import signal
import subprocess
import sys
import threading
import time
from http.server import BaseHTTPRequestHandler, ThreadingHTTPServer

HERE = os.path.dirname(os.path.abspath(__file__))
ROOT = os.path.join(HERE, "..")
sys.path.insert(0, os.path.join(ROOT, "src", "robot_workshop"))         # works before AND after colcon build
from robot_workshop.hospital_nav_core import PLACES                     # noqa: E402
from robot_workshop.llm_dispatcher import parse_order                   # noqa: E402
from robot_workshop.restricted_zones import (RESTRICTED_ZONES, has_access,   # noqa: E402
                                             zone_for_place)
from robot_workshop.scenarios import SCENARIO_TASKS                     # noqa: E402

PANEL_SCENARIOS = ("static", "dynamic", "emergency_reroute")
ALGORITHMS = ("astar8", "astar", "dijkstra")
CONTROLLERS = ("pursuit", "pid", "ddqn", "ppo", "hybrid_ddqn", "hybrid_ppo")
AUTH_LEVELS = (0, 1, 2, 3)     # 1 ordinary, 2 +ICU, 3 +Operating Theatre, 0 = unrestricted override
SPEED_MIN, SPEED_MAX = 0.05, 1.00
MAX_OBSTACLES = 12


# ------------------------------------------------------------------ access level
def needed_authorization(*places):
    """Smallest authorization that lets a task visit all of ``places`` (1 if none is restricted)."""
    level = 1
    for place in places:
        zone = zone_for_place(place)
        if zone is not None:
            level = max(level, zone.required_authorization)
    return level


def choose_authorization(body, *places):
    raw = body.get("authorization", "auto")
    if raw in ("auto", None, ""):
        return needed_authorization(*places)
    value = int(raw)
    return value if value in AUTH_LEVELS else 1


# ------------------------------------------------------------------ leftovers from an earlier run
# The launched stack runs in its own session, so closing the terminal or the panel without pressing
# Stop leaves Gazebo and the delivery manager running.  The next launch would then talk to the OLD
# manager (same /delivery_tasks topic): old queue, old orders, "task id already exists".
LEFTOVER_MARKERS = ("gz sim", "gz-sim", "gz_sim", "ros_gz_bridge", "parameter_bridge", "delivery_manager",
                    "obstacle_mover", "scenario_runner", "delivery_scenario.launch",
                    "robot_state_publisher", "controller_manager", "spawner",
                    "lifecycle_manager", "ros_gz_sim")
MAX_POST_BYTES = 65536


def kill_leftovers():
    """Stop every process of an earlier BEMO run (never this panel, its parents or its shell)."""
    if not os.path.isdir("/proc"):
        return 0
    mine = set()
    pid = os.getpid()
    while pid > 1 and pid not in mine:                      # this process and all its ancestors
        mine.add(pid)
        try:
            with open("/proc/%d/stat" % pid) as f:
                pid = int(f.read().rsplit(")", 1)[1].split()[1])
        except (OSError, ValueError, IndexError):
            break
    victims = []
    for name in os.listdir("/proc"):
        if not name.isdigit() or int(name) in mine:
            continue
        try:
            with open("/proc/%s/cmdline" % name, "rb") as f:
                cmd = f.read().replace(b"\0", b" ").decode("utf8", "ignore")
        except OSError:
            continue
        if "control_panel.py" in cmd or not cmd.strip():
            continue
        if any(m in cmd for m in LEFTOVER_MARKERS) and ("ros" in cmd or "gz" in cmd):
            victims.append(int(name))
    for sig in (signal.SIGINT, signal.SIGKILL):
        for v in victims:
            try:
                os.kill(v, sig)
            except OSError:
                pass
        time.sleep(2.0 if sig == signal.SIGINT else 0.0)
    return len(victims)


# ------------------------------------------------------------------ ROS 2 backend
class RosBackend:
    def __init__(self):
        import rclpy
        from std_msgs.msg import Float32, String
        self.String, self.Float32 = String, Float32
        rclpy.init()
        self.node = rclpy.create_node("bemo_control_panel")
        self.task_pub = self.node.create_publisher(String, "/delivery_tasks", 10)
        self.speed_pub = self.node.create_publisher(Float32, "/bemo_speed", 10)
        self.node.create_subscription(String, "/bemo_state", self._on_state, 10)
        self.lock = threading.Lock()
        self.proc, self.cfg, self.counter = None, {}, 0
        self.last, self.last_wall = None, 0.0
        self.want_speed, self.speed_sent = 0.35, False
        self.zone_s, self.last_t = 0.0, None
        threading.Thread(target=rclpy.spin, args=(self.node,), daemon=True).start()

    # -------- incoming state
    def _on_state(self, msg):
        try:
            state = json.loads(msg.data)
        except ValueError:
            return
        with self.lock:
            t, pose, active = state.get("t"), state.get("pose"), state.get("active")
            if self.last_t is not None and t is not None and 0 < t - self.last_t < 2.0 and pose and active:
                x, y = pose[0], pose[1]
                auth = active.get("authorization", 1)
                if any(z.contains(x, y) and not has_access(auth, z.required_authorization)
                       for z in RESTRICTED_ZONES):
                    self.zone_s += t - self.last_t
            self.last_t = t
            self.last, self.last_wall = state, time.time()
            resend = not self.speed_sent and abs(state.get("speed", 0) - self.want_speed) > 0.01
            self.speed_sent = True
        if resend:                                  # the speed chosen before Gazebo was up
            self.speed_pub.publish(self.Float32(data=float(self.want_speed)))

    # -------- control
    def start(self, cfg):
        self.stop()
        n = kill_leftovers()                        # a clean slate: no old manager, no old orders
        if n:
            print("stopped %d leftover processes from an earlier run" % n)
        with self.lock:
            self.cfg, self.last, self.counter = dict(cfg), None, 0
            self.want_speed, self.speed_sent = cfg["speed"], False
            self.zone_s, self.last_t = 0.0, None
        cmd = ["ros2", "launch", "robot_workshop", "delivery_scenario.launch.py",
               "scenario:=%s" % cfg["scenario"], "algorithm:=%s" % cfg["algorithm"],
               "controller:=%s" % cfg["controller"], "speed:=%.2f" % cfg["speed"],
               "auto_tasks:=false",                     # BEMO obeys the operator only
               "static_obstacles:=%d" % cfg["obstacles"], "obstacle_seed:=%d" % cfg["seed"]]
        self.proc = subprocess.Popen(cmd, start_new_session=True)

    def stop(self):
        if self.proc and self.proc.poll() is None:
            os.killpg(os.getpgid(self.proc.pid), signal.SIGINT)
            try:
                self.proc.wait(timeout=20)
            except subprocess.TimeoutExpired:
                os.killpg(os.getpgid(self.proc.pid), signal.SIGKILL)
        self.proc = None
        with self.lock:
            self.last = None

    def set_speed(self, v):
        self.want_speed = float(v)
        self.speed_pub.publish(self.Float32(data=float(v)))

    def submit(self, task):
        if self.proc is None or self.proc.poll() is not None:
            return False
        self.counter += 1
        self.task_pub.publish(self.String(data=json.dumps(dict(task, id="%s%d" % (task["id"], self.counter)))))
        return True

    def state(self):
        alive = self.proc is not None and self.proc.poll() is None
        with self.lock:
            last, age = self.last, time.time() - self.last_wall
            if not alive:
                return {"status": "stopped" if last is None else "launch ended"}
            if last is None or age > 3.0:
                return {"status": "starting", "scenario": self.cfg.get("scenario"),
                        "obstacles": self.cfg.get("obstacles"), "seed": self.cfg.get("seed")}
            return dict(last, status="running", scenario=self.cfg.get("scenario"),
                        obstacles=self.cfg.get("obstacles"), seed=self.cfg.get("seed"),
                        restricted_s=round(self.zone_s, 1))


# ------------------------------------------------------------------ HTTP
class Panel:
    def __init__(self):
        self.error = None
        self.backend = None
        if not shutil.which("ros2"):
            self.error = "ros2 not found: run  source /opt/ros/jazzy/setup.bash && source install/setup.bash  and start the panel again"
        else:
            try:
                self.backend = RosBackend()
            except Exception as exc:
                self.error = "could not start the ROS 2 client (%s): source install/setup.bash first" % exc

    def meta(self):
        return {"places": PLACES, "scenarios": PANEL_SCENARIOS, "algorithms": ALGORITHMS,
                "controllers": CONTROLLERS, "speed": [SPEED_MIN, SPEED_MAX], "error": self.error,
                "max_obstacles": MAX_OBSTACLES,
                "restricted": {z.name: z.required_authorization for z in RESTRICTED_ZONES}}

    def handle(self, action, body):
        if action == "nl_order":
            text = str(body.get("text", "") or "").strip()
            if not text:
                return {"ok": False, "tasks": [], "backend": "none", "note": "", "error": "enter a natural-language order"}
            dispatch = bool(body.get("dispatch", False))
            backend = str(body.get("backend", "auto") or "auto").strip().lower()
            preview_n = self.backend.counter if self.backend else 0

            def id_fn():
                nonlocal preview_n
                preview_n += 1
                return "NL%d" % preview_n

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
            if self.backend is None:
                return {
                    "ok": False,
                    "dispatched": False,
                    "sent": 0,
                    "tasks": tasks,
                    "backend": parsed.get("backend", "offline"),
                    "note": parsed.get("note", ""),
                    "error": self.error,
                }
            sent = sum(bool(self.backend.submit(dict(t, id="NL"))) for t in tasks)
            return {
                "ok": sent > 0,
                "dispatched": sent > 0,
                "sent": sent,
                "tasks": tasks,
                "backend": parsed.get("backend", "offline"),
                "note": parsed.get("note", ""),
                "error": None if sent else "start a scenario first",
            }
        if self.backend is None:
            return {"ok": False, "error": self.error}
        if action == "start":
            seed = int(body.get("seed") or 0) or random.randrange(1, 10**6)
            cfg = dict(scenario=body.get("scenario", "static"), algorithm=body.get("algorithm", "astar8"),
                       controller=body.get("controller", "pursuit"),
                       speed=max(SPEED_MIN, min(SPEED_MAX, float(body.get("speed", 0.35)))),
                       obstacles=max(0, min(MAX_OBSTACLES, int(body.get("obstacles", 6)))), seed=seed)
            if cfg["scenario"] not in PANEL_SCENARIOS or cfg["algorithm"] not in ALGORITHMS \
                    or cfg["controller"] not in CONTROLLERS:
                return {"ok": False, "error": "bad scenario, algorithm or controller"}
            self.backend.start(cfg)
            return {"ok": True}
        if action == "stop":
            self.backend.stop()
            return {"ok": True}
        if action == "speed":
            self.backend.set_speed(max(SPEED_MIN, min(SPEED_MAX, float(body["speed"]))))
            return {"ok": True}
        if action == "emergency":
            dest = body.get("destination", "Ward")
            if dest not in PLACES:
                return {"ok": False, "error": "unknown place"}
            if body.get("approved") is not True:          # the operator must approve every emergency
                return {"ok": False, "error": "an emergency is only sent after you approve it"}
            ok = self.backend.submit(dict(id="E", destination=dest, priority=5, payload="emergency supplies",
                                          authorization=choose_authorization(body, dest)))
            return {"ok": ok, "error": None if ok else "start a scenario first"}
        if action == "demo":                              # operator-requested: queue the scripted tasks
            sc = self.backend.cfg.get("scenario", "static")
            sent = sum(bool(self.backend.submit(dict(task))) for _, task in SCENARIO_TASKS[sc])
            return {"ok": sent > 0, "sent": sent, "error": None if sent else "start a scenario first"}
        if action in ("task", "go"):
            a, b = body.get("pickup") or None, body.get("destination")      # pickup optional: go to b from here
            if b not in PLACES or (a and a not in PLACES):
                return {"ok": False, "error": "unknown place"}
            ok = self.backend.submit(dict(id="T", pickup=a, destination=b, priority=int(body.get("priority", 1)),
                                          authorization=choose_authorization(body, a, b)))
            return {"ok": ok, "error": None if ok else "start a scenario first"}
        return {"ok": False, "error": "unknown action"}

    def state(self):
        return self.backend.state() if self.backend else {"status": "no ROS", "error": self.error}


def make_handler(panel):
    class Handler(BaseHTTPRequestHandler):
        def log_message(self, *a):
            pass

        def _send(self, code, data, ctype="application/json"):
            if not isinstance(data, bytes):
                data = json.dumps(data).encode()
            self.send_response(code)
            self.send_header("Content-Type", ctype)
            self.send_header("Content-Length", str(len(data)))
            self.send_header("Cache-Control", "no-store")
            self.end_headers()
            self.wfile.write(data)

        def do_GET(self):
            if self.path in ("/", "/index.html"):
                with open(os.path.join(HERE, "panel", "index.html"), "rb") as f:
                    self._send(200, f.read(), "text/html; charset=utf-8")
            elif self.path == "/api/meta":
                self._send(200, panel.meta())
            elif self.path == "/api/state":
                self._send(200, panel.state())
            else:
                self._send(404, {"error": "not found"})

        def do_POST(self):
            ctype = (self.headers.get("Content-Type") or "").split(";", 1)[0].strip().lower()
            if ctype != "application/json":
                self._send(415, {"ok": False, "error": "Content-Type must be application/json"})
                return
            try:
                n = int(self.headers.get("Content-Length", 0) or 0)
            except ValueError:
                self._send(400, {"ok": False, "error": "invalid Content-Length"})
                return
            if n < 0:
                self._send(400, {"ok": False, "error": "invalid Content-Length"})
                return
            if n > MAX_POST_BYTES:
                self._send(413, {"ok": False, "error": "request body too large"})
                return
            try:
                body = json.loads(self.rfile.read(n) or b"{}")
                if not isinstance(body, dict):
                    self._send(400, {"ok": False, "error": "JSON body must be an object"})
                    return
                self._send(200, panel.handle(self.path.rsplit("/", 1)[-1], body))
            except Exception as exc:
                self._send(400, {"ok": False, "error": str(exc)})

    return Handler


def main():
    ap = argparse.ArgumentParser(description=__doc__.split("\n")[0])
    ap.add_argument("--port", type=int, default=8765)
    ap.add_argument("--host", default="127.0.0.1")
    a = ap.parse_args()
    n = kill_leftovers()                              # old Gazebo / delivery manager from a closed session
    if n:
        print("stopped %d leftover processes from an earlier run (old orders are gone)" % n)
    panel = Panel()
    srv = ThreadingHTTPServer((a.host, a.port), make_handler(panel))
    print("BEMO control panel: http://%s:%d" % (a.host, a.port))
    if panel.error:
        print("WARNING: " + panel.error)
    signal.signal(signal.SIGTERM, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))   # closing the terminal
    if hasattr(signal, "SIGHUP"):
        signal.signal(signal.SIGHUP, lambda *_: (_ for _ in ()).throw(KeyboardInterrupt()))
    try:
        srv.serve_forever()
    except KeyboardInterrupt:
        pass
    finally:
        if panel.backend:
            panel.backend.stop()
        kill_leftovers()


if __name__ == "__main__":
    main()
