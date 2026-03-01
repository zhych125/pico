from __future__ import annotations

import tempfile
import unittest
from pathlib import Path

from pico.session import SessionTree, load_records


class SessionTreeTests(unittest.TestCase):
    def test_lineage_branch_resume_and_fork_with_labels(self) -> None:
        fixture = Path("tests/fixtures/session_tree_golden.jsonl")
        records, errors = load_records(fixture)
        self.assertEqual(errors, [])
        self.assertTrue(any(record.parent_id for record in records))
        self.assertTrue(any(record.label and "bookmark" in record.label for record in records))

        with tempfile.TemporaryDirectory() as tmp:
            tmp_path = Path(tmp)
            session_path = tmp_path / "session.jsonl"
            session_path.write_text(fixture.read_text(encoding="utf-8"), encoding="utf-8")

            tree = SessionTree(session_path)
            lineage = tree.lineage("n2")
            self.assertEqual([node.id for node in lineage], ["n1", "n2"])

            branch_heads = tree.branch_heads()
            self.assertEqual(set(branch_heads), {"n2", "n3"})

            resumed = tree.resume("n3")
            self.assertEqual(resumed.id, "n3")

            fork_path = tmp_path / "forked.jsonl"
            tree.fork("n2", fork_path)
            forked_records, _ = load_records(fork_path)
            self.assertEqual([node.id for node in forked_records], ["n1", "n2"])


if __name__ == "__main__":
    unittest.main()
