from __future__ import annotations

import os
import unittest
import importlib
from pathlib import Path


class ToolTests(unittest.TestCase):
    def test_read_write_apply_patch_and_command(self) -> None:
        tmp_path = Path("tests/tmp_tools").resolve()
        tmp_path.mkdir(parents=True, exist_ok=True)
        os.environ["PICO_WORKSPACE_ROOT"] = str(tmp_path)

        from pico.core import tools
        importlib.reload(tools)

        tools.write_file("note.txt", "hello")
        self.assertEqual(tools.read_file("note.txt"), "hello")

        updated = tools.apply_patch("note.txt", "hello", "hello world")
        self.assertIn("hello world", updated)

        result = tools.run_command("printf 'done'", cwd=".")
        self.assertEqual(result.returncode, 0)
        self.assertEqual(result.stdout, "done")


if __name__ == "__main__":
    unittest.main()
