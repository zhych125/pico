"""Event helpers for deterministic runtime traces."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import UTC, datetime
from typing import Any


@dataclass(frozen=True)
class EventRecord:
    event_type: str
    data: dict[str, Any]

    def to_dict(self) -> dict[str, Any]:
        payload = {"event_type": self.event_type, **self.data}
        return payload


def utc_now_iso() -> str:
    return datetime.now(UTC).isoformat()


def make_event(event_type: str, **data: Any) -> dict[str, Any]:
    return EventRecord(event_type=event_type, data={"ts": utc_now_iso(), **data}).to_dict()
