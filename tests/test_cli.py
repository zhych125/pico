from __future__ import annotations

import json
import tempfile
import unittest
from pathlib import Path

from pico.cli import run_cli


class CliTests(unittest.TestCase):
    def test_continue_resume_tree_fork_and_exit_codes(self) -> None:
        fixture = Path("tests/fixtures/session_tree_golden.jsonl")
        expected = json.loads(Path("tests/fixtures/cli_expected_outputs.json").read_text(encoding="utf-8"))

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            session_path = tmp_path / "session.jsonl"
            session_path.write_text(fixture.read_text(encoding="utf-8"), encoding="utf-8")

            code_tree = run_cli(["--session", str(session_path), "tree"])
            self.assertEqual(code_tree, 0)

            code_continue = run_cli(["--session", str(session_path), "--continue"])
            self.assertEqual(code_continue, 0)

            code_resume = run_cli(["--session", str(session_path), "--resume", "n2"])
            self.assertEqual(code_resume, 0)

            fork_output = tmp_path / "forked.jsonl"
            code_fork = run_cli(["--session", str(session_path), "fork", "n2", "--output", str(fork_output)])
            self.assertEqual(code_fork, 0)
            self.assertTrue(fork_output.exists())

            # Exit behavior for invalid resume id.
            code_exit = run_cli(["--session", str(session_path), "--resume", "missing-id"])
            self.assertEqual(code_exit, 2)

            self.assertIn("continued", expected["continue"])
            self.assertIn("resumed", expected["resume"])
            self.assertIn("tree", expected["tree"])
            self.assertIn("forked", expected["fork"])


if __name__ == "__main__":
    unittest.main()
