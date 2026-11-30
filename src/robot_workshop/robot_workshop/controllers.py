"""Local path-tracking controllers for BEMO: heading PID and regulated Pure Pursuit."""

from __future__ import annotations

import math
from dataclasses import dataclass, field

import numpy as np

try:
    from .motion import ROBOT, Pose, wrap_angle
except ImportError:  # Standalone exercise.
    from motion import ROBOT, Pose, wrap_angle


@dataclass
class PID:
    """A proportional, integral, derivative controller for a scalar error.

        output = kp * e + ki * integral(e) + kd * de/dt

    kp reacts to how wrong you are. ki removes error that refuses to go away on
    its own. kd damps, by reacting to how fast the error is changing.
    """

    kp: float
    ki: float = 0.0
    kd: float = 0.0
    dt: float = ROBOT.control_period
    integral_limit: float = 1.0
    output_limit: float = ROBOT.max_angular_velocity
    wrap: bool = True

    _integral: float = field(default=0.0, init=False)
    _previous: float | None = field(default=None, init=False)

    def reset(self) -> None:
        self._integral = 0.0
        self._previous = None

    def __call__(self, error: float) -> float:
        if self.wrap:
            error = wrap_angle(error)

        self._integral += error * self.dt
        self._integral = max(-self.integral_limit,
                             min(self.integral_limit, self._integral))

        if self._previous is None:
            difference = 0.0
        else:
            difference = error - self._previous
            if self.wrap:
                difference = wrap_angle(difference)
        derivative = difference / self.dt
        self._previous = error

        output = self.kp * error + self.ki * self._integral + self.kd * derivative
        return float(max(-self.output_limit, min(self.output_limit, output)))


def make_heading_controller(kp: float = 2.5, ki: float = 0.0, kd: float = 0.15,
                            speed: float = 0.35, slow_on_turn: bool = True):
    """Drive towards a fixed point using PID on the heading error only."""
    pid = PID(kp=kp, ki=ki, kd=kd)

    def controller(pose: Pose, target: tuple[float, float]):
        desired = math.atan2(target[1] - pose.y, target[0] - pose.x)
        error = wrap_angle(desired - pose.theta)
        w = pid(error)

        v = speed
        if slow_on_turn:
            v = speed * max(0.1, 1.0 - abs(error) / (math.pi / 2))
        return v, w

    controller.pid = pid
    return controller


def _to_robot_frame(pose: Pose, point: np.ndarray) -> tuple[float, float]:
    """Express a world point in the robot's frame. Forward +x, left +y."""
    dx = point[0] - pose.x
    dy = point[1] - pose.y
    c, s = math.cos(-pose.theta), math.sin(-pose.theta)
    return dx * c - dy * s, dx * s + dy * c


def find_lookahead(path: np.ndarray, pose: Pose, lookahead: float,
                   start_index: int = 0) -> tuple[np.ndarray, int]:
    """The first point on the path at least `lookahead` metres ahead."""
    if len(path) == 0:
        raise ValueError("empty path")
    for i in range(start_index, len(path)):
        if math.hypot(path[i][0] - pose.x, path[i][1] - pose.y) >= lookahead:
            return path[i], i
    return path[-1], len(path) - 1


def make_pure_pursuit(lookahead: float = 0.45, speed: float = 0.35,
                      regulate: bool = True, min_speed: float = 0.08,
                      turn_gain: float = 1.5):
    """Steer along the arc that reaches a point ahead on the path.

    With the lookahead point expressed in the robot's frame at (x, y), and L the
    distance to it:

        curvature = 2 * y / L^2
        w         = v * curvature
    """

    def controller(pose: Pose, path: np.ndarray, index: int = 0):
        target, index = find_lookahead(path, pose, lookahead, index)
        x, y = _to_robot_frame(pose, target)

        if x <= 0.0:
            return 0.0, math.copysign(ROBOT.max_angular_velocity * 0.6, y or 1.0), index

        curvature = 2.0 * y / (x * x + y * y)
        v = speed
        if regulate:
            v = max(min_speed, speed / (1.0 + turn_gain * abs(curvature)))
        w = v * curvature
        return v, w, index

    return controller


def cross_track_error(path: np.ndarray, trajectory) -> np.ndarray:
    """Distance from each pose to the nearest point ON the path."""
    if len(path) == 0 or len(trajectory) == 0:
        return np.zeros(0)
    points = np.array([[p.x, p.y] for p in trajectory])
    if len(path) == 1:
        return np.linalg.norm(points - path[0], axis=1)

    a = path[:-1]
    b = path[1:]
    ab = b - a
    ab_len2 = np.einsum("ij,ij->i", ab, ab)
    ab_len2 = np.where(ab_len2 == 0.0, 1e-12, ab_len2)

    ap = points[:, None, :] - a[None, :, :]
    t = np.einsum("nsi,si->ns", ap, ab) / ab_len2
    t = np.clip(t, 0.0, 1.0)
    closest = a[None, :, :] + t[:, :, None] * ab[None, :, :]
    return np.linalg.norm(points[:, None, :] - closest, axis=2).min(axis=1)
