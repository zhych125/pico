from __future__ import annotations

import os
import unittest
import importlib
from pathlib import Path


class WorkspaceJailTests(unittest.TestCase):
    def test_workspace_rejects_parent_escape(self) -> None:
        tmp_path = Path("tests/tmp_workspace_jail").resolve()
        tmp_path.mkdir(parents=True, exist_ok=True)
        os.environ["PICO_WORKSPACE_ROOT"] = str(tmp_path)

        from pico.core import tools
        importlib.reload(tools)

        tools.write_file("allowed.txt", "ok")
        self.assertEqual((tmp_path / "allowed.txt").read_text(encoding="utf-8"), "ok")

        # Ensure the jail raises on ../ escape attempts.
        with self.assertRaises(tools.ToolRejectedError):
            tools.read_file("../secret.txt")


if __name__ == "__main__":
    unittest.main()
