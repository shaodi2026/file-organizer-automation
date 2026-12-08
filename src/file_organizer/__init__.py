"""file-organizer-automation: zero-dependency office file organizer.

Public API: scanning, classification rules, batch renaming, duplicate
detection, archive planning, journaled execution with rollback, and
the end-to-end ``organize_directory`` helper.
"""

from .archive import STRUCTURES, ArchiveAction, archive_subdir, build_archive_plan
from .dedup import DuplicateGroup, duplicate_report, find_duplicates, hash_file
from .journal import (
    ExecutionResult,
    PlannedAction,
    execute_actions,
    read_journal,
    rollback,
    write_journal,
)
from .organizer import OrganizeResult, organize_directory
from .rename import RenameAction, plan_renames, render_name, resolve_conflict
from .rules import (
    DEFAULT_CATEGORY,
    ClassificationRule,
    Classifier,
    classify_file,
    default_rules,
    epoch,
)
from .scanner import FileInfo, scan_directory

__version__ = "0.1.0"

__all__ = [
    "STRUCTURES",
    "ArchiveAction",
    "ClassificationRule",
    "Classifier",
    "DEFAULT_CATEGORY",
    "DuplicateGroup",
    "ExecutionResult",
    "FileInfo",
    "OrganizeResult",
    "PlannedAction",
    "RenameAction",
    "__version__",
    "archive_subdir",
    "build_archive_plan",
    "classify_file",
    "default_rules",
    "duplicate_report",
    "epoch",
    "execute_actions",
    "find_duplicates",
    "hash_file",
    "organize_directory",
    "plan_renames",
    "read_journal",
    "render_name",
    "resolve_conflict",
    "rollback",
    "scan_directory",
    "write_journal",
]
