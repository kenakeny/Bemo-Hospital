"""Priority delivery tasks for BEMO, independent of ROS.

Higher numeric priorities run first.  Tasks with the same priority retain
first-in, first-out order.  Keeping this module free of ROS makes the scheduling
and preemption policy easy to test without Gazebo.
"""

from __future__ import annotations

import heapq
import itertools
from dataclasses import dataclass


@dataclass
class DeliveryTask:
    task_id: str
    destination: str
    priority: int
    authorization: int = 1
    pickup: str | None = None
    payload: str = "medical item"
    stage: str = "delivery"
    replans: int = 0
    started: bool = False

    def __post_init__(self):
        self.task_id = str(self.task_id).strip()
        self.destination = str(self.destination).strip()
        self.pickup = str(self.pickup).strip() if self.pickup else None
        self.payload = str(self.payload).strip() or "medical item"
        self.priority = int(self.priority)
        self.authorization = int(self.authorization)
        if not self.task_id:
            raise ValueError("task id must not be empty")
        if not self.destination:
            raise ValueError("destination must not be empty")
        if self.authorization < 0:
            raise ValueError("authorization must be 0 or a positive integer")
        if self.stage not in ("pickup", "delivery"):
            raise ValueError("stage must be 'pickup' or 'delivery'")

    @classmethod
    def from_dict(cls, data):
        required = [name for name in ("id", "destination", "priority") if name not in data]
        if required:
            raise ValueError("missing task fields: " + ", ".join(required))
        pickup = data.get("pickup") or None
        return cls(
            task_id=data["id"],
            pickup=pickup,
            destination=data["destination"],
            priority=data["priority"],
            authorization=data.get("authorization", 1),
            payload=data.get("payload", "medical item"),
            stage="pickup" if pickup else "delivery",
        )

    @property
    def target(self):
        return self.pickup if self.stage == "pickup" else self.destination


class PriorityTaskQueue:
    """A max-priority, FIFO-within-priority heap."""

    def __init__(self):
        self._heap = []
        self._sequence = itertools.count()

    def push(self, task: DeliveryTask, front: bool = False):
        # front=True: an interrupted task goes ahead of tasks of its own priority (it resumes first)
        seq = next(self._sequence)
        heapq.heappush(self._heap, (-task.priority, -seq if front else seq, task))

    def pop(self) -> DeliveryTask | None:
        return heapq.heappop(self._heap)[2] if self._heap else None

    def peek(self) -> DeliveryTask | None:
        return self._heap[0][2] if self._heap else None

    def __len__(self):
        return len(self._heap)

    def snapshot(self):
        """Tasks in the order they would execute, without changing the queue."""
        return [entry[2] for entry in sorted(self._heap)]


def should_preempt(active: DeliveryTask | None, incoming: DeliveryTask) -> bool:
    """Only a strictly higher priority interrupts the active delivery."""
    return active is not None and incoming.priority > active.priority
