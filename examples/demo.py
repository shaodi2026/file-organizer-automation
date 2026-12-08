"""End-to-end demo: scan -> plan -> execute -> journal -> rollback.

Builds a small office inbox in a temporary directory with fixed file
mtimes, runs the full pipeline and prints relative paths only, so the
output is identical on every run. Run from the repository root:

    PYTHONPATH=src python3 examples/demo.py
"""

import os
import sys
import tempfile
from pathlib import Path

sys.path.insert(0, str(Path(__file__).resolve().parent.parent / "src"))

from file_organizer import epoch, organize_directory, rollback  # noqa: E402

FIXTURES = [
    ("季度报告.pdf", b"quarterly report body", epoch(2026, 3, 9)),
    ("报告副本.pdf", b"quarterly report body", epoch(2026, 3, 11)),
    ("预算表.xlsx", b"budget sheet body", epoch(2026, 3, 10)),
    ("产品照片.png", b"product photo body", epoch(2025, 12, 1)),
    ("资料包.zip", b"archive body", epoch(2025, 12, 2)),
    ("备忘.xyz", b"memo body", epoch(2024, 6, 15)),
]


def rel(path: Path, root: Path) -> str:
    return str(path.relative_to(root))


def main() -> None:
    with tempfile.TemporaryDirectory() as tmp:
        root = Path(tmp)
        inbox = root / "inbox"
        inbox.mkdir()
        archive = root / "archive"
        journal = root / "journal.json"

        for name, content, mtime in FIXTURES:
            path = inbox / name
            path.write_bytes(content)
            os.utime(path, (mtime, mtime))

        print("== 1. dry-run plan (nothing moves) ==")
        dry = organize_directory(
            inbox,
            archive,
            structure="category_year",
            rename_template="{date}_{category}_{seq}_{name}.{ext}",
            dry_run=True,
        )
        for info, category in dry.classified:
            print(f"classify: {info.name} -> {category}")
        for action in dry.plan:
            print(f"plan: {rel(action.src, root)} -> {rel(action.dst, root)}")
        print(f"inbox files still present: {len(list(inbox.iterdir()))}")

        print()
        print("== 2. duplicate detection ==")
        for group in dry.duplicates:
            names = ", ".join(sorted(p.name for p in group.paths))
            print(
                f"duplicate group sha256={group.sha256[:12]}... "
                f"size={group.size} files=[{names}]"
            )

        print()
        print("== 3. execute with journal ==")
        result = organize_directory(
            inbox,
            archive,
            structure="category_year",
            rename_template="{date}_{category}_{seq}_{name}.{ext}",
            journal_path=journal,
            dry_run=False,
        )
        print(f"executed moves: {len(result.execution.actions)}")
        for path in sorted(p for p in archive.rglob("*") if p.is_file()):
            print(f"archived: {rel(path, root)}")
        print(f"journal written: {journal.exists()}")

        print()
        print("== 4. rollback ==")
        restored = rollback(journal)
        print(f"restored files: {len(restored)}")
        for path in sorted(inbox.iterdir()):
            print(f"back in inbox: {path.name} ({path.stat().st_size} bytes)")
        remaining = [p for p in archive.rglob("*") if p.is_file()]
        print(f"archive files remaining: {len(remaining)}")


if __name__ == "__main__":
    main()
