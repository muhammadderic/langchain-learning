import streamlit as st

from src.context.strategy import StrategyDecision
from src.context.tokens import TokenBudget


# Thresholds for the token headroom bar. Chosen so the bar signals
# "you're still safe" / "retrieval fallback likely" / "map-reduce incoming".
_WARN_RATIO = 0.70
_OVER_RATIO = 0.90


def _headroom_color_var(ratio: float) -> str:
    """Return the CSS variable for the budget bar fill.

    Status colors are theme-scoped (--status-*) because warm/cream backgrounds
    need different safe/warn/danger hues than white backgrounds to keep
    white-label contrast >= 4.5:1. Values live in themes.py with their ratios.
    """
    if ratio >= _OVER_RATIO:
        return "var(--status-danger)"
    if ratio >= _WARN_RATIO:
        return "var(--status-warn)"
    return "var(--status-safe)"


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

    # Native st.progress can't be recolored per-run, so we render a custom bar
    # that reads our CSS variables for the track and uses a semantic color for
    # the fill. Keeps the same UX as st.progress but themable.
    clamped_ratio = min(max(budget.usage_ratio, 0.0), 1.0)
    fill_pct = clamped_ratio * 100
    color = _headroom_color_var(clamped_ratio)

    st.markdown(
        f"""
        <div class="token-bar-wrap">
          <div class="token-bar-label">
            Budget utilization: {budget.usage_ratio * 100:.1f}% of {budget.max_input_budget:,} usable tokens
          </div>
          <div class="token-bar-track">
            <div class="token-bar-fill" style="width:{fill_pct:.2f}%; background:{color};"></div>
          </div>
        </div>
        """,
        unsafe_allow_html=True,
    )

    st.info(decision.reason)