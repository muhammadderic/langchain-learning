"""Repository CRUD operations for persisting and querying study sessions."""

from __future__ import annotations

import json
from dataclasses import dataclass
from pathlib import Path
from typing import Literal

from src.guardrails.budget_gate import RouteStrategy
from src.ingestion.base import SourceDocument, SourceKind
from src.persistence.db import get_connection
from src.pipelines.schemas import DifficultyLevel, FlashcardQuizItem, GlossaryTerm, StudyBundle, SummaryOutput


@dataclass(frozen=True)
class SessionSummaryRecord:
    """Lightweight session metadata for history lists and selectors."""

    id: int
    title: str
    source_kind: SourceKind
    source_ref: str | None
    route_strategy: RouteStrategy
    estimated_tokens: int
    effective_budget: int
    created_at: str


@dataclass(frozen=True)
class FlashcardRecord:
    """Persisted flashcard/quiz item with review tracking."""

    id: int
    session_id: int
    question: str
    answer: str
    hint: str | None
    difficulty: DifficultyLevel
    review_count: int
    last_reviewed_at: str | None


@dataclass(frozen=True)
class SavedStudySession:
    """Full persisted study session including summary, glossary, and flashcards."""

    id: int
    title: str
    source_kind: SourceKind
    source_ref: str | None
    route_strategy: RouteStrategy
    estimated_tokens: int
    effective_budget: int
    created_at: str
    bundle: StudyBundle
    flashcards: list[FlashcardRecord]


class StudyRepository:
    """Repository encapsulating SQLite persistence for study bundles."""

    def __init__(self, db_path: Path) -> None:
        self.db_path = db_path

    def save_session(
        self,
        document: SourceDocument,
        bundle: StudyBundle,
        route_strategy: RouteStrategy,
        estimated_tokens: int,
        effective_budget: int,) -> int:
        """Persist a complete study session, glossary terms, and flashcards; return session ID."""
        session_title = bundle.summary.title.strip() or document.title

        with get_connection(self.db_path) as conn:
            cursor = conn.execute(
                """
                INSERT INTO study_sessions (
                    title,
                    source_kind,
                    source_ref,
                    route_strategy,
                    estimated_tokens,
                    effective_budget,
                    overview,
                    key_takeaways_json,
                    sections_json
                )
                VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?)
                """,
                (
                    session_title,
                    document.source_kind,
                    document.source_ref,
                    route_strategy,
                    estimated_tokens,
                    effective_budget,
                    bundle.summary.overview,
                    json.dumps(bundle.summary.key_takeaways, ensure_ascii=False),
                    json.dumps(bundle.summary.sections, ensure_ascii=False),
                ),
            )
            session_id = int(cursor.lastrowid)

            if bundle.glossary:
                conn.executemany(
                    """
                    INSERT INTO glossary_terms (session_id, term, definition, context_note)
                    VALUES (?, ?, ?, ?)
                    """,
                    [
                        (session_id, item.term, item.definition, item.context_note)
                        for item in bundle.glossary
                    ],
                )

            if bundle.flashcards:
                conn.executemany(
                    """
                    INSERT INTO flashcards (session_id, question, answer, hint, difficulty)
                    VALUES (?, ?, ?, ?, ?)
                    """,
                    [
                        (
                            session_id,
                            card.question,
                            card.answer,
                            card.hint,
                            card.difficulty,
                        )
                        for card in bundle.flashcards
                    ],
                )

            return session_id

    def list_sessions(self, limit: int = 50) -> list[SessionSummaryRecord]:
        """Return recent study sessions ordered newest first."""
        safe_limit = max(1, limit)
        with get_connection(self.db_path) as conn:
            rows = conn.execute(
                """
                SELECT
                    id,
                    title,
                    source_kind,
                    source_ref,
                    route_strategy,
                    estimated_tokens,
                    effective_budget,
                    created_at
                FROM study_sessions
                ORDER BY id DESC
                LIMIT ?
                """,
                (safe_limit,),
            ).fetchall()

        return [
            SessionSummaryRecord(
                id=int(row["id"]),
                title=str(row["title"]),
                source_kind=row["source_kind"],  # type: ignore[arg-type]
                source_ref=row["source_ref"],
                route_strategy=row["route_strategy"],  # type: ignore[arg-type]
                estimated_tokens=int(row["estimated_tokens"]),
                effective_budget=int(row["effective_budget"]),
                created_at=str(row["created_at"]),
            )
            for row in rows
        ]

    def get_session(self, session_id: int) -> SavedStudySession | None:
        """Load a full study session with its glossary and flashcards, or None if missing."""
        with get_connection(self.db_path) as conn:
            session_row = conn.execute(
                """
                SELECT *
                FROM study_sessions
                WHERE id = ?
                """,
                (session_id,),
            ).fetchone()

            if session_row is None:
                return None

            glossary_rows = conn.execute(
                """
                SELECT term, definition, context_note
                FROM glossary_terms
                WHERE session_id = ?
                ORDER BY id ASC
                """,
                (session_id,),
            ).fetchall()

            card_rows = conn.execute(
                """
                SELECT
                    id,
                    session_id,
                    question,
                    answer,
                    hint,
                    difficulty,
                    review_count,
                    last_reviewed_at
                FROM flashcards
                WHERE session_id = ?
                ORDER BY id ASC
                """,
                (session_id,),
            ).fetchall()

        takeaways = json.loads(str(session_row["key_takeaways_json"]))
        sections = json.loads(str(session_row["sections_json"]))

        summary = SummaryOutput(
            title=str(session_row["title"]),
            overview=str(session_row["overview"]),
            key_takeaways=list(takeaways),
            sections=list(sections),
        )
        glossary = [
            GlossaryTerm(
                term=str(r["term"]),
                definition=str(r["definition"]),
                context_note=r["context_note"],
            )
            for r in glossary_rows
        ]
        cards = [
            FlashcardRecord(
                id=int(r["id"]),
                session_id=int(r["session_id"]),
                question=str(r["question"]),
                answer=str(r["answer"]),
                hint=r["hint"],
                difficulty=r["difficulty"],  # type: ignore[arg-type]
                review_count=int(r["review_count"]),
                last_reviewed_at=r["last_reviewed_at"],
            )
            for r in card_rows
        ]

        bundle = StudyBundle(
            summary=summary,
            glossary=glossary,
            flashcards=[
                FlashcardQuizItem(
                    question=c.question,
                    answer=c.answer,
                    hint=c.hint,
                    difficulty=c.difficulty,
                )
                for c in cards
            ],
        )

        return SavedStudySession(
            id=int(session_row["id"]),
            title=str(session_row["title"]),
            source_kind=session_row["source_kind"],  # type: ignore[arg-type]
            source_ref=session_row["source_ref"],
            route_strategy=session_row["route_strategy"],  # type: ignore[arg-type]
            estimated_tokens=int(session_row["estimated_tokens"]),
            effective_budget=int(session_row["effective_budget"]),
            created_at=str(session_row["created_at"]),
            bundle=bundle,
            flashcards=cards,
        )

    def mark_flashcard_reviewed(self, flashcard_id: int) -> FlashcardRecord | None:
        """Increment review_count and update last_reviewed_at for a flashcard."""
        with get_connection(self.db_path) as conn:
            conn.execute(
                """
                UPDATE flashcards
                SET
                    review_count = review_count + 1,
                    last_reviewed_at = strftime('%Y-%m-%dT%H:%M:%SZ', 'now')
                WHERE id = ?
                """,
                (flashcard_id,),
            )
            row = conn.execute(
                """
                SELECT
                    id,
                    session_id,
                    question,
                    answer,
                    hint,
                    difficulty,
                    review_count,
                    last_reviewed_at
                FROM flashcards
                WHERE id = ?
                """,
                (flashcard_id,),
            ).fetchone()

        if row is None:
            return None

        return FlashcardRecord(
            id=int(row["id"]),
            session_id=int(row["session_id"]),
            question=str(row["question"]),
            answer=str(row["answer"]),
            hint=row["hint"],
            difficulty=row["difficulty"],  # type: ignore[arg-type]
            review_count=int(row["review_count"]),
            last_reviewed_at=row["last_reviewed_at"],
        )

    def delete_session(self, session_id: int) -> bool:
        """Delete a study session (cascading to glossary and flashcards); return True if removed."""
        with get_connection(self.db_path) as conn:
            cursor = conn.execute(
                "DELETE FROM study_sessions WHERE id = ?",
                (session_id,),
            )
            return cursor.rowcount > 0