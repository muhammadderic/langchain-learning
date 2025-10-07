import streamlit as st

from src.context.strategy import StrategyDecision
from src.context.tokens import TokenBudget


def render_metrics(budget: TokenBudget, decision: StrategyDecision) -> None:
    """Render live token-usage/limit indicators and the active strategy badge."""
    col1, col2, col3 = st.columns(3)

    with col1:
        st.metric(
            label="Estimated Input Tokens",
            value=f"{budget.estimated_input_tokens:,}",
            delta=f"{budget.remaining_tokens:,} remaining",
        )

    with col2:
        st.metric(
            label="Usable Budget (After Headroom)",
            value=f"{budget.max_input_budget:,}",
            help=f"Context window: {budget.context_window:,} | Reserved headroom: {budget.headroom_tokens:,}",
        )

    with col3:
        st.metric(
            label="Active Strategy",
            value=decision.strategy,
        )

    clamped_ratio = min(max(budget.usage_ratio, 0.0), 1.0)
    st.progress(
        clamped_ratio,
        text=f"Budget utilization: {budget.usage_ratio * 100:.1f}% of {budget.max_input_budget:,} usable tokens",
    )

    st.info(decision.reason)