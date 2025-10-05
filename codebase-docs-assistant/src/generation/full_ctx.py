from dataclasses import dataclass

from langchain_core.documents import Document
from langchain_core.language_models.chat_models import BaseChatModel
from langchain_core.output_parsers import StrOutputParser
from langchain_core.runnables import Runnable

from src.context.strategy import TaskMode
from src.context.tokens import estimate_text_tokens
from src.generation.prompts import format_documents_for_context, get_generation_prompt


@dataclass(frozen=True)
class GenerationResult:
    """Output produced by a repository documentation or walkthrough run."""

    markdown: str
    strategy: str
    task_mode: TaskMode
    prompt_tokens_estimate: int


def build_full_context_chain(
    llm: BaseChatModel,
    task_mode: TaskMode = "readme",) -> Runnable:
    """Compose an LCEL chain: prompt -> chat model -> string output parser."""
    prompt = get_generation_prompt(task_mode)
    return prompt | llm | StrOutputParser()


def generate_full_context(
    documents: list[Document],
    llm: BaseChatModel,
    *,
    task_mode: TaskMode = "readme",
    focus: str = "General module architecture and key execution flow",) -> GenerationResult:
    """Generate Markdown documentation directly from within-budget documents."""
    if not documents:
        raise ValueError("Cannot generate documentation from an empty document list.")

    formatted_context = format_documents_for_context(documents)
    chain = build_full_context_chain(llm, task_mode=task_mode)

    payload = (
        {"context": formatted_context}
        if task_mode == "readme"
        else {"context": formatted_context, "focus": focus.strip() or "General module flow"}
    )

    prompt = get_generation_prompt(task_mode)
    rendered_messages = prompt.format_messages(**payload)
    rendered_text = "\n".join(str(msg.content) for msg in rendered_messages)
    prompt_tokens = estimate_text_tokens(rendered_text, llm=llm)

    markdown_output = chain.invoke(payload)

    return GenerationResult(
        markdown=str(markdown_output).strip(),
        strategy="full_context",
        task_mode=task_mode,
        prompt_tokens_estimate=prompt_tokens,
    )