"""Duplicate detection: size prescreen, then SHA-256 confirmation."""

from __future__ import annotations

import hashlib
from collections import defaultdict
from dataclasses import dataclass
from pathlib import Path

from .scanner import FileInfo

_CHUNK = 65536


def hash_file(path: str | Path) -> str:
    """SHA-256 hex digest of a file, read in chunks."""
    digest = hashlib.sha256()
    with open(path, "rb") as handle:
        while True:
            chunk = handle.read(_CHUNK)
            if not chunk:
                break
            digest.update(chunk)
    return digest.hexdigest()


@dataclass(frozen=True)
class DuplicateGroup:
    sha256: str
    size: int
    paths: tuple[Path, ...]

    @property
    def wasted_bytes(self) -> int:
        return self.size * (len(self.paths) - 1)

    def to_dict(self) -> dict:
        return {
            "sha256": self.sha256,
            "size": self.size,
            "paths": [str(p) for p in self.paths],
            "wasted_bytes": self.wasted_bytes,
        }


def find_duplicates(files: list[FileInfo]) -> list[DuplicateGroup]:
    """Find duplicate groups among *files*.

    Files are first grouped by size; only same-size files are hashed,
    so unique-size files are never read. Groups are sorted by hash and
    paths within a group are sorted.
    """
    by_size: dict[int, list[FileInfo]] = defaultdict(list)
    for info in files:
        by_size[info.size].append(info)

    groups: list[DuplicateGroup] = []
    for size, same_size in by_size.items():
        if len(same_size) < 2:
            continue
        by_hash: dict[str, list[Path]] = defaultdict(list)
        for info in same_size:
            by_hash[hash_file(info.path)].append(info.path)
        for digest, paths in by_hash.items():
            if len(paths) >= 2:
                groups.append(
                    DuplicateGroup(
                        sha256=digest,
                        size=size,
                        paths=tuple(sorted(paths, key=str)),
                    )
                )
    groups.sort(key=lambda group: group.sha256)
    return groups


def duplicate_report(groups: list[DuplicateGroup]) -> dict:
    """JSON-serializable summary of duplicate groups."""
    return {
        "group_count": len(groups),
        "duplicate_file_count": sum(len(g.paths) for g in groups),
        "wasted_bytes": sum(g.wasted_bytes for g in groups),
        "groups": [g.to_dict() for g in groups],
    }
