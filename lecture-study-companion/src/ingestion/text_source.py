"""Loader for raw pasted text and lecture notes."""

from __future__ import annotations

from src.ingestion.base import SourceDocument, SourceLoader, normalize_text


class TextSourceLoader(SourceLoader):
    """Normalizes user-pasted text into a SourceDocument."""

    def __init__(self, raw_text: str, title: str | None = None) -> None:
        self.raw_text = raw_text
        self.title = (title or "").strip() or "Pasted Lecture Notes"

    def load(self) -> SourceDocument:
        normalized = normalize_text(self.raw_text)
        if not normalized:
            raise ValueError("Input text cannot be empty.")

        return SourceDocument(
            title=self.title,
            text=normalized,
            source_kind="text",
            source_ref=None,
            metadata={"original_chars": len(self.raw_text)},
        )