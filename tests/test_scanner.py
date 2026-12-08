import tempfile
import unittest
from pathlib import Path

from file_organizer import scan_directory


class TestScanner(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, rel, content=b"x"):
        path = self.root / rel
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return path

    def test_recursive_scan_sorted(self):
        self.add("b.txt")
        self.add("sub/a.txt")
        self.add("a.txt")
        names = [str(f.path.relative_to(self.root)) for f in scan_directory(self.root)]
        self.assertEqual(names, ["a.txt", "b.txt", "sub/a.txt"])

    def test_non_recursive_scan(self):
        self.add("top.txt")
        self.add("sub/deep.txt")
        names = [f.name for f in scan_directory(self.root, recursive=False)]
        self.assertEqual(names, ["top.txt"])

    def test_hidden_excluded_by_default(self):
        self.add(".hidden.txt")
        self.add("visible.txt")
        self.assertEqual([f.name for f in scan_directory(self.root)], ["visible.txt"])
        self.assertEqual(
            [f.name for f in scan_directory(self.root, include_hidden=True)],
            [".hidden.txt", "visible.txt"],
        )

    def test_fileinfo_fields(self):
        self.add("Report.PDF", content=b"12345")
        (info,) = scan_directory(self.root)
        self.assertEqual(info.name, "Report.PDF")
        self.assertEqual(info.stem, "Report")
        self.assertEqual(info.extension, "pdf")
        self.assertEqual(info.size, 5)

    def test_missing_root_raises(self):
        with self.assertRaises(FileNotFoundError):
            scan_directory(self.root / "nope")

    def test_file_root_raises(self):
        path = self.add("a.txt")
        with self.assertRaises(NotADirectoryError):
            scan_directory(path)

    def test_empty_directory(self):
        self.assertEqual(scan_directory(self.root), [])


if __name__ == "__main__":
    unittest.main()
