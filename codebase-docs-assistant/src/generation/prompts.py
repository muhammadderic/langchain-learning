from langchain_core.documents import Document
from langchain_core.prompts import ChatPromptTemplate

from src.context.strategy import TaskMode

README_SYSTEM_PROMPT = """\
You are a senior software engineer writing clear, accurate repository documentation.
Ground every claim strictly in the provided source files. Never invent file paths, CLI commands, \
environment variables, or features that are not present in the context.
Output clean, well-structured GitHub-flavored Markdown suitable for a README.md draft."""

README_HUMAN_PROMPT = """\
Generate a practical `README.md` draft for the repository using the files below.

Include these sections when supported by the code:
- Project Overview
- Key Modules & Architecture
- Setup & Installation
- Usage Examples
- Limitations / Notes

Repository Context:
{context}
"""

WALKTHROUGH_SYSTEM_PROMPT = """\
You are a senior developer mentor creating a clear technical module walkthrough.
Explain how components connect, key functions/classes, control flow, and important edge cases \
strictly based on the provided source files.
Output clean, well-structured Markdown."""

WALKTHROUGH_HUMAN_PROMPT = """\
Create a technical walkthrough for the selected files/modules below.
Focus area / question: {focus}

Include:
- High-Level Role & Responsibilities
- Key Symbols, Data Structures & Control Flow
- Dependencies & Edge Cases to Watch

Source Files:
{context}
"""


def format_documents_for_context(documents: list[Document]) -> str:
    """Render LangChain Documents into a labeled context block for prompts."""
    if not documents:
        return "(No repository files provided.)"

    blocks: list[str] = []
    for doc in documents:
        rel_path = str(doc.metadata.get("relative_path", "unknown_file"))
        ext = str(doc.metadata.get("extension", "")).lstrip(".")
        fence = ext if ext and ext.isalnum() else ""
        blocks.append(
            f"### File: `{rel_path}`\n```{fence}\n{doc.page_content}\n```"
        )
    return "\n\n".join(blocks)


def get_generation_prompt(task_mode: TaskMode) -> ChatPromptTemplate:
    """Return the ChatPromptTemplate for 'readme' or 'walkthrough' generation."""
    if task_mode == "readme":
        return ChatPromptTemplate.from_messages(
            [
                ("system", README_SYSTEM_PROMPT),
                ("human", README_HUMAN_PROMPT),
            ]
        )
    if task_mode == "walkthrough":
        return ChatPromptTemplate.from_messages(
            [
                ("system", WALKTHROUGH_SYSTEM_PROMPT),
                ("human", WALKTHROUGH_HUMAN_PROMPT),
            ]
        )
    raise ValueError(f"Unsupported task_mode: {task_mode!r}")