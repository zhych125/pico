from __future__ import annotations

import unittest
from pathlib import Path

from pico.core.agent_loop import AgentLoop


class AgentLoopTests(unittest.TestCase):
    def test_agent_loop_emits_balanced_tool_pair_events(self) -> None:
        trace_path = Path("tests/tmp_agent_loop/agent.jsonl")
        trace_path.parent.mkdir(parents=True, exist_ok=True)
        loop = AgentLoop(trace_path=trace_path)

        events = loop.run(
            prompt="run scripted steps",
            script=[{"command": "printf 'ok'"}, {"command": "exit 7"}],
        )

        self.assertTrue(any(event["event_type"] == "tool.start" for event in events))
        self.assertTrue(any(event["event_type"] in {"tool.end", "tool.error"} for event in events))

        starts = [event for event in events if event["event_type"] == "tool.start"]
        ends_or_errors = [event for event in events if event["event_type"] in {"tool.end", "tool.error"}]

        # Check balanced pair semantics by span_id.
        self.assertEqual(
            {event["span_id"] for event in starts},
            {event["span_id"] for event in ends_or_errors},
        )


if __name__ == "__main__":
    unittest.main()
