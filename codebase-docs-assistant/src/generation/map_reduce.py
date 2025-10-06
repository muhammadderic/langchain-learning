from typing import Sequence

from langchain_core.documents import Document
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import Runnable

from src.context.strategy import TaskMode
from src.context.tokens import estimate_text_tokens
from src.generation.full_ctx import GenerationResult
from src.generation.prompts import get_generation_prompt
from src.generation.retriever import (
    DEFAULT_CHUNK_OVERLAP,
    DEFAULT_CHUNK_SIZE,
    split_documents_for_retrieval,
)

MAP_SYSTEM_PROMPT = """\
You are a senior software engineer summarizing a single code or documentation chunk.
Extract factual details strictly from the provided chunk: file path, key classes/functions/types, \
main responsibilities, external dependencies, and notable behavior.
Be concise and structured so multiple chunk summaries can be merged cleanly."""


MAP_HUMAN_PROMPT = """\
Summarize the following chunk from `{relative_path}`:

	```{fence}
	{chunk_content}
	```
"""


def _build_map_prompt() -> ChatPromptTemplate:
    """Create the map prompt using MAP_SYSTEM_PROMPT and a placeholder for your human prompt."""
    human_template = ""  # Add your human prompt template here
    return ChatPromptTemplate.from_messages(
        [
            ("system", MAP_SYSTEM_PROMPT),
            ("human", human_template),
        ]
    )


def build_map_chain(llm: BaseChatModel) -> Runnable:
    """Build an LCEL map chain that summarizes an individual document chunk."""
    map_prompt = _build_map_prompt()
    return map_prompt | llm | StrOutputParser()


def _format_chunk_summaries(summaries: list[tuple[str, str]]) -> str:
    """Combine per-chunk summaries into a single reduced context block."""
    blocks: list[str] = []
    for rel_path, summary in summaries:
        blocks.append(f"### Module / Chunk Summary: `{rel_path}`\n{summary.strip()}")
    return "\n\n".join(blocks)


def generate_map_reduce(
    documents: Sequence[Document],
    llm: BaseChatModel,
    *,
    task_mode: TaskMode = "readme",
    focus: str = "Overall architecture, key modules, setup, and usage",
    chunk_size: int = DEFAULT_CHUNK_SIZE,
    chunk_overlap: int = DEFAULT_CHUNK_OVERLAP,
    max_chunk_summaries: int | None = None,
) -> GenerationResult:
    """Summarize chunks in a map step and synthesize final Markdown in a reduce step."""
    if not documents:
        raise ValueError("Cannot generate documentation from an empty document list.")

    chunks = split_documents_for_retrieval(
        documents,
        chunk_size=chunk_size,
        chunk_overlap=chunk_overlap,
    )
    if not chunks:
        raise ValueError("No chunks produced from input documents.")

    if max_chunk_summaries is not None and max_chunk_summaries > 0:
        chunks = chunks[:max_chunk_summaries]

    map_prompt = _build_map_prompt()
    map_chain = map_prompt | llm | StrOutputParser()

    chunk_summaries: list[tuple[str, str]] = []
    total_estimated_tokens = 0

    for idx, chunk in enumerate(chunks):
        rel_path = str(chunk.metadata.get("relative_path") or f"chunk_{idx}")
        ext = str(chunk.metadata.get("extension", "")).lstrip(".")
        fence = ext if ext and ext.isalnum() else ""

        map_payload = {
            "relative_path": rel_path,
            "fence": fence,
            "chunk_content": chunk.page_content,
        }
        map_rendered = "\n".join(
            str(msg.content) for msg in map_prompt.format_messages(**map_payload)
        )
        total_estimated_tokens += estimate_text_tokens(map_rendered, llm=llm)

        summary_text = str(map_chain.invoke(map_payload)).strip()
        chunk_summaries.append((rel_path, summary_text))

    reduced_context = _format_chunk_summaries(chunk_summaries)
    reduce_prompt = get_generation_prompt(task_mode)
    reduce_payload = (
        {"context": reduced_context}
        if task_mode == "readme"
        else {"context": reduced_context, "focus": focus.strip() or "Overall module flow"}
    )

    reduce_rendered = "\n".join(
        str(msg.content) for msg in reduce_prompt.format_messages(**reduce_payload)
    )
    total_estimated_tokens += estimate_text_tokens(reduce_rendered, llm=llm)

    reduce_chain = reduce_prompt | llm | StrOutputParser()
    final_markdown = str(reduce_chain.invoke(reduce_payload)).strip()

    return GenerationResult(
        markdown=final_markdown,
        strategy="map_reduce",
        task_mode=task_mode,
        prompt_tokens_estimate=total_estimated_tokens,
    )