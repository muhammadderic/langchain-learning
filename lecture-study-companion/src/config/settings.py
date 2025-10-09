"""Centralized configuration for lecture-study-companion."""

from __future__ import annotations

import os
from dataclasses import dataclass
from pathlib import Path

from dotenv import load_dotenv

PROJECT_ROOT = Path(__file__).resolve().parents[2]
DATA_DIR = PROJECT_ROOT / "data"

MODEL_NAME = "openai/gpt-oss-20b"
MODEL_CONTEXT_WINDOW = 131_072

MIN_TOKEN_BUDGET = 1_000
MAX_TOKEN_BUDGET = MODEL_CONTEXT_WINDOW
DEFAULT_TOKEN_BUDGET = 25_000
HIGH_TOKEN_CONFIRM_THRESHOLD = 100_000

TOKEN_PRESETS: tuple[int, ...] = (1_000, 5_000, 25_000, 50_000, 100_000, 131_072)

DEFAULT_SYSTEM_HEADROOM = 1_500
DEFAULT_COMPLETION_HEADROOM = 4_096


@dataclass(frozen=True)
class Settings:
    """Immutable runtime settings for free-tier Groq and local persistence."""

    groq_api_key: str | None
    model_name: str = MODEL_NAME
    context_window: int = MODEL_CONTEXT_WINDOW
    min_budget: int = MIN_TOKEN_BUDGET
    max_budget: int = MAX_TOKEN_BUDGET
    default_budget: int = DEFAULT_TOKEN_BUDGET
    high_token_threshold: int = HIGH_TOKEN_CONFIRM_THRESHOLD
    token_presets: tuple[int, ...] = TOKEN_PRESETS
    system_headroom: int = DEFAULT_SYSTEM_HEADROOM
    completion_headroom: int = DEFAULT_COMPLETION_HEADROOM
    data_dir: Path = DATA_DIR
    sqlite_path: Path = DATA_DIR / "study_companion.db"
    chroma_dir: Path = DATA_DIR / "chroma"

    @property
    def total_reserved_headroom(self) -> int:
        """Tokens reserved for system prompts and model output before source text."""
        return self.system_headroom + self.completion_headroom

    def max_safe_input_tokens(self, budget: int) -> int:
        """Return non-negative source token capacity after subtracting headroom."""
        clamped = max(self.min_budget, min(budget, self.max_budget))
        return max(0, clamped - self.total_reserved_headroom)


def get_settings(env_path: Path | None = None) -> Settings:
    """Load environment variables from .env and construct a Settings instance."""
    load_dotenv(dotenv_path=env_path or (PROJECT_ROOT / ".env"), override=False)
    DATA_DIR.mkdir(parents=True, exist_ok=True)
    return Settings(groq_api_key=os.getenv("GROQ_API_KEY"))