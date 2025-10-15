"""Adaptive execution router dispatching full-context vs. oversized fallbacks."""

from __future__ import annotations

from dataclasses import dataclass
from typing import Literal

from src.config.settings import Settings
from src.guardrails.budget_gate import RoutingPlan, build_routing_plan
from src.ingestion.base import SourceDocument
from src.pipelines.full_context import run_full_context_pipeline
from src.pipelines.map_reduce import run_map_reduce_pipeline
from src.pipelines.schemas import StudyBundle
from src.pipelines.vector_fallback import DEFAULT_TOP_K, run_vector_fallback_pipeline

OversizedStrategy = Literal["map_reduce", "vector_fallback"]


@dataclass(frozen=True)
class RouteExecutionResult:
    """Output of executing a SourceDocument through the adaptive router."""

    plan: RoutingPlan
    bundle: StudyBundle


def execute_study_route(
    document: SourceDocument,
    requested_budget: int,
    high_token_confirmed: bool,
    settings: Settings,
    oversized_strategy: OversizedStrategy = "map_reduce",
    retrieval_query: str | None = None,
    top_k: int = DEFAULT_TOP_K,
    temperature: float = 0.2,) -> RouteExecutionResult:
    """Plan and execute the appropriate pipeline based on token budget and size."""
    plan = build_routing_plan(
        text=document.text,
        requested_budget=requested_budget,
        high_token_confirmed=high_token_confirmed,
        settings=settings,
        oversized_strategy=oversized_strategy,
    )

    if plan.strategy == "full_context":
        bundle = run_full_context_pipeline(
            document=document,
            settings=settings,
            temperature=temperature,
        )
    elif plan.strategy == "map_reduce":
        bundle = run_map_reduce_pipeline(
            document=document,
            settings=settings,
            temperature=temperature,
        )
    else:
        bundle = run_vector_fallback_pipeline(
            document=document,
            settings=settings,
            query=retrieval_query,
            top_k=top_k,
            temperature=temperature,
        )

    return RouteExecutionResult(plan=plan, bundle=bundle)