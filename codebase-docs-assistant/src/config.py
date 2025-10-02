from dataclasses import dataclass
from pathlib import Path
import os

from dotenv import load_dotenv

DEFAULT_GROQ_MODEL: str = "openai/gpt-oss-20b"
DEFAULT_CONTEXT_WINDOW: int = 131_072
DEFAULT_HEADROOM_TOKENS: int = 16_384
DEFAULT_TMP_REPOS_DIR: Path = Path("tmp_repos")


def _parse_int_env(name: str, default: int) -> int:
    """Parse a positive integer environment variable with fallback to default."""
    raw = (os.getenv(name) or "").strip()
    if not raw:
        return default
    try:
        value = int(raw)
        return value if value > 0 else default
    except ValueError:
        return default


@dataclass(frozen=True)
class Settings:
    """Typed runtime configuration for the repository documentation assistant."""

    groq_api_key: str
    groq_model: str = DEFAULT_GROQ_MODEL
    context_window: int = DEFAULT_CONTEXT_WINDOW
    headroom_tokens: int = DEFAULT_HEADROOM_TOKENS
    tmp_repos_dir: Path = DEFAULT_TMP_REPOS_DIR

    @property
    def available_input_tokens(self) -> int:
        """Token budget remaining after reserving prompt and response headroom."""
        return max(self.context_window - self.headroom_tokens, 0)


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
        context_window=_parse_int_env("GROQ_CONTEXT_WINDOW", DEFAULT_CONTEXT_WINDOW),
        headroom_tokens=_parse_int_env("GROQ_HEADROOM_TOKENS", DEFAULT_HEADROOM_TOKENS),
    )