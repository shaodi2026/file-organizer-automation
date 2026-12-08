import hashlib
import tempfile
import unittest
from pathlib import Path

from file_organizer import duplicate_report, find_duplicates, hash_file, scan_directory


class TestDedup(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, name, content):
        path = self.root / name
        path.parent.mkdir(parents=True, exist_ok=True)
        path.write_bytes(content)
        return path

    def test_hash_matches_hashlib(self):
        path = self.add("a.bin", b"hello organizer")
        self.assertEqual(
            hash_file(path), hashlib.sha256(b"hello organizer").hexdigest()
        )

    def test_finds_duplicate_group(self):
        self.add("a.txt", b"same content")
        self.add("sub/b.txt", b"same content")
        self.add("c.txt", b"different")
        groups = find_duplicates(scan_directory(self.root))
        self.assertEqual(len(groups), 1)
        self.assertEqual(len(groups[0].paths), 2)
        self.assertEqual(groups[0].size, len(b"same content"))
        self.assertEqual(groups[0].wasted_bytes, len(b"same content"))

    def test_same_size_different_content_not_duplicate(self):
        self.add("a.bin", b"AAAA")
        self.add("b.bin", b"BBBB")
        self.assertEqual(find_duplicates(scan_directory(self.root)), [])

    def test_no_duplicates(self):
        self.add("a.txt", b"one")
        self.add("b.txt", b"two!!")
        self.assertEqual(find_duplicates(scan_directory(self.root)), [])

    def test_multiple_groups_sorted_by_hash(self):
        self.add("a1.txt", b"alpha")
        self.add("a2.txt", b"alpha")
        self.add("b1.txt", b"beta beta")
        self.add("b2.txt", b"beta beta")
        self.add("b3.txt", b"beta beta")
        groups = find_duplicates(scan_directory(self.root))
        self.assertEqual(len(groups), 2)
        self.assertEqual([g.sha256 for g in groups], sorted(g.sha256 for g in groups))
        sizes = sorted(len(g.paths) for g in groups)
        self.assertEqual(sizes, [2, 3])

    def test_empty_files_are_duplicates(self):
        self.add("e1.txt", b"")
        self.add("e2.txt", b"")
        groups = find_duplicates(scan_directory(self.root))
        self.assertEqual(len(groups), 1)
        self.assertEqual(groups[0].wasted_bytes, 0)

    def test_report_shape(self):
        self.add("a.txt", b"dup")
        self.add("b.txt", b"dup")
        report = duplicate_report(find_duplicates(scan_directory(self.root)))
        self.assertEqual(report["group_count"], 1)
        self.assertEqual(report["duplicate_file_count"], 2)
        self.assertEqual(report["wasted_bytes"], 3)
        self.assertEqual(len(report["groups"][0]["paths"]), 2)


if __name__ == "__main__":
    unittest.main()
