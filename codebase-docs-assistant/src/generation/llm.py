from langchain_groq import ChatGroq

from src.config import Settings


def build_chat_model(
    settings: Settings,
    *,
    temperature: float = 0.1,
    max_retries: int = 2,) -> ChatGroq:
    """Create a configured ChatGroq client from validated Settings."""
    return ChatGroq(
        model=settings.groq_model,
        api_key=settings.groq_api_key,
        temperature=temperature,
        max_retries=max_retries,
    )