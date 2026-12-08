"""End-to-end orchestration: scan -> classify -> plan -> execute."""

from __future__ import annotations

from dataclasses import dataclass
from pathlib import Path

from .archive import build_archive_plan
from .dedup import DuplicateGroup, find_duplicates
from .journal import ExecutionResult, PlannedAction, execute_actions
from .rename import plan_renames
from .rules import ClassificationRule, Classifier
from .scanner import FileInfo, scan_directory


@dataclass(frozen=True)
class OrganizeResult:
    files: tuple[FileInfo, ...]
    classified: tuple[tuple[FileInfo, str], ...]
    plan: tuple[PlannedAction, ...]
    duplicates: tuple[DuplicateGroup, ...]
    execution: ExecutionResult


def organize_directory(
    source: str | Path,
    target: str | Path,
    structure: str = "category_year",
    rename_template: str | None = None,
    seq_width: int = 3,
    rules: list[ClassificationRule] | None = None,
    journal_path: str | Path | None = None,
    dry_run: bool = True,
    recursive: bool = True,
) -> OrganizeResult:
    """Scan *source*, classify, build an archive plan and execute it.

    With ``dry_run=True`` (default) nothing is moved; the returned plan
    shows exactly what would happen. When ``rename_template`` is given,
    filenames are rendered from the template before archiving.
    Duplicate detection runs on the scanned files and is reported in
    the result; duplicates are never deleted automatically.
    """
    files = scan_directory(source, recursive=recursive)
    classifier = Classifier(rules=rules) if rules is not None else Classifier()
    classified = classifier.classify_all(files)

    renamed_names: dict[Path, str] | None = None
    if rename_template is not None:
        renames = plan_renames(classified, rename_template, seq_width=seq_width)
        renamed_names = {action.src: action.dst.name for action in renames}

    archive_actions = build_archive_plan(
        classified,
        target,
        structure=structure,
        renamed_names=renamed_names,
    )
    plan = [
        PlannedAction(src=a.src, dst=a.dst, category=a.category, kind="move")
        for a in archive_actions
    ]
    duplicates = find_duplicates(files)
    execution = execute_actions(plan, journal_path=journal_path, dry_run=dry_run)
    return OrganizeResult(
        files=tuple(files),
        classified=tuple(classified),
        plan=tuple(plan),
        duplicates=tuple(duplicates),
        execution=execution,
    )
