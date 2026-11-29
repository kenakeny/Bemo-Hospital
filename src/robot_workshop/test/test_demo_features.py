"""Tests for the control-panel features: live speed change and emergency preemption (no ROS)."""
import numpy as np

from robot_workshop.hospital_nav_core import Navigator
from robot_workshop.motion import Pose
from robot_workshop.scenarios import EMERGENCY_DEFAULT, SCENARIO_TASKS
from robot_workshop.task_queue import DeliveryTask, PriorityTaskQueue, should_preempt


def _path():
    return np.array([[x * 0.05, 0.0] for x in range(200)])


def test_set_speed_changes_commanded_speed_pursuit_and_pid():
    for mode in ("pursuit", "pid"):
        nav = Navigator(speed=0.2, controller=mode, stop_distance=0.0)
        nav.set_path(_path())
        v1, _, _ = nav.step(Pose(0.0, 0.0, 0.0))
        nav.set_speed(0.5)
        v2, _, _ = nav.step(Pose(0.0, 0.0, 0.0))
        assert v2 > v1, mode


def test_emergency_preempts_and_routine_task_resumes_at_its_stage():
    q = PriorityTaskQueue()
    routine = DeliveryTask.from_dict(SCENARIO_TASKS["emergency_reroute"][0][1])
    routine.stage, routine.started = "delivery", True          # BEMO already left a, heading to b
    emergency = DeliveryTask.from_dict(dict(EMERGENCY_DEFAULT))
    assert should_preempt(routine, emergency)
    q.push(routine)                                            # what MissionController.submit does
    q.push(emergency)
    first, second = q.pop(), q.pop()
    assert first.task_id == "E1" and second.task_id == "M1"
    assert second.stage == "delivery" and second.target == "Laboratory"
