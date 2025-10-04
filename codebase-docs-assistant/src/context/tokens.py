from dataclasses import dataclass
import math

from langchain_core.documents import Document
from langchain_core.language_models.chat_models import BaseChatModel

DEFAULT_CHARS_PER_TOKEN: float = 3.5
DEFAULT_PER_DOC_OVERHEAD_TOKENS: int = 32


@dataclass(frozen=True)
class TokenBudget:
    """Token allocation and usage summary for a repository or file selection."""

    context_window: int
    headroom_tokens: int
    estimated_input_tokens: int
    per_document_tokens: dict[str, int]

    @property
    def max_input_budget(self) -> int:
        """Maximum tokens allowed for ingested code/docs after reserving headroom."""
        return max(self.context_window - self.headroom_tokens, 0)

    @property
    def remaining_tokens(self) -> int:
        """Remaining tokens inside the active input budget (negative if over budget)."""
        return self.max_input_budget - self.estimated_input_tokens

    @property
    def usage_ratio(self) -> float:
        """Fraction of the usable input budget consumed (0.0 to 1.0+)."""
        if self.max_input_budget <= 0:
            return 1.0 if self.estimated_input_tokens > 0 else 0.0
        return self.estimated_input_tokens / self.max_input_budget

    @property
    def is_within_budget(self) -> bool:
        """Whether the current selection fits inside the dynamic input budget."""
        return self.estimated_input_tokens <= self.max_input_budget


def estimate_text_tokens(
    text: str,
    *,
    llm: BaseChatModel | None = None,
    chars_per_token: float = DEFAULT_CHARS_PER_TOKEN,) -> int:
    """Estimate token count for a text string using the chat model if supported."""
    if not text:
        return 0

    if llm is not None and hasattr(llm, "get_num_tokens"):
        try:
            count = llm.get_num_tokens(text)
            if isinstance(count, int) and count >= 0:
                return count
        except Exception:
            pass

    safe_ratio = chars_per_token if chars_per_token > 0 else DEFAULT_CHARS_PER_TOKEN
    return max(1, math.ceil(len(text) / safe_ratio))


def estimate_document_tokens(
    doc: Document,
    *,
    llm: BaseChatModel | None = None,
    overhead_tokens: int = DEFAULT_PER_DOC_OVERHEAD_TOKENS,) -> int:
    """Estimate tokens for a Document including path/metadata framing overhead."""
    rel_path = str(doc.metadata.get("relative_path", "unknown"))
    header = f"File: {rel_path}\n"
    body_tokens = estimate_text_tokens(doc.page_content, llm=llm)
    header_tokens = estimate_text_tokens(header, llm=llm)
    return header_tokens + body_tokens + max(overhead_tokens, 0)


def build_token_budget(
    documents: list[Document],
    *,
    context_window: int,
    headroom_tokens: int,
    llm: BaseChatModel | None = None,) -> TokenBudget:
    """Compute per-file and aggregate token usage against a dynamic context window."""
    per_doc: dict[str, int] = {}
    total = 0

    for idx, doc in enumerate(documents):
        key = str(doc.metadata.get("relative_path") or f"doc_{idx}")
        doc_tokens = estimate_document_tokens(doc, llm=llm)
        per_doc[key] = per_doc.get(key, 0) + doc_tokens
        total += doc_tokens

    return TokenBudget(
        context_window=max(context_window, 0),
        headroom_tokens=max(headroom_tokens, 0),
        estimated_input_tokens=total,
        per_document_tokens=per_doc,
    )