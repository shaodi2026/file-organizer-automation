import os
import tempfile
import unittest
from pathlib import Path

from file_organizer import build_archive_plan, epoch, scan_directory


class TestArchive(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)
        self.src = self.root / "inbox"
        self.src.mkdir()
        self.base = self.root / "archive"

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, name, mtime, content=b"x"):
        path = self.src / name
        path.write_bytes(content)
        os.utime(path, (mtime, mtime))
        return path

    def items(self):
        from file_organizer import Classifier

        return Classifier().classify_all(scan_directory(self.src))

    def test_year_month_structure(self):
        self.add("a.pdf", epoch(2025, 11, 3))
        (action,) = build_archive_plan(self.items(), self.base, structure="year_month")
        self.assertEqual(action.dst, self.base / "2025" / "11" / "a.pdf")

    def test_category_year_structure(self):
        self.add("a.pdf", epoch(2025, 11, 3))
        (action,) = build_archive_plan(
            self.items(), self.base, structure="category_year"
        )
        self.assertEqual(action.dst, self.base / "文档" / "2025" / "a.pdf")
        self.assertEqual(action.category, "文档")

    def test_category_only_structure(self):
        self.add("pic.png", epoch(2024, 1, 1))
        (action,) = build_archive_plan(self.items(), self.base, structure="category")
        self.assertEqual(action.dst, self.base / "图片" / "pic.png")

    def test_year_month_category_structure(self):
        self.add("sheet.xlsx", epoch(2026, 2, 28))
        (action,) = build_archive_plan(
            self.items(), self.base, structure="year_month_category"
        )
        self.assertEqual(
            action.dst, self.base / "2026" / "02" / "表格" / "sheet.xlsx"
        )

    def test_renamed_names_applied(self):
        path = self.add("a.pdf", epoch(2025, 5, 1))
        (action,) = build_archive_plan(
            self.items(),
            self.base,
            structure="category_year",
            renamed_names={path: "20250501_文档_001_a.pdf"},
        )
        self.assertEqual(action.dst.name, "20250501_文档_001_a.pdf")

    def test_collision_gets_suffix(self):
        self.add("a.pdf", epoch(2025, 5, 1))
        other = self.src / "sub"
        other.mkdir()
        dup = other / "a.pdf"
        dup.write_bytes(b"y")
        os.utime(dup, (epoch(2025, 5, 1), epoch(2025, 5, 1)))
        actions = build_archive_plan(self.items(), self.base, structure="category")
        names = sorted(a.dst.name for a in actions)
        self.assertEqual(names, ["a.pdf", "a_1.pdf"])

    def test_unknown_structure_raises(self):
        self.add("a.pdf", epoch(2025, 5, 1))
        with self.assertRaises(ValueError):
            build_archive_plan(self.items(), self.base, structure="bogus")


if __name__ == "__main__":
    unittest.main()
