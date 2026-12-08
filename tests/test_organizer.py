import os
import tempfile
import unittest
from pathlib import Path

from file_organizer import epoch, organize_directory, rollback


class TestOrganizerEndToEnd(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.src = self.root / "inbox"
        self.src.mkdir()
        self.target = self.root / "archive"
        self.journal = self.root / "journal.json"

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, name, content, mtime):
        path = self.src / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        os.utime(path, (mtime, mtime))
        return path

    def test_full_flow_with_rename_and_duplicates(self):
        self.add("季度报告.pdf", b"report-body", epoch(2026, 3, 9))
        self.add("预算表.xlsx", b"sheet-body", epoch(2026, 3, 10))
        self.add("照片.png", b"image-body", epoch(2025, 12, 1))
        self.add("报告副本.pdf", b"report-body", epoch(2026, 3, 11))
        self.add("misc.xyz", b"?", epoch(2024, 6, 15))

        result = organize_directory(
            self.src,
            self.target,
            structure="category_year",
            rename_template="{date}_{category}_{seq}_{name}.{ext}",
            journal_path=self.journal,
            dry_run=False,
        )

        self.assertEqual(len(result.files), 5)
        categories = {info.name: cat for info, cat in result.classified}
        self.assertEqual(categories["季度报告.pdf"], "文档")
        self.assertEqual(categories["预算表.xlsx"], "表格")
        self.assertEqual(categories["照片.png"], "图片")
        self.assertEqual(categories["misc.xyz"], "其他")

        self.assertEqual(len(result.duplicates), 1)
        self.assertEqual(len(result.duplicates[0].paths), 2)

        archived = sorted(
            str(p.relative_to(self.target))
            for p in self.target.rglob("*")
            if p.is_file()
        )
        self.assertEqual(len(archived), 5)
        self.assertTrue(any(name.startswith("文档/2026/") for name in archived))
        self.assertTrue(any(name.startswith("图片/2025/") for name in archived))
        self.assertTrue(any("20260309" in name for name in archived))

        rollback(self.journal)
        restored = sorted(
            str(p.relative_to(self.src)) for p in self.src.rglob("*") if p.is_file()
        )
        self.assertEqual(
            restored,
            ["misc.xyz", "季度报告.pdf", "报告副本.pdf", "照片.png", "预算表.xlsx"],
        )

    def test_dry_run_plan_matches_real_run_plan(self):
        self.add("a.pdf", b"a", epoch(2026, 1, 1))
        self.add("b.csv", b"b", epoch(2026, 1, 2))
        dry = organize_directory(self.src, self.target, dry_run=True)
        real = organize_directory(
            self.src, self.target, journal_path=self.journal, dry_run=False
        )
        self.assertEqual(
            [(str(a.src), str(a.dst)) for a in dry.plan],
            [(str(a.src), str(a.dst)) for a in real.plan],
        )


if __name__ == "__main__":
    unittest.main()
