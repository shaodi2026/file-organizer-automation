"""Classification rules: extension, keyword, size and mtime based."""

from __future__ import annotations

from dataclasses import dataclass, field
from datetime import datetime, timezone

from .scanner import FileInfo


def _normalize_ext(value: str) -> str:
    return value[1:].lower() if value.startswith(".") else value.lower()


@dataclass(frozen=True)
class ClassificationRule:
    """One classification rule. All specified criteria must match (AND).

    - ``extensions``: file extension must be in the set.
    - ``keywords``: at least one keyword must appear in the filename
      (case-insensitive substring match).
    - ``min_size`` / ``max_size``: inclusive byte bounds.
    - ``modified_after`` / ``modified_before``: inclusive epoch bounds.
    """

    category: str
    extensions: frozenset[str] = frozenset()
    keywords: tuple[str, ...] = ()
    min_size: int | None = None
    max_size: int | None = None
    modified_after: float | None = None
    modified_before: float | None = None

    def __post_init__(self) -> None:
        object.__setattr__(
            self, "extensions", frozenset(_normalize_ext(e) for e in self.extensions)
        )
        object.__setattr__(
            self, "keywords", tuple(k.lower() for k in self.keywords)
        )

    def matches(self, info: FileInfo) -> bool:
        if self.extensions and info.extension not in self.extensions:
            return False
        if self.keywords:
            lowered = info.name.lower()
            if not any(keyword in lowered for keyword in self.keywords):
                return False
        if self.min_size is not None and info.size < self.min_size:
            return False
        if self.max_size is not None and info.size > self.max_size:
            return False
        if self.modified_after is not None and info.mtime < self.modified_after:
            return False
        if self.modified_before is not None and info.mtime > self.modified_before:
            return False
        return True


def _ext_rule(category: str, extensions: str) -> ClassificationRule:
    return ClassificationRule(
        category=category, extensions=frozenset(extensions.split())
    )


DEFAULT_CATEGORY = "其他"


def default_rules() -> list[ClassificationRule]:
    """Built-in rules, evaluated in order; first match wins."""
    return [
        _ext_rule("表格", "xlsx xls csv tsv ods"),
        _ext_rule("演示", "pptx ppt odp"),
        _ext_rule("文档", "pdf docx doc txt md rtf odt"),
        _ext_rule("图片", "jpg jpeg png gif webp bmp svg tif tiff"),
        _ext_rule("压缩包", "zip rar 7z tar gz bz2 xz"),
        _ext_rule("音频", "mp3 wav flac ogg m4a aac"),
        _ext_rule("视频", "mp4 mkv mov avi webm"),
        _ext_rule("代码", "py js ts java c cpp h css html json xml yaml yml"),
    ]


@dataclass
class Classifier:
    """Ordered rule list with a fallback category."""

    rules: list[ClassificationRule] = field(default_factory=default_rules)
    fallback: str = DEFAULT_CATEGORY

    def classify(self, info: FileInfo) -> str:
        for rule in self.rules:
            if rule.matches(info):
                return rule.category
        return self.fallback

    def classify_all(
        self, files: list[FileInfo]
    ) -> list[tuple[FileInfo, str]]:
        return [(info, self.classify(info)) for info in files]


def classify_file(
    info: FileInfo, rules: list[ClassificationRule] | None = None
) -> str:
    """Classify one file with *rules* (defaults when omitted)."""
    return Classifier(rules=rules if rules is not None else default_rules()).classify(info)


def epoch(year: int, month: int, day: int) -> float:
    """Epoch seconds for a UTC date; helper for time-based rules."""
    return datetime(year, month, day, tzinfo=timezone.utc).timestamp()
