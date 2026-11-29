"""Motion model of the moving people. No ROS in this file, so it can be tested alone.

AI-ASSISTED (Claude): written from the motion rule in the team's
hospital_world_3d.html. Student: read it and be ready to explain it.

The rule (identical to the 3D file):
  * an agent starts at its first waypoint and is advanced `phase` seconds,
  * it walks at constant `speed` along the waypoints,
  * at the last waypoint it turns round (ping-pong: A, B, C, B, A, ...).

Because the path is a fixed polyline, the position at any time t has a closed
form, so we do not need to integrate anything:
  distance walked  s = speed * (phase + t)
  fold it onto the path (out and back): u = s mod 2L, and u -> 2L - u if u > L
  then find which leg u falls on and interpolate.
"""
import math

import yaml

BODY_HEIGHT = 1.7   # metres, same as models/person_*.sdf (origin is the middle of the body)


class Agent:
    def __init__(self, agent_id, kind, speed, phase, waypoints):
        self.id = int(agent_id)
        self.kind = kind
        self.name = f"{kind}_{self.id}"           # Gazebo model name
        self.speed = float(speed)
        self.phase = float(phase)
        self.wp = [(float(x), float(y)) for x, y in waypoints]
        self.cum = [0.0]                          # distance along the path at each waypoint
        for (x0, y0), (x1, y1) in zip(self.wp, self.wp[1:]):
            self.cum.append(self.cum[-1] + math.hypot(x1 - x0, y1 - y0))
        self.length = self.cum[-1]                # one-way path length

    def position(self, t):
        """(x, y) in world metres at time t seconds."""
        s = self.speed * (self.phase + t)
        u = s % (2.0 * self.length)
        if u > self.length:
            u = 2.0 * self.length - u
        k = 1
        while k < len(self.cum) - 1 and self.cum[k] < u:
            k += 1
        f = (u - self.cum[k - 1]) / (self.cum[k] - self.cum[k - 1])
        (x0, y0), (x1, y1) = self.wp[k - 1], self.wp[k]
        return x0 + (x1 - x0) * f, y0 + (y1 - y0) * f

    def velocity_over(self, t, dt):
        """Average velocity (vx, vy) that moves the agent from position(t) to
        position(t + dt). Sending THIS, instead of the instantaneous speed,
        means the agent lands exactly on its schedule at the end of every
        control tick, even when it turns round in the middle of a tick."""
        x0, y0 = self.position(t)
        x1, y1 = self.position(t + dt)
        return (x1 - x0) / dt, (y1 - y0) / dt


def load_config(path):
    with open(path) as f:
        return yaml.safe_load(f)


def build_agents(cfg, scenario, fix_agent4=True):
    """Agents active in `scenario`. If an agent has `wp_fixed` and fix_agent4 is
    true, the fixed waypoints are used (agent 4 otherwise walks through a desk)."""
    if scenario not in cfg["scenarios"]:
        raise ValueError(f"unknown scenario '{scenario}'; choose from {sorted(cfg['scenarios'])}")
    by_id = {a["id"]: a for a in cfg["agents"]}
    agents = []
    for i in cfg["scenarios"][scenario]:
        a = by_id[i]
        wp = a["wp_fixed"] if (fix_agent4 and "wp_fixed" in a) else a["wp"]
        agents.append(Agent(a["id"], a["kind"], a["speed"], a["phase"], wp))
    return agents


def spawn_plan(agents, offset=(0.0, 0.0)):
    """Where to spawn each person: its position at t = 0 (after the phase).
    `offset` shifts everything if the Gazebo world's origin differs from the
    hospital's bottom-left corner."""
    plan = []
    for a in agents:
        x, y = a.position(0.0)
        plan.append({"name": a.name, "kind": a.kind,
                     "x": x + offset[0], "y": y + offset[1],
                     "z": BODY_HEIGHT / 2.0 + 0.01})
    return plan


def bridge_yaml(names):
    """ros_gz_bridge config (same format as arc_gazebo/config/ros_gz_bridge.yaml):
    one ROS -> Gazebo velocity topic per person."""
    blocks = []
    for n in names:
        blocks.append(
            f'- ros_topic_name: "/model/{n}/cmd_vel"\n'
            f'  gz_topic_name: "/model/{n}/cmd_vel"\n'
            f'  ros_type_name: "geometry_msgs/msg/Twist"\n'
            f'  gz_type_name: "gz.msgs.Twist"\n'
            f'  direction: ROS_TO_GZ\n')
    return "\n".join(blocks)
