"""Local Chroma vector retrieval fallback for oversized study sources."""

from __future__ import annotations

import hashlib
import math
import re
from pathlib import Path

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings
from langchain_core.prompts import ChatPromptTemplate

from src.config.settings import Settings
from src.ingestion.base import SourceDocument
from src.pipelines.full_context import create_groq_llm
from src.pipelines.map_reduce import DEFAULT_CHUNK_OVERLAP, DEFAULT_CHUNK_SIZE, split_document_text
from src.pipelines.schemas import StudyBundle

DEFAULT_TOP_K = 6
EMBEDDING_DIM = 256
_TOKEN_RE = re.compile(r"[a-z0-9_]+")

RETRIEVAL_SYSTEM_PROMPT = """You are a precise academic study assistant.
Synthesize a study bundle strictly from the retrieved source excerpts below.
Do not guess or extrapolate beyond what the retrieved excerpts support."""

RETRIEVAL_USER_PROMPT = """Source Title: {title}
Source Type: {source_kind}
Retrieval Query: {query}

Retrieved Excerpts:
{excerpts}"""


class LocalTokenHashEmbeddings(Embeddings):
    """Zero-dependency local word/n-gram hashing embeddings for Chroma."""

    def __init__(self, dim: int = EMBEDDING_DIM) -> None:
        if dim < 16:
            raise ValueError("dim must be at least 16.")
        self.dim = dim

    def _embed_one(self, text: str) -> list[float]:
        vec = [0.0] * self.dim
        tokens = _TOKEN_RE.findall(text.lower())
        if not tokens:
            return vec

        for tok in tokens:
            digest = hashlib.blake2b(tok.encode("utf-8"), digest_size=8).digest()
            val = int.from_bytes(digest, "little")
            idx = val % self.dim
            sign = 1.0 if ((val >> 16) & 1) == 0 else -1.0
            vec[idx] += sign

        norm = math.sqrt(sum(x * x for x in vec))
        if norm > 0.0:
            vec = [x / norm for x in vec]
        return vec

    def embed_documents(self, texts: list[str]) -> list[list[float]]:
        return [self._embed_one(t) for t in texts]

    def embed_query(self, text: str) -> list[float]:
        return self._embed_one(text)


def _collection_name_for_doc(document: SourceDocument) -> str:
    seed = f"{document.source_kind}:{document.source_ref or document.title}:{len(document.text)}"
    digest = hashlib.sha256(seed.encode("utf-8")).hexdigest()[:16]
    return f"lsc_{digest}"


def index_and_retrieve_chunks(
    document: SourceDocument,
    chroma_dir: Path,
    query: str | None = None,
    top_k: int = DEFAULT_TOP_K,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,) -> list[Document]:
    """Persist document chunks in local Chroma and return top-k matching Documents."""
    chunks = split_document_text(
        document.text,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    if not chunks:
        return []

    chroma_dir.mkdir(parents=True, exist_ok=True)
    docs = [
        Document(
            page_content=chunk,
            metadata={
                "title": document.title,
                "source_kind": document.source_kind,
                "chunk_index": i,
            },
        )
        for i, chunk in enumerate(chunks)
    ]

    vectorstore = Chroma(
        collection_name=_collection_name_for_doc(document),
        embedding_function=LocalTokenHashEmbeddings(),
        persist_directory=str(chroma_dir),
    )
    vectorstore.add_documents(docs)

    effective_query = (query or "").strip() or f"{document.title}: core concepts, definitions, and key points"
    k = min(max(1, top_k), len(docs))
    return vectorstore.similarity_search(effective_query, k=k)


def run_vector_fallback_pipeline(
    document: SourceDocument,
    settings: Settings,
    query: str | None = None,
    top_k: int = DEFAULT_TOP_K,
    temperature: float = 0.2,) -> StudyBundle:
    """Retrieve top-k chunks from local Chroma and synthesize a StudyBundle."""
    retrieved = index_and_retrieve_chunks(
        document=document,
        chroma_dir=settings.chroma_dir,
        query=query,
        top_k=top_k,
    )
    excerpts = "\n\n---\n\n".join(
        f"[Excerpt {i + 1} | Chunk {d.metadata.get('chunk_index', '?')}]\n{d.page_content}"
        for i, d in enumerate(retrieved)
    )
    effective_query = (query or "").strip() or f"{document.title}: key concepts and summary"

    llm = create_groq_llm(settings=settings, temperature=temperature)
    chain = (
        ChatPromptTemplate.from_messages(
            [
                ("system", RETRIEVAL_SYSTEM_PROMPT),
                ("human", RETRIEVAL_USER_PROMPT),
            ]
        )
        | llm.with_structured_output(StudyBundle)
    )
    result = chain.invoke(
        {
            "title": document.title,
            "source_kind": document.source_kind,
            "query": effective_query,
            "excerpts": excerpts,
        }
    )
    if isinstance(result, StudyBundle):
        return result
    return StudyBundle.model_validate(result)