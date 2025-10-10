"""Shared ingestion contracts for normalized study sources."""

from __future__ import annotations

from abc import ABC, abstractmethod
from dataclasses import dataclass, field
from typing import Any, Literal

SourceKind = Literal["text", "youtube"]


@dataclass(frozen=True)
class SourceDocument:
    """Normalized text payload passed from ingestion to guardrails and pipelines."""

    title: str
    text: str
    source_kind: SourceKind
    source_ref: str | None = None
    metadata: dict[str, Any] = field(default_factory=dict)

    @property
    def char_count(self) -> int:
        return len(self.text)

    @property
    def word_count(self) -> int:
        return len(self.text.split())


class SourceLoader(ABC):
    """Abstract loader that produces a normalized SourceDocument."""

    @abstractmethod
    def load(self) -> SourceDocument:
        """Fetch, clean, and return a SourceDocument."""


def normalize_text(raw_text: str) -> str:
    """Normalize line endings, collapse excess blank lines, and trim outer whitespace."""
    cleaned = raw_text.replace("\r\n", "\n").replace("\r", "\n")
    lines = [line.strip() for line in cleaned.split("\n")]
    normalized_lines: list[str] = []
    previous_blank = False

    for line in lines:
        if not line:
            if not previous_blank:
                normalized_lines.append("")
            previous_blank = True
        else:
            normalized_lines.append(line)
            previous_blank = False

    return "\n".join(normalized_lines).strip()