"""Deterministic agent loop that emits traceable events."""

from __future__ import annotations

from pathlib import Path
from typing import Any

from .events import make_event
from .session_log import append_event
from .tools import run_command


class AgentLoop:
    """Execute a scripted runtime loop for deterministic tests."""

    def __init__(self, trace_path: str | Path | None = None) -> None:
        self.trace_path = Path(trace_path) if trace_path else None

    def _emit(self, events: list[dict[str, Any]], event_type: str, **data: Any) -> dict[str, Any]:
        event = make_event(event_type, **data)
        events.append(event)
        if self.trace_path is not None:
            append_event(self.trace_path, event)
        return event

    def run(self, prompt: str, script: list[dict[str, Any]] | None = None) -> list[dict[str, Any]]:
        """Run one deterministic cycle using optional scripted tool steps."""
        events: list[dict[str, Any]] = []
        steps = script or []

        self._emit(events, "run.start", prompt=prompt)
        self._emit(events, "llm.request", prompt=prompt, script=steps)
        self._emit(events, "llm.response", content="script accepted", planned_tools=len(steps))

        for index, step in enumerate(steps, start=1):
            span_id = f"span-{index:04d}"
            command = step.get("command", "")
            self._emit(events, "tool.start", span_id=span_id, tool_name="run_command", command=command)
            try:
                proc = run_command(command)
                if proc.returncode == 0:
                    self._emit(
                        events,
                        "tool.end",
                        span_id=span_id,
                        returncode=proc.returncode,
                        stdout=proc.stdout.strip(),
                    )
                else:
                    self._emit(
                        events,
                        "tool.error",
                        span_id=span_id,
                        returncode=proc.returncode,
                        stderr=proc.stderr.strip(),
                    )
            except Exception as exc:  # pragma: no cover - defensive branch
                self._emit(events, "tool.error", span_id=span_id, error=str(exc))

        self._emit(events, "run.end", status="completed", event_count=len(events) + 1)
        return events
