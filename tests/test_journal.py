import json
import tempfile
import unittest
from pathlib import Path

from file_organizer import (
    PlannedAction,
    execute_actions,
    organize_directory,
    read_journal,
    rollback,
)


class TestJournal(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.src = self.root / "inbox"
        self.src.mkdir()
        self.target = self.root / "archive"
        self.journal = self.root / "journal.json"

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, name, content=b"data"):
        path = self.src / name
        path.write_bytes(content)
        return path

    def test_dry_run_moves_nothing_and_writes_no_journal(self):
        original = self.add("a.pdf")
        result = organize_directory(
            self.src, self.target, journal_path=self.journal, dry_run=True
        )
        self.assertTrue(result.execution.dry_run)
        self.assertTrue(original.exists())
        self.assertFalse(self.journal.exists())
        self.assertEqual(len(result.plan), 1)

    def test_execute_moves_and_writes_journal(self):
        self.add("a.pdf", b"pdf-bytes")
        self.add("b.png", b"png-bytes")
        result = organize_directory(
            self.src, self.target, journal_path=self.journal, dry_run=False
        )
        self.assertFalse(result.execution.dry_run)
        self.assertEqual(len(result.execution.actions), 2)
        moved = sorted(p.name for p in self.target.rglob("*") if p.is_file())
        self.assertEqual(moved, ["a.pdf", "b.png"])
        payload = json.loads(self.journal.read_text(encoding="utf-8"))
        self.assertEqual(payload["status"], "executed")
        self.assertEqual(len(payload["operations"]), 2)
        status, actions = read_journal(self.journal)
        self.assertEqual(status, "executed")
        self.assertEqual(len(actions), 2)

    def test_rollback_restores_original_layout_and_content(self):
        self.add("a.pdf", b"pdf-bytes")
        self.add("sub_note.txt", b"note")
        organize_directory(
            self.src, self.target, journal_path=self.journal, dry_run=False
        )
        self.assertFalse((self.src / "a.pdf").exists())
        restored = rollback(self.journal)
        self.assertEqual(len(restored), 2)
        self.assertEqual((self.src / "a.pdf").read_bytes(), b"pdf-bytes")
        self.assertEqual((self.src / "sub_note.txt").read_bytes(), b"note")
        self.assertEqual(
            [p for p in self.target.rglob("*") if p.is_file()], []
        )
        status, _ = read_journal(self.journal)
        self.assertEqual(status, "rolled_back")

    def test_second_rollback_is_noop(self):
        self.add("a.pdf")
        organize_directory(
            self.src, self.target, journal_path=self.journal, dry_run=False
        )
        rollback(self.journal)
        self.assertEqual(rollback(self.journal), [])

    def test_rollback_restores_renamed_files(self):
        self.add("report.pdf", b"r")
        organize_directory(
            self.src,
            self.target,
            rename_template="{seq}_{name}.{ext}",
            journal_path=self.journal,
            dry_run=False,
        )
        renamed = [p for p in self.target.rglob("*") if p.is_file()]
        self.assertEqual([p.name for p in renamed], ["001_report.pdf"])
        rollback(self.journal)
        self.assertEqual((self.src / "report.pdf").read_bytes(), b"r")

    def test_execute_refuses_to_overwrite_existing_destination(self):
        src = self.add("a.pdf")
        dst = self.target / "a.pdf"
        dst.parent.mkdir(parents=True)
        dst.write_bytes(b"occupied")
        with self.assertRaises(FileExistsError):
            execute_actions(
                [PlannedAction(src=src, dst=dst)], dry_run=False
            )
        self.assertEqual(dst.read_bytes(), b"occupied")
        self.assertTrue(src.exists())

    def test_partial_failure_still_writes_journal_for_rollback(self):
        first = self.add("a.pdf", b"first")
        missing = self.src / "ghost.pdf"
        actions = [
            PlannedAction(src=first, dst=self.target / "a.pdf"),
            PlannedAction(src=missing, dst=self.target / "ghost.pdf"),
        ]
        with self.assertRaises(FileNotFoundError):
            execute_actions(actions, journal_path=self.journal, dry_run=False)
        self.assertTrue((self.target / "a.pdf").exists())
        rollback(self.journal)
        self.assertEqual((self.src / "a.pdf").read_bytes(), b"first")

    def test_noop_action_skipped(self):
        path = self.add("a.pdf")
        result = execute_actions(
            [PlannedAction(src=path, dst=path)], dry_run=False
        )
        self.assertEqual(result.actions, ())
        self.assertTrue(path.exists())


if __name__ == "__main__":
    unittest.main()
