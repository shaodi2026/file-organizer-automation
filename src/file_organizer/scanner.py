"""Filesystem scanning for file-organizer-automation."""

from __future__ import annotations

from dataclasses import dataclass
from datetime import datetime, timezone
from pathlib import Path


@dataclass(frozen=True)
class FileInfo:
    """Metadata for one scanned file."""

    path: Path
    size: int
    mtime: float

    @property
    def name(self) -> str:
        return self.path.name

    @property
    def stem(self) -> str:
        return self.path.stem

    @property
    def extension(self) -> str:
        """Lowercase extension without the dot, e.g. ``pdf``."""
        suffix = self.path.suffix
        return suffix[1:].lower() if suffix.startswith(".") else suffix.lower()

    @property
    def modified_at(self) -> datetime:
        return datetime.fromtimestamp(self.mtime, tz=timezone.utc)

    def to_dict(self) -> dict:
        return {
            "path": str(self.path),
            "name": self.name,
            "stem": self.stem,
            "extension": self.extension,
            "size": self.size,
            "mtime": self.mtime,
        }


def scan_directory(
    root: str | Path,
    recursive: bool = True,
    include_hidden: bool = False,
) -> list[FileInfo]:
    """Scan *root* and return FileInfo records sorted by path.

    Directories themselves are not returned. Symlinked files are followed
    for their metadata via ``Path.stat``; broken symlinks are skipped.
    """
    root_path = Path(root)
    if not root_path.exists():
        raise FileNotFoundError(f"scan root does not exist: {root_path}")
    if not root_path.is_dir():
        raise NotADirectoryError(f"scan root is not a directory: {root_path}")

    candidates = root_path.rglob("*") if recursive else root_path.glob("*")
    results: list[FileInfo] = []
    for path in candidates:
        if not include_hidden and any(
            part.startswith(".") for part in path.relative_to(root_path).parts
        ):
            continue
        try:
            if not path.is_file():
                continue
            stat = path.stat()
        except OSError:
            continue
        results.append(FileInfo(path=path, size=stat.st_size, mtime=stat.st_mtime))
    results.sort(key=lambda item: str(item.path))
    return results
