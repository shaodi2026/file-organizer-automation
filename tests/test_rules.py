import os
import tempfile
import unittest
from pathlib import Path

from file_organizer import (
    ClassificationRule,
    Classifier,
    classify_file,
    epoch,
    scan_directory,
)


def make(root: Path, name: str, content: bytes = b"x", mtime=None) -> Path:
    path = root / name
    path.write_bytes(content)
    if mtime is not None:
        os.utime(path, (mtime, mtime))
    return path


class TestDefaultRules(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def classify_one(self, name, **kwargs):
        make(self.root, name, **kwargs)
        info = next(
            item for item in scan_directory(self.root) if item.name == name
        )
        return classify_file(info)

    def test_document_extensions(self):
        self.assertEqual(self.classify_one("报告.pdf"), "文档")
        self.assertEqual(self.classify_one("notes.MD"), "文档")

    def test_spreadsheet_and_slides(self):
        self.assertEqual(self.classify_one("预算.xlsx"), "表格")
        self.assertEqual(self.classify_one("data.csv"), "表格")
        self.assertEqual(self.classify_one("deck.pptx"), "演示")

    def test_image_archive_media_code(self):
        self.assertEqual(self.classify_one("photo.JPG"), "图片")
        self.assertEqual(self.classify_one("backup.zip"), "压缩包")
        self.assertEqual(self.classify_one("song.mp3"), "音频")
        self.assertEqual(self.classify_one("clip.mp4"), "视频")
        self.assertEqual(self.classify_one("main.py"), "代码")

    def test_unknown_falls_back(self):
        self.assertEqual(self.classify_one("mystery.xyz"), "其他")
        self.assertEqual(self.classify_one("noext"), "其他")


class TestCustomRules(unittest.TestCase):
    def setUp(self):
        self.tmp = tempfile.TemporaryDirectory()
        self.root = Path(self.tmp.name)

    def tearDown(self):
        self.tmp.cleanup()

    def scan_one(self, name, **kwargs):
        make(self.root, name, **kwargs)
        (info,) = scan_directory(self.root)
        return info

    def test_keyword_rule_beats_extension_when_first(self):
        rules = [
            ClassificationRule(category="发票", keywords=("invoice", "发票")),
            ClassificationRule(category="文档", extensions=frozenset({"pdf"})),
        ]
        info = self.scan_one("Invoice_2026.pdf")
        self.assertEqual(Classifier(rules=rules).classify(info), "发票")

    def test_keyword_case_insensitive(self):
        rules = [ClassificationRule(category="合同", keywords=("CONTRACT",))]
        info = self.scan_one("my contract.docx")
        self.assertEqual(Classifier(rules=rules).classify(info), "合同")

    def test_size_rule(self):
        rules = [
            ClassificationRule(category="大文件", min_size=1000),
            ClassificationRule(category="文档", extensions=frozenset({"txt"})),
        ]
        big = self.scan_one("big.txt", content=b"x" * 1500)
        self.assertEqual(Classifier(rules=rules).classify(big), "大文件")
        small_root = Path(self.tmp.name) / "sub"
        small_root.mkdir()
        make(small_root, "small.txt", content=b"x" * 10)
        (small,) = scan_directory(small_root)
        self.assertEqual(Classifier(rules=rules).classify(small), "文档")

    def test_time_rule(self):
        rules = [
            ClassificationRule(
                category="旧文件", modified_before=epoch(2020, 1, 1)
            )
        ]
        old = self.scan_one("old.txt", mtime=epoch(2019, 6, 1))
        self.assertEqual(Classifier(rules=rules).classify(old), "旧文件")

    def test_combined_criteria_are_anded(self):
        rule = ClassificationRule(
            category="大图",
            extensions=frozenset({"png"}),
            min_size=100,
        )
        small_png = self.scan_one("a.png", content=b"x" * 10)
        self.assertFalse(rule.matches(small_png))

    def test_custom_fallback(self):
        info = self.scan_one("a.xyz")
        self.assertEqual(
            Classifier(rules=[], fallback="未分类").classify(info), "未分类"
        )


if __name__ == "__main__":
    unittest.main()
