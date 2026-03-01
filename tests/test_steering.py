from __future__ import annotations

import unittest

from pico.steering import MessageQueue


class SteeringQueueTests(unittest.TestCase):
    def test_steering_interrupt_and_abort_restore_snapshot(self) -> None:
        queue = MessageQueue(mode="one_at_a_time")
        queue.enqueue("steering", "interrupt-now")
        queue.enqueue("follow_up", "after-run")

        before_snapshot = queue.snapshot()
        self.assertEqual(before_snapshot[0]["message_type"], "steering")
        self.assertEqual(before_snapshot[1]["message_type"], "follow_up")

        interrupt_delivery = queue.deliver(run_completed=False, at_tool_boundary=True)
        self.assertEqual(len(interrupt_delivery), 1)
        self.assertEqual(interrupt_delivery[0].message_type, "steering")

        # Abort should restore inflight message before remaining queue.
        queue.abort_restore(interrupt_delivery)
        restored = queue.snapshot()
        self.assertEqual(restored[0]["message_type"], "steering")

        delivered_after_run = queue.deliver(run_completed=True, at_tool_boundary=True)
        self.assertEqual(delivered_after_run[0].message_type, "steering")

        after_snapshot = queue.snapshot()
        self.assertEqual(after_snapshot[0]["message_type"], "follow_up")


if __name__ == "__main__":
    unittest.main()
