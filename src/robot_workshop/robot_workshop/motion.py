"""
The robot, and how it moves. Shared by every controller in this folder.

Nothing here talks to ROS or to Gazebo. That is deliberate: a controller you can
only test by launching a simulator is a controller you will test three times and
then stop testing. These forty lines let you run a thousand control loops in a
second, on any machine, and see the trajectory as a picture.

The constants match the BEMO robot, declared in
`bemo_control/urdf/bemo.urdf.xacro` and `bemo_control/config/bemo_controllers.yaml`.
Change one here and you have a robot that does not exist, so the tests check
them.
"""

from __future__ import annotations

import math
from dataclasses import dataclass

import numpy as np


@dataclass(frozen=True)
class RobotSpec:
    """Physical parameters of the BEMO differential drive robot.

    These constants match `bemo_control/urdf/bemo.urdf.xacro` and
    `bemo_control/config/bemo_controllers.yaml`. The planner, the controller,
    the Nav2 costmap footprint and the reinforcement learning environment all
    assume the same numbers, and a mismatch between any two of them produces a
    robot that plans for one body and drives another.
    """

    wheel_radius: float = 0.110          # m
    wheel_separation: float = 0.530      # m
    footprint_radius: float = 0.310      # m, circumscribed
    max_linear_velocity: float = 1.10    # m/s
    min_linear_velocity: float = -0.30   # m/s, limited reverse
    max_angular_velocity: float = 1.80   # rad/s
    control_period: float = 0.05         # s, a 20 Hz command loop


ROBOT = RobotSpec()


@dataclass
class Pose:
    """Where the robot is, in the world frame. Angles in radians."""

    x: float = 0.0
    y: float = 0.0
    theta: float = 0.0


def wrap_angle(a: float) -> float:
    """Fold an angle into (-pi, pi].

    Use this on every angular difference you ever compute. Without it, a robot
    facing 179 degrees asked to face -179 degrees believes it must turn 358
    degrees the long way round. It is the single most common bug in heading
    control and it is invisible until the robot spins on the spot.
    """
    return math.atan2(math.sin(a), math.cos(a))


def step(pose: Pose, v: float, w: float, dt: float = ROBOT.control_period) -> Pose:
    """Advance the unicycle model by one control period.

    A differential drive robot commanded with a forward speed v and a turn rate
    w moves as if it were a unicycle:

        x'     = x     + v cos(theta) dt
        y'     = y     + v sin(theta) dt
        theta' = theta + w dt

    This is the exact model Gazebo's diff_drive_controller integrates, minus
    wheel slip, motor dynamics and the noise of a real floor. A controller that
    cannot drive this cleanly will not drive the real one, so it is a fair place
    to fail fast.

    The commands are clamped to what the robot can actually do. Leaving that out
    lets a controller look excellent in simulation by asking for 6 rad/s, and
    then behave nothing like it on a robot limited to 1.8.
    """
    v = float(np.clip(v, ROBOT.min_linear_velocity, ROBOT.max_linear_velocity))
    w = float(np.clip(w, -ROBOT.max_angular_velocity, ROBOT.max_angular_velocity))
    return Pose(
        x=pose.x + v * math.cos(pose.theta) * dt,
        y=pose.y + v * math.sin(pose.theta) * dt,
        theta=wrap_angle(pose.theta + w * dt),
    )


ACCEL_UP, ACCEL_DOWN, ANG_ACCEL = 0.7, 2.0, 3.5   # m/s^2 gentle start, firm stop, rad/s^2


def slew(v0: float, w0: float, v: float, w: float, dt: float) -> tuple[float, float]:
    """Move the sent command (v0, w0) towards the request (v, w) at most one acceleration step.

    The live node publishes through this, so the RL env and the offline simulator use it too:
    otherwise a policy is trained on a robot that reacts faster than the real one.
    A full stop (0, 0) is never smoothed.
    """
    if v == 0.0 and w == 0.0:
        return 0.0, 0.0
    up = (ACCEL_UP if abs(v) > abs(v0) else ACCEL_DOWN) * dt
    dw = ANG_ACCEL * dt
    return v0 + max(-up, min(up, v - v0)), w0 + max(-dw, min(dw, w - w0))
