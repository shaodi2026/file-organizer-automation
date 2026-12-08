"""Execution journal (JSON) with dry-run planning and rollback."""

from __future__ import annotations

import json
import shutil
from dataclasses import dataclass
from pathlib import Path

JOURNAL_VERSION = 1


@dataclass(frozen=True)
class PlannedAction:
    """One planned file move (also used for in-place renames)."""

    src: Path
    dst: Path
    category: str = ""
    kind: str = "move"

    def to_dict(self) -> dict:
        return {
            "kind": self.kind,
            "src": str(self.src),
            "dst": str(self.dst),
            "category": self.category,
        }

    @classmethod
    def from_dict(cls, data: dict) -> "PlannedAction":
        return cls(
            src=Path(data["src"]),
            dst=Path(data["dst"]),
            category=data.get("category", ""),
            kind=data.get("kind", "move"),
        )


@dataclass(frozen=True)
class ExecutionResult:
    dry_run: bool
    actions: tuple[PlannedAction, ...]
    journal_path: Path | None


def write_journal(
    journal_path: str | Path, actions: list[PlannedAction], status: str
) -> Path:
    path = Path(journal_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    payload = {
        "version": JOURNAL_VERSION,
        "status": status,
        "operations": [action.to_dict() for action in actions],
    }
    path.write_text(
        json.dumps(payload, ensure_ascii=False, indent=2) + "\n", encoding="utf-8"
    )
    return path


def read_journal(journal_path: str | Path) -> tuple[str, list[PlannedAction]]:
    payload = json.loads(Path(journal_path).read_text(encoding="utf-8"))
    if payload.get("version") != JOURNAL_VERSION:
        raise ValueError(f"unsupported journal version: {payload.get('version')!r}")
    actions = [PlannedAction.from_dict(item) for item in payload["operations"]]
    return payload.get("status", ""), actions


def execute_actions(
    actions: list[PlannedAction],
    journal_path: str | Path | None = None,
    dry_run: bool = True,
) -> ExecutionResult:
    """Execute move actions, or only plan them when ``dry_run`` is True.

    Dry-run (the default) changes nothing on disk and writes no journal.
    A real run moves each file (creating destination directories),
    skips no-op actions where src == dst, refuses to overwrite an
    existing destination, and writes the JSON journal when a path is
    given. If a move fails midway, already-moved files stay moved and
    the journal is still written so the partial run can be rolled back.
    """
    effective = [a for a in actions if a.src != a.dst]
    if dry_run:
        return ExecutionResult(
            dry_run=True, actions=tuple(effective), journal_path=None
        )

    completed: list[PlannedAction] = []
    try:
        for action in effective:
            if not action.src.exists():
                raise FileNotFoundError(f"source missing: {action.src}")
            if action.dst.exists():
                raise FileExistsError(
                    f"destination already exists, refusing to overwrite: {action.dst}"
                )
            action.dst.parent.mkdir(parents=True, exist_ok=True)
            shutil.move(str(action.src), str(action.dst))
            completed.append(action)
    finally:
        if journal_path is not None and completed:
            write_journal(journal_path, completed, status="executed")

    return ExecutionResult(
        dry_run=False,
        actions=tuple(completed),
        journal_path=Path(journal_path) if journal_path is not None else None,
    )


def rollback(journal_path: str | Path) -> list[PlannedAction]:
    """Undo an executed journal: move every destination back to its source.

    Operations are reversed in reverse order. Missing destinations are
    skipped (already restored); an existing file at the original source
    location raises FileExistsError instead of being overwritten. On
    success the journal status is updated to ``rolled_back``.
    """
    status, actions = read_journal(journal_path)
    if status == "rolled_back":
        return []
    restored: list[PlannedAction] = []
    for action in reversed(actions):
        if not action.dst.exists():
            continue
        if action.src.exists():
            raise FileExistsError(
                f"original location occupied, refusing to overwrite: {action.src}"
            )
        action.src.parent.mkdir(parents=True, exist_ok=True)
        shutil.move(str(action.dst), str(action.src))
        restored.append(action)
    write_journal(journal_path, actions, status="rolled_back")
    return restored
