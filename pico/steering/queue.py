"""Deterministic queue with steering/follow_up semantics."""

from __future__ import annotations

from dataclasses import dataclass


@dataclass
class QueueMessage:
    message_type: str  # steering | follow_up
    content: str


class MessageQueue:
    def __init__(self, mode: str = "one_at_a_time", timeout_seconds: int = 30, retry_limit: int = 1) -> None:
        if mode not in {"one_at_a_time", "all"}:
            raise ValueError("invalid mode")
        self.mode = mode
        self.timeout_seconds = timeout_seconds
        self.retry_limit = retry_limit
        self._pending: list[QueueMessage] = []

    def enqueue(self, message_type: str, content: str) -> None:
        if message_type not in {"steering", "follow_up"}:
            raise ValueError("unknown message_type")
        self._pending.append(QueueMessage(message_type=message_type, content=content))

    def snapshot(self) -> list[dict[str, str]]:
        return [
            {
                "message_type": item.message_type,
                "content": item.content,
            }
            for item in self._pending
        ]

    def can_interrupt(self, at_tool_boundary: bool) -> bool:
        if not at_tool_boundary:
            return False
        return any(item.message_type == "steering" for item in self._pending)

    def deliver(self, *, run_completed: bool, at_tool_boundary: bool) -> list[QueueMessage]:
        if not self._pending:
            return []

        deliverable: list[QueueMessage] = []
        if self.mode == "all" and run_completed:
            deliverable = list(self._pending)
            self._pending.clear()
            return deliverable

        if self.mode == "one_at_a_time":
            if self.can_interrupt(at_tool_boundary):
                for idx, msg in enumerate(self._pending):
                    if msg.message_type == "steering":
                        deliverable.append(self._pending.pop(idx))
                        return deliverable
            if run_completed:
                deliverable.append(self._pending.pop(0))
                return deliverable
            return []

        # mode == all but run not completed: only allow steering interrupt at tool boundary
        if self.can_interrupt(at_tool_boundary):
            steering = [msg for msg in self._pending if msg.message_type == "steering"]
            self._pending = [msg for msg in self._pending if msg.message_type != "steering"]
            return steering

        return []

    def abort_restore(self, inflight: list[QueueMessage]) -> None:
        # Restore inflight work to the front on abort to retry later.
        self._pending = list(inflight) + self._pending
