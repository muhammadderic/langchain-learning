from pathlib import Path
from typing import Sequence

from langchain_chroma import Chroma
from langchain_core.documents import Document
from langchain_core.embeddings import Embeddings, DeterministicFakeEmbedding
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.output_parsers import StrOutputParser
from langchain_core.vectorstores import VectorStoreRetriever
from langchain_text_splitters import RecursiveCharacterTextSplitter

from src.context.strategy import TaskMode
from src.context.tokens import estimate_text_tokens
from src.generation.full_ctx import GenerationResult
from src.generation.prompts import format_documents_for_context, get_generation_prompt

DEFAULT_CHUNK_SIZE: int = 1_200
DEFAULT_CHUNK_OVERLAP: int = 150
DEFAULT_TOP_K: int = 6
DEFAULT_EMBEDDING_DIM: int = 256


def build_default_embeddings(
    *,
    size: int = DEFAULT_EMBEDDING_DIM,) -> Embeddings:
    """Return a free, zero-external-API Embeddings instance for local Chroma indexing."""
    return DeterministicFakeEmbedding(size=size)


def split_documents_for_retrieval(
    documents: Sequence[Document],
    *,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,) -> list[Document]:
    """Split repository Documents into overlapping chunks while preserving metadata."""
    if not documents:
        return []

    splitter = RecursiveCharacterTextSplitter(
        chunk_size=max(chunk_size, 100),
        chunk_overlap=max(min(chunk_overlap, chunk_size // 2), 0),
        separators=["\n\nclass ", "\n\ndef ", "\n\n", "\n", " ", ""],
    )
    return splitter.split_documents(list(documents))


def build_chroma_retriever(
    documents: Sequence[Document],
    *,
    embeddings: Embeddings | None = None,
    collection_name: str = "repo_chunks",
    persist_directory: str | Path | None = None,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
    top_k: int = DEFAULT_TOP_K,) -> VectorStoreRetriever:
    """Index split repository chunks into a local Chroma vector store and return a retriever."""
    chunks = split_documents_for_retrieval(
        documents,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    if not chunks:
        raise ValueError("Cannot build Chroma retriever from empty or non-splittable documents.")

    embedder = embeddings or build_default_embeddings()
    persist_path = str(Path(persist_directory)) if persist_directory is not None else None

    vectorstore = Chroma.from_documents(
        documents=chunks,
        embedding=embedder,
        collection_name=collection_name,
        persist_directory=persist_path,
    )
    return vectorstore.as_retriever(search_kwargs={"k": max(top_k, 1)})


def generate_with_retrieval(
    documents: Sequence[Document],
    llm: BaseChatModel,
    *,
    task_mode: TaskMode = "walkthrough",
    focus: str = "Core modules, public entry points, data flow, and setup",
    embeddings: Embeddings | None = None,
    top_k: int = DEFAULT_TOP_K,
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,) -> GenerationResult:
    """Retrieve relevant chunks via Chroma and generate Markdown documentation/walkthrough."""
    if not documents:
        raise ValueError("Cannot generate documentation from an empty document list.")

    query = (focus or "").strip() or "Core modules, architecture, entry points, and usage"
    retriever = build_chroma_retriever(
        documents,
        embeddings=embeddings,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
        top_k=top_k,
    )
    retrieved_docs = retriever.invoke(query)
    formatted_context = format_documents_for_context(retrieved_docs)

    prompt = get_generation_prompt(task_mode)
    payload = (
        {"context": formatted_context}
        if task_mode == "readme"
        else {"context": formatted_context, "focus": query}
    )

    rendered_messages = prompt.format_messages(**payload)
    rendered_text = "\n".join(str(msg.content) for msg in rendered_messages)
    prompt_tokens = estimate_text_tokens(rendered_text, llm=llm)

    chain = prompt | llm | StrOutputParser()
    markdown_output = chain.invoke(payload)

    return GenerationResult(
        markdown=str(markdown_output).strip(),
        strategy="chroma_retrieval",
        task_mode=task_mode,
        prompt_tokens_estimate=prompt_tokens,
    )