import os
import tempfile
import unittest
from pathlib import Path

from file_organizer import epoch, plan_renames, render_name, scan_directory


class RenameBase(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def add(self, name, content=b"x", mtime=None):
        path = self.root / name
        path.write_bytes(content)
        if mtime is not None:
            os.utime(path, (mtime, mtime))
        return path

    def items(self, category="文档"):
        return [(info, category) for info in scan_directory(self.root)]


class TestRenderName(RenameBase):
    def test_all_variables(self):
        self.add("季度报告.pdf", content=b"12345", mtime=epoch(2026, 3, 9))
        (info,) = scan_directory(self.root)
        rendered = render_name(
            "{date}_{category}_{seq}_{name}.{ext}", info, seq=7, category="文档"
        )
        self.assertEqual(rendered, "20260309_文档_007_季度报告.pdf")

    def test_seq_zero_padding_width(self):
        self.add("a.txt")
        (info,) = scan_directory(self.root)
        self.assertEqual(render_name("{seq}", info, seq=3, seq_width=5), "00003.txt")
        self.assertEqual(render_name("{seq}", info, seq=123, seq_width=2), "123.txt")

    def test_extension_appended_when_ext_not_in_template(self):
        self.add("photo.png")
        (info,) = scan_directory(self.root)
        self.assertEqual(render_name("{name}_备份", info, seq=1), "photo_备份.png")

    def test_size_and_stem_variables(self):
        self.add("data.csv", content=b"1234567")
        (info,) = scan_directory(self.root)
        self.assertEqual(render_name("{stem}-{size}.{ext}", info, seq=1), "data-7.csv")

    def test_unknown_variable_raises(self):
        self.add("a.txt")
        (info,) = scan_directory(self.root)
        with self.assertRaises(ValueError):
            render_name("{bogus}", info, seq=1)


class TestPlanRenames(RenameBase):
    def test_sequence_follows_sorted_order(self):
        self.add("b.txt")
        self.add("a.txt")
        actions = plan_renames(self.items(), "{seq}_{name}.{ext}")
        self.assertEqual(
            [a.dst.name for a in actions], ["001_a.txt", "002_b.txt"]
        )

    def test_conflict_with_existing_file_avoided(self):
        self.add("001_a.txt", content=b"existing")
        self.add("a.txt")
        # Only a.txt is in the plan; it renders to 001_a.txt, which
        # already exists on disk, so the planner must avoid it.
        only_a = [(i, "文档") for i in scan_directory(self.root) if i.name == "a.txt"]
        actions = plan_renames(only_a, "{seq}_{name}.{ext}", seq_start=1)
        self.assertEqual(actions[0].dst.name, "001_a_1.txt")
        self.assertEqual((self.root / "001_a.txt").read_bytes(), b"existing")

    def test_conflict_inside_plan_avoided(self):
        self.add("x.txt")
        self.add("y.txt")
        # Both render to the same name because template has no seq/name.
        actions = plan_renames(self.items(), "统一.{ext}")
        self.assertEqual(
            [a.dst.name for a in actions], ["统一.txt", "统一_1.txt"]
        )

    def test_conflict_with_unrelated_existing_file(self):
        self.add("统一.txt", content=b"keep me")
        self.add("x.txt")
        # scan includes 统一.txt itself; plan all with seq so names differ,
        # then verify a direct collision case with target_dir.
        target = self.root / "out"
        target.mkdir()
        (target / "统一.txt").write_bytes(b"occupied")
        actions = plan_renames(
            [(i, "文档") for i in scan_directory(self.root) if i.name == "x.txt"],
            "统一.{ext}",
            target_dir=target,
        )
        self.assertEqual(actions[0].dst.name, "统一_1.txt")

    def test_target_dir_used(self):
        self.add("a.txt")
        target = self.root / "renamed"
        actions = plan_renames(self.items(), "{name}_v2.{ext}", target_dir=target)
        self.assertEqual(actions[0].dst, target / "a_v2.txt")


if __name__ == "__main__":
    unittest.main()
