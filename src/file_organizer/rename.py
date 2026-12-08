"""Batch renaming with template variables and conflict avoidance."""

from __future__ import annotations

import re
from dataclasses import dataclass
from pathlib import Path

from .scanner import FileInfo

_VARIABLE = re.compile(r"\{([a-z_]+)\}")


@dataclass(frozen=True)
class RenameAction:
    src: Path
    dst: Path
    category: str = ""


def render_name(
    template: str,
    info: FileInfo,
    seq: int,
    category: str = "",
    seq_width: int = 3,
    date_format: str = "%Y%m%d",
) -> str:
    """Render one filename from *template*.

    Variables: ``{date}`` (file mtime, UTC), ``{seq}`` (zero-padded),
    ``{name}`` / ``{stem}`` (filename without extension), ``{ext}``
    (extension without dot), ``{category}``, ``{size}`` (bytes).

    If the template does not reference ``{ext}``, the original extension
    (with dot) is appended so files keep their type.
    """
    values = {
        "date": info.modified_at.strftime(date_format),
        "seq": str(seq).zfill(seq_width),
        "name": info.stem,
        "stem": info.stem,
        "ext": info.extension,
        "category": category,
        "size": str(info.size),
    }

    def replace(match: re.Match[str]) -> str:
        key = match.group(1)
        if key not in values:
            raise ValueError(f"unknown rename template variable: {{{key}}}")
        return values[key]

    rendered = _VARIABLE.sub(replace, template)
    if "{ext}" not in template and info.extension:
        rendered = f"{rendered}.{info.extension}"
    return rendered


def resolve_conflict(
    dst: Path, taken: set[Path], check_disk: bool = True
) -> Path:
    """Return *dst* or a ``_1``/``_2``... variant that is free.

    A path is free when it is not in *taken* and (when *check_disk*)
    does not exist on disk.
    """
    candidate = dst
    counter = 1
    while candidate in taken or (check_disk and candidate.exists()):
        candidate = dst.with_name(f"{dst.stem}_{counter}{dst.suffix}")
        counter += 1
    return candidate


def plan_renames(
    items: list[tuple[FileInfo, str]],
    template: str,
    target_dir: str | Path | None = None,
    seq_start: int = 1,
    seq_width: int = 3,
    date_format: str = "%Y%m%d",
) -> list[RenameAction]:
    """Plan renames for ``(file, category)`` pairs, sorted by source path.

    Sequence numbers follow the sorted order. Conflicts against both
    the plan itself and existing files on disk are avoided by appending
    ``_1``, ``_2`` ... A destination equal to its own source is kept
    as-is (no suffix) and is still returned so callers can see it.
    """
    ordered = sorted(items, key=lambda pair: str(pair[0].path))
    taken: set[Path] = set()
    actions: list[RenameAction] = []
    for offset, (info, category) in enumerate(ordered):
        new_name = render_name(
            template,
            info,
            seq=seq_start + offset,
            category=category,
            seq_width=seq_width,
            date_format=date_format,
        )
        directory = Path(target_dir) if target_dir is not None else info.path.parent
        dst = directory / new_name
        if dst != info.path:
            dst = resolve_conflict(dst, taken)
        taken.add(dst)
        actions.append(RenameAction(src=info.path, dst=dst, category=category))
    return actions
