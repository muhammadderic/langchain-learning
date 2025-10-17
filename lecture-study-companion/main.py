"""Streamlit entry point for lecture-study-companion."""

from __future__ import annotations

import streamlit as st

from src.config.settings import Settings, get_settings
from src.persistence.repository import FlashcardRecord, StudyRepository
from src.pipelines.router import execute_study_route
from src.pipelines.schemas import StudyBundle
from src.ui.input_panel import render_input_panel
from src.ui.sidebar import render_sidebar
from src.ui.study_tabs import render_study_tabs


def _init_session_state(settings: Settings) -> None:
    """Initialize required st.session_state keys on first load."""
    st.session_state.setdefault("budget_slider", settings.default_budget)
    st.session_state.setdefault("high_token_confirm", False)
    st.session_state.setdefault("snap_back_notice", False)
    st.session_state.setdefault("oversized_strategy", "map_reduce")
    st.session_state.setdefault("active_bundle", None)
    st.session_state.setdefault("active_route", None)
    st.session_state.setdefault("active_session_id", None)
    st.session_state.setdefault("active_flashcards", None)
    st.session_state.setdefault("active_document", None)


def main() -> None:
    """Run the lecture-study-companion Streamlit application."""
    st.set_page_config(
        page_title="Lecture Study Companion",
        page_icon="📚",
        layout="wide",
    )

    settings = get_settings()
    _init_session_state(settings)
    repository = StudyRepository(settings.sqlite_path)

    st.title("Lecture Study Companion")
    st.caption(
        "Turn lecture notes, articles, or transcripts into structured summaries, "
        "glossaries, and active-recall flashcards with token-budget guardrails."
    )

    recent_sessions = repository.list_sessions(limit=25)
    sidebar_state = render_sidebar(settings=settings, recent_sessions=recent_sessions)

    # Load a historical SQLite session if selected in the sidebar
    if (
        sidebar_state.selected_session_id is not None
        and st.session_state.get("active_session_id") != sidebar_state.selected_session_id
    ):
        saved = repository.get_session(sidebar_state.selected_session_id)
        if saved is not None:
            st.session_state["active_bundle"] = saved.bundle
            st.session_state["active_route"] = saved.route_strategy
            st.session_state["active_session_id"] = saved.id
            st.session_state["active_flashcards"] = saved.flashcards

    left_col, right_col = st.columns([1.05, 1.35], gap="large")

    with left_col:
        outcome = render_input_panel(
            settings=settings,
            requested_budget=sidebar_state.requested_budget,
            high_token_confirmed=sidebar_state.high_token_confirmed,
            oversized_strategy=sidebar_state.oversized_strategy,
            active_document=st.session_state.get("active_document"),
        )

        if outcome.submitted and outcome.document is not None:
            try:
                with st.spinner("Routing and generating study materials..."):
                    result = execute_study_route(
                        document=outcome.document,
                        requested_budget=sidebar_state.requested_budget,
                        high_token_confirmed=sidebar_state.high_token_confirmed,
                        settings=settings,
                        oversized_strategy=sidebar_state.oversized_strategy,
                        retrieval_query=outcome.retrieval_query,
                    )

                session_id = repository.save_session(
                    document=outcome.document,
                    bundle=result.bundle,
                    route_strategy=result.plan.strategy,
                    estimated_tokens=result.plan.estimated_input_tokens,
                    effective_budget=result.plan.effective_budget,
                )
                loaded_session = repository.get_session(session_id)

                st.session_state["active_document"] = outcome.document
                st.session_state["active_bundle"] = result.bundle
                st.session_state["active_route"] = result.plan.strategy
                st.session_state["active_session_id"] = session_id
                st.session_state["active_flashcards"] = (
                    loaded_session.flashcards if loaded_session else []
                )
                st.rerun()
            except Exception as exc:
                st.error(f"Pipeline execution failed: {exc}")

    with right_col:
        active_bundle: StudyBundle | None = st.session_state.get("active_bundle")
        active_route: str | None = st.session_state.get("active_route")
        active_session_id: int | None = st.session_state.get("active_session_id")
        active_flashcards: list[FlashcardRecord] | None = st.session_state.get("active_flashcards")

        render_study_tabs(
            bundle=active_bundle,
            route_strategy=active_route,
            session_id=active_session_id,
            flashcards=active_flashcards,
            repository=repository,
        )


if __name__ == "__main__":
    main()