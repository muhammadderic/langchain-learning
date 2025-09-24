from dataclasses import dataclass
import os

from dotenv import load_dotenv

DEFAULT_GROQ_MODEL: str = "openai/gpt-oss-20b"


@dataclass(frozen=True)
class Settings:
    """Typed runtime configuration for the receipt parser application."""

    groq_api_key: str
    groq_model: str = DEFAULT_GROQ_MODEL


def get_settings(env_file: str | None = None) -> Settings:
    """Load environment variables and return validated application settings.

    Raises:
        ValueError: If GROQ_API_KEY is missing or blank.
    """
    load_dotenv(dotenv_path=env_file, override=False)

    api_key = (os.getenv("GROQ_API_KEY") or "").strip()
    if not api_key:
        raise ValueError(
            "Missing GROQ_API_KEY. Add it to your .env file or environment before running."
        )

    configured_model = (os.getenv("GROQ_MODEL") or DEFAULT_GROQ_MODEL).strip()
    model_name = configured_model or DEFAULT_GROQ_MODEL

    return Settings(
        groq_api_key=api_key,
        groq_model=model_name,
    )