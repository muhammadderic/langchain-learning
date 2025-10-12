"""Single-pass full-context LangChain pipeline for inputs within budget."""

from __future__ import annotations

from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq

from src.config.settings import Settings
from src.ingestion.base import SourceDocument
from src.pipelines.schemas import StudyBundle

SYSTEM_PROMPT = """You are a precise academic study assistant.
Given lecture notes, an article, or a transcript, produce a thorough, faithful study bundle.
Rules:
- Ground every claim, definition, and answer strictly in the provided source material.
- Do not invent facts or external details not supported by the text.
- Keep definitions clear and flashcards focused on active recall."""

USER_PROMPT = """Source Title: {title}
Source Type: {source_kind}

Source Material:
{source_text}"""


def create_groq_llm(settings: Settings, temperature: float = 0.2) -> ChatGroq:
    """Instantiate a ChatGroq client configured from Settings."""
    if not settings.groq_api_key:
        raise ValueError(
            "GROQ_API_KEY is missing. Set it in .env before running LLM pipelines."
        )
    return ChatGroq(
        model=settings.model_name,
        api_key=settings.groq_api_key,
        temperature=temperature,
        max_tokens=settings.completion_headroom,
    )


def build_full_context_chain(settings: Settings, temperature: float = 0.2):
    """Construct a runnable LangChain chain returning a validated StudyBundle."""
    llm = create_groq_llm(settings=settings, temperature=temperature)
    structured_llm = llm.with_structured_output(StudyBundle)
    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", SYSTEM_PROMPT),
            ("human", USER_PROMPT),
        ]
    )
    return prompt | structured_llm


def run_full_context_pipeline(
    document: SourceDocument,
    settings: Settings,
    temperature: float = 0.2,) -> StudyBundle:
    """Execute a single-pass full-context chain for a normalized SourceDocument."""
    chain = build_full_context_chain(settings=settings, temperature=temperature)
    result = chain.invoke(
        {
            "title": document.title,
            "source_kind": document.source_kind,
            "source_text": document.text,
        }
    )
    if isinstance(result, StudyBundle):
        return result
    return StudyBundle.model_validate(result)