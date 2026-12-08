"""Archive layout planning: year/month or category/year structures."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .rename import resolve_conflict
from .scanner import FileInfo

STRUCTURES = ("year_month", "category_year", "category", "year_month_category")


@dataclass(frozen=True)
class ArchiveAction:
    src: Path
    dst: Path
    category: str


def archive_subdir(info: FileInfo, category: str, structure: str) -> Path:
    """Relative archive directory for one file under *structure*."""
    modified = info.modified_at
    year = f"{modified.year:04d}"
    month = f"{modified.month:02d}"
    if structure == "year_month":
        return Path(year) / month
    if structure == "category_year":
        return Path(category) / year
    if structure == "category":
        return Path(category)
    if structure == "year_month_category":
        return Path(year) / month / category
    raise ValueError(
        f"unknown archive structure: {structure!r} (expected one of {STRUCTURES})"
    )


def build_archive_plan(
    items: list[tuple[FileInfo, str]],
    base_dir: str | Path,
    structure: str = "category_year",
    renamed_names: dict[Path, str] | None = None,
) -> list[ArchiveAction]:
    """Plan archive destinations under *base_dir*.

    ``renamed_names`` optionally maps a source path to a new filename
    (e.g. from the rename planner). Destination collisions are avoided
    with ``_1``/``_2`` suffixes. Actions are sorted by source path.
    """
    if structure not in STRUCTURES:
        raise ValueError(
            f"unknown archive structure: {structure!r} (expected one of {STRUCTURES})"
        )
    base = Path(base_dir)
    ordered = sorted(items, key=lambda pair: str(pair[0].path))
    taken: set[Path] = set()
    actions: list[ArchiveAction] = []
    for info, category in ordered:
        filename = (renamed_names or {}).get(info.path, info.name)
        dst = base / archive_subdir(info, category, structure) / filename
        if dst != info.path:
            dst = resolve_conflict(dst, taken)
        taken.add(dst)
        actions.append(ArchiveAction(src=info.path, dst=dst, category=category))
    return actions
