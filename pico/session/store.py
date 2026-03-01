"""JSONL session store with tolerant parsing for invalid/corrupt lines."""

from __future__ import annotations

import json
from dataclasses import asdict, dataclass
from datetime import UTC, datetime
from pathlib import Path


@dataclass(frozen=True)
class SessionRecord:
    id: str
    parent_id: str | None
    role: str
    content: str
    timestamp: str
    label: str | None = None

    @staticmethod
    def new(
        *,
        id: str,
        parent_id: str | None,
        role: str,
        content: str,
        label: str | None = None,
    ) -> "SessionRecord":
        return SessionRecord(
            id=id,
            parent_id=parent_id,
            role=role,
            content=content,
            timestamp=datetime.now(UTC).isoformat(),
            label=label,
        )


def append_record(path: Path, record: SessionRecord) -> None:
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("a", encoding="utf-8") as handle:
        handle.write(json.dumps(asdict(record), ensure_ascii=False) + "\n")


def _parse_line(raw: str, line_no: int) -> tuple[SessionRecord | None, str | None]:
    try:
        payload = json.loads(raw)
    except json.JSONDecodeError as exc:
        return None, f"corrupt jsonl line {line_no}: {exc}"

    required = ["id", "parent_id", "role", "content", "timestamp"]
    missing = [key for key in required if key not in payload]
    if missing:
        return None, f"invalid record line {line_no}: missing {','.join(missing)}"

    return (
        SessionRecord(
            id=str(payload["id"]),
            parent_id=None if payload["parent_id"] is None else str(payload["parent_id"]),
            role=str(payload["role"]),
            content=str(payload["content"]),
            timestamp=str(payload["timestamp"]),
            label=None if payload.get("label") is None else str(payload.get("label")),
        ),
        None,
    )


def load_records(path: Path, *, ignore_invalid: bool = True) -> tuple[list[SessionRecord], list[str]]:
    records: list[SessionRecord] = []
    errors: list[str] = []
    if not path.exists():
        return records, errors

    with path.open("r", encoding="utf-8") as handle:
        for line_no, raw in enumerate(handle, start=1):
            raw = raw.strip()
            if not raw:
                continue
            record, error = _parse_line(raw, line_no)
            if error is not None:
                if not ignore_invalid:
                    raise ValueError(error)
                errors.append(error)
                continue
            records.append(record)

    return records, errors
