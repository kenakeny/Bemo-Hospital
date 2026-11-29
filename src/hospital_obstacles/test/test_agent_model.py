"""Offline tests for the motion model (no ROS, no Gazebo needed).

AI-ASSISTED (Claude). Run from the package folder:
    python3 -m unittest discover -s test -v
"""
import math
import os
import unittest

from hospital_obstacles.agent_model import (Agent, bridge_yaml, build_agents,
                                            load_config, spawn_plan)

CFG = os.path.join(os.path.dirname(__file__), "..", "config", "agents_24x14.yaml")


def stepwise_reference(agent, t_end, dt=0.001):
    """Slow, obviously-correct reference: walk the path in tiny steps and bounce
    at the ends. Used to check the closed form."""
    legs = list(zip(agent.wp, agent.wp[1:]))
    leg, direction = 0, +1
    x, y = agent.wp[0]
    remaining = agent.speed * agent.phase          # advance by the phase first
    total = agent.phase + t_end
    steps = int(round(total / dt))
    step = agent.speed * dt
    for _ in range(steps):
        todo = step
        while todo > 1e-12:
            (ax, ay), (bx, by) = legs[leg]
            tx, ty = (bx, by) if direction > 0 else (ax, ay)
            d = math.hypot(tx - x, ty - y)
            if d > todo:
                x += (tx - x) / d * todo
                y += (ty - y) / d * todo
                todo = 0
            else:
                x, y = tx, ty
                todo -= d
                if direction > 0 and leg == len(legs) - 1:
                    direction = -1
                elif direction < 0 and leg == 0:
                    direction = +1
                else:
                    leg += direction
    return x, y


class TestAgentModel(unittest.TestCase):
    def setUp(self):
        self.cfg = load_config(CFG)

    def test_closed_form_matches_stepwise(self):
        for agent in build_agents(self.cfg, "high_traffic"):
            for t in (0.0, 5.0, 17.3, 41.0, 90.0):
                x, y = agent.position(t)
                rx, ry = stepwise_reference(agent, t)
                self.assertAlmostEqual(x, rx, delta=0.02, msg=f"{agent.name} x at t={t}")
                self.assertAlmostEqual(y, ry, delta=0.02, msg=f"{agent.name} y at t={t}")

    def test_ping_pong_is_periodic(self):
        for agent in build_agents(self.cfg, "high_traffic"):
            period = 2.0 * agent.length / agent.speed
            for t in (0.0, 3.3, 12.0):
                a, b = agent.position(t), agent.position(t + period)
                self.assertAlmostEqual(a[0], b[0], places=6)
                self.assertAlmostEqual(a[1], b[1], places=6)

    def test_speed_never_exceeds_config(self):
        for agent in build_agents(self.cfg, "high_traffic"):
            prev = agent.position(0.0)
            for i in range(1, 4000):
                cur = agent.position(i * 0.05)
                self.assertLessEqual(math.hypot(cur[0] - prev[0], cur[1] - prev[1]),
                                     agent.speed * 0.05 + 1e-9)
                prev = cur

    def test_displacement_velocity_has_no_drift(self):
        """Dead-reckon with the averaged velocity over 20 Hz ticks for 5 minutes.
        The end error must be tiny, even though every agent turns round many times."""
        dt = 0.05
        for agent in build_agents(self.cfg, "high_traffic"):
            x, y = agent.position(0.0)
            for i in range(int(300 / dt)):
                vx, vy = agent.velocity_over(i * dt, dt)
                x += vx * dt
                y += vy * dt
            ex, ey = agent.position(300.0)
            self.assertLess(math.hypot(x - ex, y - ey), 1e-6, agent.name)

    def test_start_is_position_after_phase(self):
        a = Agent(1, "staff", 1.0, 3.0, [(0, 0), (10, 0)])
        self.assertEqual(a.position(0.0), (3.0, 0.0))
        self.assertEqual(a.position(7.0), (10.0, 0.0))
        self.assertAlmostEqual(a.position(8.0)[0], 9.0)      # turned round

    def test_scenarios_and_unknown(self):
        self.assertEqual(build_agents(self.cfg, "static"), [])
        self.assertEqual([a.id for a in build_agents(self.cfg, "dynamic")], list(range(1, 14)))
        self.assertEqual(len(build_agents(self.cfg, "high_traffic")), 4)
        with self.assertRaises(ValueError):
            build_agents(self.cfg, "nope")

    def test_agent4_fix_toggle(self):
        fixed = {a.id: a for a in build_agents(self.cfg, "high_traffic", True)}[4]
        orig = {a.id: a for a in build_agents(self.cfg, "high_traffic", False)}[4]
        # compact world: agent 4's route is already clear of the desk, so both match
        self.assertEqual(fixed.wp[-1], (5.0, 10.3))
        self.assertEqual(orig.wp[-1], (5.0, 10.3))

    def test_spawn_plan_and_offset(self):
        agents = build_agents(self.cfg, "dynamic")
        p0 = spawn_plan(agents)
        p1 = spawn_plan(agents, offset=(-20.0, -12.0))
        self.assertEqual([p["name"] for p in p0], ["staff_1", "patient_2", "visitor_3", "staff_4", "staff_5", "visitor_6", "patient_7", "staff_8", "visitor_9", "staff_10", "patient_11", "staff_12", "visitor_13"])
        for a, b in zip(p0, p1):
            self.assertAlmostEqual(b["x"], a["x"] - 20.0)
            self.assertAlmostEqual(b["y"], a["y"] - 12.0)

    def test_everyone_stays_inside_24x14(self):
        for agent in build_agents(self.cfg, "high_traffic"):
            for i in range(0, 4000):
                x, y = agent.position(i * 0.1)
                self.assertTrue(0 < x < 24 and 0 < y < 14, f"{agent.name} left the map")

    def test_bridge_yaml_parses(self):
        import yaml
        entries = yaml.safe_load(bridge_yaml(["staff_1", "visitor_3"]))
        self.assertEqual(len(entries), 2)
        self.assertEqual(entries[0]["gz_topic_name"], "/model/staff_1/cmd_vel")
        self.assertEqual(entries[0]["direction"], "ROS_TO_GZ")


if __name__ == "__main__":
    unittest.main()
