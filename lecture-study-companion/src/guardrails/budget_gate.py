"""Token budget guardrails, >100K confirmation state, and routing plan logic."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from src.config.settings import Settings
from src.guardrails.estimator import estimate_tokens

RouteStrategy = Literal["full_context", "map_reduce", "vector_fallback"]


@dataclass(frozen=True)
class BudgetGateState:
    """Snapshot of user token budget and >100K confirmation status."""

    requested_budget: int
    effective_budget: int
    requires_confirmation: bool
    high_token_confirmed: bool
    snapped_back: bool
    net_input_capacity: int


@dataclass(frozen=True)
class RoutingPlan:
    """Deterministic execution plan computed from input tokens and budget state."""

    estimated_input_tokens: int
    net_input_capacity: int
    effective_budget: int
    requires_confirmation: bool
    snapped_back: bool
    strategy: RouteStrategy
    reason: str


def evaluate_budget_gate(
    requested_budget: int,
    high_token_confirmed: bool,
    settings: Settings,) -> BudgetGateState:
    """Clamp budget to valid bounds and enforce the >100K confirmation gate.

    If requested_budget exceeds settings.high_token_threshold (100K) without
    explicit confirmation, effective_budget snaps back to settings.default_budget (25K).
    """
    clamped_requested = max(settings.min_budget, min(requested_budget, settings.max_budget))
    requires_confirmation = clamped_requested > settings.high_token_threshold

    if requires_confirmation and not high_token_confirmed:
        effective_budget = settings.default_budget
        snapped_back = True
    else:
        effective_budget = clamped_requested
        snapped_back = False

    net_input_capacity = settings.max_safe_input_tokens(effective_budget)

    return BudgetGateState(
        requested_budget=clamped_requested,
        effective_budget=effective_budget,
        requires_confirmation=requires_confirmation,
        high_token_confirmed=high_token_confirmed,
        snapped_back=snapped_back,
        net_input_capacity=net_input_capacity,
    )


def build_routing_plan(
    text: str,
    requested_budget: int,
    high_token_confirmed: bool,
    settings: Settings,
    oversized_strategy: Literal["map_reduce", "vector_fallback"] = "map_reduce",
    chars_per_token: int = 4,) -> RoutingPlan:
    """Compute token estimate and select full-context vs. oversized fallback route."""
    gate = evaluate_budget_gate(
        requested_budget=requested_budget,
        high_token_confirmed=high_token_confirmed,
        settings=settings,
    )
    estimated_tokens = estimate_tokens(text, chars_per_token=chars_per_token)

    if estimated_tokens <= gate.net_input_capacity:
        strategy: RouteStrategy = "full_context"
        reason = (
            f"Estimated {estimated_tokens:,} tokens fits within net input capacity "
            f"({gate.net_input_capacity:,} tokens after {settings.total_reserved_headroom:,} "
            f"reserved headroom tokens)."
        )
    else:
        strategy = oversized_strategy
        reason = (
            f"Estimated {estimated_tokens:,} tokens exceeds net input capacity "
            f"({gate.net_input_capacity:,} tokens); routing to {oversized_strategy}."
        )

    return RoutingPlan(
        estimated_input_tokens=estimated_tokens,
        net_input_capacity=gate.net_input_capacity,
        effective_budget=gate.effective_budget,
        requires_confirmation=gate.requires_confirmation,
        snapped_back=gate.snapped_back,
        strategy=strategy,
        reason=reason,
    )