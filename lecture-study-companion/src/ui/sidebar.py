"""Sidebar controls for token budget, >100K guardrails, route preference, and history."""

from __future__ import annotations

from dataclasses import dataclass

import streamlit as st

from src.config.settings import Settings
from src.guardrails.budget_gate import evaluate_budget_gate
from src.persistence.repository import SessionSummaryRecord
from src.pipelines.router import OversizedStrategy


@dataclass(frozen=True)
class SidebarState:
    """Resolved budget, guardrail confirmation, route, and selected history session."""

    requested_budget: int
    effective_budget: int
    net_input_capacity: int
    requires_confirmation: bool
    high_token_confirmed: bool
    snapped_back: bool
    oversized_strategy: OversizedStrategy
    selected_session_id: int | None


def render_sidebar(
    settings: Settings,
    recent_sessions: list[SessionSummaryRecord],) -> SidebarState:
    """Render sidebar budget guardrails and history selector, handling >100K snap-back."""
    st.sidebar.header("Budget & Guardrails")
    st.sidebar.caption(f"Model: `{settings.model_name}` ({settings.context_window:,} ctx)")

    if st.session_state.get("snap_back_notice"):
        st.sidebar.warning(
            f"Budget above {settings.high_token_threshold:,} tokens requires confirmation. "
            f"Snapped back to {settings.default_budget:,} tokens."
        )
        st.session_state["snap_back_notice"] = False

    st.sidebar.markdown("**Quick Presets**")
    preset_cols = st.sidebar.columns(3)
    for idx, preset in enumerate(settings.token_presets):
        col = preset_cols[idx % 3]
        label = f"{preset // 1_000}K" if preset < 100_000 else f"{round(preset / 1_000)}K"
        if col.button(label, key=f"preset_{preset}", use_container_width=True):
            st.session_state["budget_slider"] = preset
            if preset <= settings.high_token_threshold:
                st.session_state["high_token_confirm"] = False
            st.rerun()

    requested_budget = int(
        st.sidebar.slider(
            "Token Budget",
            min_value=settings.min_budget,
            max_value=settings.max_budget,
            value=int(st.session_state.get("budget_slider", settings.default_budget)),
            step=1_000,
            key="budget_slider",
        )
    )

    requires_confirm = requested_budget > settings.high_token_threshold
    high_token_confirmed = bool(
        st.sidebar.checkbox(
            f"Confirm budget > {settings.high_token_threshold:,} tokens",
            value=bool(st.session_state.get("high_token_confirm", False)),
            key="high_token_confirm",
            disabled=not requires_confirm,
            help="Explicitly confirm high-context usage above 100K tokens.",
        )
    )

    gate = evaluate_budget_gate(
        requested_budget=requested_budget,
        high_token_confirmed=high_token_confirmed,
        settings=settings,
    )

    if gate.snapped_back:
        st.session_state["budget_slider"] = settings.default_budget
        st.session_state["high_token_confirm"] = False
        st.session_state["snap_back_notice"] = True
        st.rerun()

    st.sidebar.metric("Effective Budget", f"{gate.effective_budget:,}")
    st.sidebar.metric("Net Input Capacity", f"{gate.net_input_capacity:,}")
    st.sidebar.caption(
        f"Reserved headroom: {settings.total_reserved_headroom:,} tokens "
        f"({settings.system_headroom:,} sys + {settings.completion_headroom:,} out)"
    )

    st.sidebar.divider()
    st.sidebar.subheader("Oversized Fallback Route")
    oversized_strategy: OversizedStrategy = st.sidebar.radio(
        "When input exceeds net capacity:",
        options=("map_reduce", "vector_fallback"),
        format_func=lambda mode: (
            "Map-Reduce (broad coverage)"
            if mode == "map_reduce"
            else "Chroma Top-K (fast retrieval)"
        ),
        key="oversized_strategy",
    )

    st.sidebar.divider()
    st.sidebar.subheader("Saved Study Sessions")
    selected_session_id: int | None = None
    if not recent_sessions:
        st.sidebar.caption("No saved SQLite sessions yet.")
    else:
        session_map = {
            f"#{s.id} · {s.title[:28]} ({s.route_strategy})": s.id
            for s in recent_sessions
        }
        labels = ["-- Active / New --", *session_map.keys()]
        chosen = st.sidebar.selectbox("Load from SQLite", options=labels, key="history_selector")
        if chosen != "-- Active / New --":
            selected_session_id = session_map[chosen]

    return SidebarState(
        requested_budget=gate.requested_budget,
        effective_budget=gate.effective_budget,
        net_input_capacity=gate.net_input_capacity,
        requires_confirmation=gate.requires_confirmation,
        high_token_confirmed=gate.high_token_confirmed,
        snapped_back=gate.snapped_back,
        oversized_strategy=oversized_strategy,
        selected_session_id=selected_session_id,
    )