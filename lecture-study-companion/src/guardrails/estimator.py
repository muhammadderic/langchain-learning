"""Token estimation helpers for source text and budget calculations."""

from __future__ import annotations

DEFAULT_CHARS_PER_TOKEN = 4


def estimate_tokens(text: str, chars_per_token: int = DEFAULT_CHARS_PER_TOKEN) -> int:
    """Estimate token count for a text payload using a conservative char ratio.

    Args:
        text: Input string to measure.
        chars_per_token: Approximate characters per token (must be >= 1).

    Returns:
        Non-negative estimated token count.
    """
    if chars_per_token < 1:
        raise ValueError("chars_per_token must be at least 1.")
    stripped = text.strip()
    if not stripped:
        return 0
    return max(1, (len(stripped) + chars_per_token - 1) // chars_per_token)