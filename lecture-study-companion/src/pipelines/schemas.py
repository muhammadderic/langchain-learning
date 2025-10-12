"""Pydantic schemas for structured study outputs across execution routes."""

from __future__ import annotations

from typing import Literal

from pydantic import BaseModel, Field

DifficultyLevel = Literal["foundational", "intermediate", "advanced"]


class SummaryOutput(BaseModel):
    """Structured lecture or article summary."""

    title: str = Field(description="Concise title for the study material.")
    overview: str = Field(description="High-level 2-4 sentence overview of the core topic.")
    key_takeaways: list[str] = Field(
        min_length=1,
        description="Core concepts, arguments, or procedures from the source.",
    )
    sections: list[str] = Field(
        default_factory=list,
        description="Chronological or thematic outline of major sections.",
    )


class GlossaryTerm(BaseModel):
    """A key term or concept extracted from the study source."""

    term: str = Field(description="Key term, acronym, or concept name.")
    definition: str = Field(description="Clear, accurate definition grounded in the source.")
    context_note: str | None = Field(
        default=None,
        description="Optional example or note on how the term is used in the material.",
    )


class FlashcardQuizItem(BaseModel):
    """Study card usable both as a flashcard and as a self-test prompt."""

    question: str = Field(description="Prompt, question, or concept cue.")
    answer: str = Field(description="Concise, accurate answer or explanation.")
    hint: str | None = Field(
        default=None,
        description="Optional hint before revealing the full answer.",
    )
    difficulty: DifficultyLevel = Field(
        default="intermediate",
        description="Estimated difficulty level of the item.",
    )


class StudyBundle(BaseModel):
    """Complete structured study output for Summary, Glossary, and Quiz/Flashcard tabs."""

    summary: SummaryOutput
    glossary: list[GlossaryTerm] = Field(
        default_factory=list,
        description="Key terms and definitions extracted from the material.",
    )
    flashcards: list[FlashcardQuizItem] = Field(
        default_factory=list,
        description="Interactive flashcards and self-test questions for active recall.",
    )