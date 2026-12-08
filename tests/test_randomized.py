"""Randomized cross-checks against independent brute-force references.

The reference implementations below deliberately avoid the library's
internals: classification uses a plain dict lookup, duplicate
detection hashes every file unconditionally and groups by full hash.
"""

import hashlib
import random
import tempfile
import unittest
from pathlib import Path

from file_organizer import Classifier, find_duplicates, scan_directory

REFERENCE_CATEGORIES = {
    "xlsx": "表格", "xls": "表格", "csv": "表格", "tsv": "表格", "ods": "表格",
    "pptx": "演示", "ppt": "演示", "odp": "演示",
    "pdf": "文档", "docx": "文档", "doc": "文档", "txt": "文档",
    "md": "文档", "rtf": "文档", "odt": "文档",
    "jpg": "图片", "jpeg": "图片", "png": "图片", "gif": "图片",
    "webp": "图片", "bmp": "图片", "svg": "图片", "tif": "图片", "tiff": "图片",
    "zip": "压缩包", "rar": "压缩包", "7z": "压缩包", "tar": "压缩包",
    "gz": "压缩包", "bz2": "压缩包", "xz": "压缩包",
    "mp3": "音频", "wav": "音频", "flac": "音频", "ogg": "音频",
    "m4a": "音频", "aac": "音频",
    "mp4": "视频", "mkv": "视频", "mov": "视频", "avi": "视频", "webm": "视频",
    "py": "代码", "js": "代码", "ts": "代码", "java": "代码", "c": "代码",
    "cpp": "代码", "h": "代码", "css": "代码", "html": "代码", "json": "代码",
    "xml": "代码", "yaml": "代码", "yml": "代码",
}


def reference_classify(path: Path) -> str:
    suffix = path.suffix.lower()
    ext = suffix[1:] if suffix.startswith(".") else suffix
    return REFERENCE_CATEGORIES.get(ext, "其他")


def reference_duplicate_groups(root: Path) -> set[frozenset]:
    by_hash: dict[str, set[str]] = {}
    for path in root.rglob("*"):
        if path.is_file():
            digest = hashlib.sha256(path.read_bytes()).hexdigest()
            by_hash.setdefault(digest, set()).add(str(path.relative_to(root)))
    return {
        frozenset(paths) for paths in by_hash.values() if len(paths) >= 2
    }


class TestRandomized(unittest.TestCase):
    def build_tree(self, root: Path, seed: int, count: int = 60) -> None:
        rng = random.Random(seed)
        extensions = list(REFERENCE_CATEGORIES) + ["xyz", "bin", ""]
        contents = [rng.randbytes(rng.randint(0, 40)) for _ in range(12)]
        for index in range(count):
            ext = rng.choice(extensions)
            name = f"file_{index:03d}" + (f".{ext}" if ext else "")
            sub = rng.choice(["", "sub1", "sub2/nested"])
            path = root / sub / name if sub else root / name
            path.parent.mkdir(parents=True, exist_ok=True)
            # Drawing from a small content pool guarantees duplicates.
            path.write_bytes(rng.choice(contents))

    def test_classification_matches_reference(self):
        for seed in (1, 42, 2026):
            with self.subTest(seed=seed):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    self.build_tree(root, seed)
                    classifier = Classifier()
                    for info in scan_directory(root):
                        self.assertEqual(
                            classifier.classify(info),
                            reference_classify(info.path),
                            msg=f"{info.path} (seed={seed})",
                        )

    def test_duplicates_match_reference(self):
        for seed in (7, 99, 31337):
            with self.subTest(seed=seed):
                with tempfile.TemporaryDirectory() as tmp:
                    root = Path(tmp)
                    self.build_tree(root, seed)
                    groups = find_duplicates(scan_directory(root))
                    actual = {
                        frozenset(
                            str(p.relative_to(root)) for p in group.paths
                        )
                        for group in groups
                    }
                    expected = reference_duplicate_groups(root)
                    self.assertEqual(actual, expected, msg=f"seed={seed}")
                    self.assertTrue(expected, "fixture should contain duplicates")


if __name__ == "__main__":
    unittest.main()
