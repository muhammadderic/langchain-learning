"""Chunked map-reduce LangChain pipeline for oversized study sources."""

from __future__ import annotations

from langchain_core.prompts import ChatPromptTemplate
from langchain_text_splitters import RecursiveCharacterTextSplitter
from pydantic import BaseModel, Field

from src.config.settings import Settings
from src.ingestion.base import SourceDocument
from src.pipelines.full_context import create_groq_llm
from src.pipelines.schemas import StudyBundle

DEFAULT_CHUNK_SIZE = 3_000
DEFAULT_CHUNK_OVERLAP = 300
DEFAULT_MAX_MAP_CHUNKS = 8

MAP_SYSTEM_PROMPT = """You are extracting structured notes from one chunk of a longer lecture or article.
Stay strictly faithful to this chunk. Do not invent outside facts."""

MAP_USER_PROMPT = """Source Title: {title}
Chunk {chunk_index} of {total_chunks}:

{chunk_text}"""

REDUCE_SYSTEM_PROMPT = """You are synthesizing per-chunk notes from a long source into one coherent StudyBundle.
Deduplicate overlapping points across chunks, preserve accurate definitions, and stay faithful to the extracted notes."""

REDUCE_USER_PROMPT = """Source Title: {title}
Source Type: {source_kind}

Extracted Chunk Notes:
{compiled_notes}"""


class ChunkNotes(BaseModel):
    """Intermediate per-chunk extraction used during the map phase."""

    chunk_summary: str = Field(description="Concise summary of key points in this chunk.")
    key_points: list[str] = Field(
        default_factory=list,
        description="Important facts, steps, or claims from this chunk.",
    )
    terms: list[str] = Field(
        default_factory=list,
        description="Notable terms or concepts mentioned in this chunk.",
    )


def split_document_text(
    text: str,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,) -> list[str]:
    """Split source text into overlapping chunks for map-reduce or indexing."""
    splitter = RecursiveCharacterTextSplitter(
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        separators=["\n\n", "\n", ". ", " ", ""],
    )
    return [chunk for chunk in splitter.split_text(text) if chunk.strip()]


def _select_evenly_spaced_chunks(chunks: list[str], max_chunks: int) -> list[str]:
    """Sample up to max_chunks evenly across the document to bound free-tier calls."""
    if max_chunks < 1:
        raise ValueError("max_chunks must be at least 1.")
    if len(chunks) <= max_chunks:
        return chunks
    if max_chunks == 1:
        return [chunks[0]]

    indices: list[int] = []
    last_idx = len(chunks) - 1
    for i in range(max_chunks):
        idx = round(i * last_idx / (max_chunks - 1))
        if not indices or indices[-1] != idx:
            indices.append(idx)
    return [chunks[i] for i in indices]


def run_map_reduce_pipeline(
    document: SourceDocument,
    settings: Settings,
    temperature: float = 0.2,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
    max_map_chunks: int = DEFAULT_MAX_MAP_CHUNKS,) -> StudyBundle:
    """Run chunked map extraction followed by reduce synthesis into a StudyBundle."""
    all_chunks = split_document_text(
        document.text,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    selected_chunks = _select_evenly_spaced_chunks(all_chunks, max_chunks=max_map_chunks)

    llm = create_groq_llm(settings=settings, temperature=temperature)
    map_chain = (
        ChatPromptTemplate.from_messages(
            [
                ("system", MAP_SYSTEM_PROMPT),
                ("human", MAP_USER_PROMPT),
            ]
        )
        | llm.with_structured_output(ChunkNotes)
    )

    note_blocks: list[str] = []
    total = len(selected_chunks)
    for idx, chunk in enumerate(selected_chunks, start=1):
        raw_notes = map_chain.invoke(
            {
                "title": document.title,
                "chunk_index": idx,
                "total_chunks": total,
                "chunk_text": chunk,
            }
        )
        notes = (
            raw_notes
            if isinstance(raw_notes, ChunkNotes)
            else ChunkNotes.model_validate(raw_notes)
        )
        points_str = "; ".join(notes.key_points) if notes.key_points else "None"
        terms_str = ", ".join(notes.terms) if notes.terms else "None"
        note_blocks.append(
            f"[Chunk {idx}/{total}]\n"
            f"Summary: {notes.chunk_summary}\n"
            f"Key Points: {points_str}\n"
            f"Terms: {terms_str}"
        )

    reduce_chain = (
        ChatPromptTemplate.from_messages(
            [
                ("system", REDUCE_SYSTEM_PROMPT),
                ("human", REDUCE_USER_PROMPT),
            ]
        )
        | llm.with_structured_output(StudyBundle)
    )
    reduced = reduce_chain.invoke(
        {
            "title": document.title,
            "source_kind": document.source_kind,
            "compiled_notes": "\n\n".join(note_blocks),
        }
    )
    if isinstance(reduced, StudyBundle):
        return reduced
    return StudyBundle.model_validate(reduced)