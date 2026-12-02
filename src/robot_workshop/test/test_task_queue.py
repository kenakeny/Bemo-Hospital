import unittest

from robot_workshop.task_queue import (DeliveryTask, PriorityTaskQueue,
                                       should_preempt)


class TestPriorityTaskQueue(unittest.TestCase):
    def task(self, name, priority):
        return DeliveryTask(name, "Ward", priority)

    def test_larger_number_runs_first(self):
        queue = PriorityTaskQueue()
        queue.push(self.task("routine", 2))
        queue.push(self.task("emergency", 10))
        self.assertEqual(queue.pop().task_id, "emergency")

    def test_equal_priorities_are_fifo(self):
        queue = PriorityTaskQueue()
        queue.push(self.task("first", 4))
        queue.push(self.task("second", 4))
        self.assertEqual([queue.pop().task_id, queue.pop().task_id], ["first", "second"])

    def test_interrupted_task_resumes_before_same_priority_tasks(self):
        queue = PriorityTaskQueue()
        queue.push(self.task("waiting", 1))
        queue.push(self.task("interrupted", 1), front=True)
        queue.push(self.task("urgent", 5))
        self.assertEqual([queue.pop().task_id for _ in range(3)], ["urgent", "interrupted", "waiting"])

    def test_preemption_requires_strictly_higher_priority(self):
        active = self.task("active", 5)
        self.assertTrue(should_preempt(active, self.task("urgent", 6)))
        self.assertFalse(should_preempt(active, self.task("equal", 5)))
        self.assertFalse(should_preempt(active, self.task("routine", 1)))

    def test_snapshot_uses_execution_order_without_removing_tasks(self):
        queue = PriorityTaskQueue()
        queue.push(self.task("low", 1))
        queue.push(self.task("high", 9))
        self.assertEqual([task.task_id for task in queue.snapshot()], ["high", "low"])
        self.assertEqual(len(queue), 2)

    def test_pickup_task_starts_at_pickup(self):
        task = DeliveryTask.from_dict({
            "id": "meds", "priority": 3, "pickup": "Pharmacy",
            "destination": "Ward", "payload": "medication",
        })
        self.assertEqual(task.stage, "pickup")
        self.assertEqual(task.target, "Pharmacy")
        task.stage = "delivery"
        self.assertEqual(task.target, "Ward")

    def test_authorization_defaults_to_normal_access(self):
        task = DeliveryTask.from_dict({
            "id": "routine", "priority": 2, "destination": "Ward",
        })
        self.assertEqual(task.authorization, 1)

    def test_authorization_zero_is_valid_but_negative_is_rejected(self):
        unrestricted = DeliveryTask.from_dict({
            "id": "override", "priority": 2, "destination": "ICU",
            "authorization": 0,
        })
        self.assertEqual(unrestricted.authorization, 0)
        with self.assertRaises(ValueError):
            DeliveryTask.from_dict({
                "id": "bad-auth", "priority": 2, "destination": "Ward",
                "authorization": -1,
            })

    def test_missing_fields_are_rejected(self):
        with self.assertRaises(ValueError):
            DeliveryTask.from_dict({"id": "bad", "priority": 1})


if __name__ == "__main__":
    unittest.main()
