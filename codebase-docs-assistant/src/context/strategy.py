from dataclasses import dataclass
from typing import Literal

from src.context.tokens import TokenBudget

GenerationStrategy = Literal["full_context", "chroma_retrieval", "map_reduce"]
TaskMode = Literal["readme", "walkthrough"]


@dataclass(frozen=True)
class StrategyDecision:
    """Routing decision produced by the context-budget guardrail."""

    strategy: GenerationStrategy
    budget: TokenBudget
    reason: str


def select_generation_strategy(
    budget: TokenBudget,
    *,
    task_mode: TaskMode = "readme",
    prefer_retrieval_on_overflow: bool = False,) -> StrategyDecision:
    """Choose full-context, Chroma retrieval, or map-reduce based on token budget."""
    if budget.is_within_budget:
        return StrategyDecision(
            strategy="full_context",
            budget=budget,
            reason=(
                f"Selection ({budget.estimated_input_tokens:,} tokens) fits within "
                f"available budget ({budget.max_input_budget:,} tokens after "
                f"{budget.headroom_tokens:,}-token headroom)."
            ),
        )

    overflow_tokens = budget.estimated_input_tokens - budget.max_input_budget

    if prefer_retrieval_on_overflow or task_mode == "walkthrough":
        return StrategyDecision(
            strategy="chroma_retrieval",
            budget=budget,
            reason=(
                f"Selection exceeds available budget by {overflow_tokens:,} tokens; "
                "routing to Chroma chunk retrieval for targeted module/code lookup."
            ),
        )

    return StrategyDecision(
        strategy="map_reduce",
        budget=budget,
        reason=(
            f"Selection exceeds available budget by {overflow_tokens:,} tokens; "
            "routing to map-reduce summarization for broad repository/README coverage."
        ),
    )