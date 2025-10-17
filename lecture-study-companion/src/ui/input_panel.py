"""Input panel for pasted notes or yt-dlp transcript URLs and route preview."""

from __future__ import annotations

from dataclasses import dataclass

import streamlit as st

from src.config.settings import Settings
from src.guardrails.budget_gate import RoutingPlan, build_routing_plan
from src.ingestion.base import SourceDocument
from src.ingestion.text_source import TextSourceLoader
from src.ingestion.youtube_source import YouTubeTranscriptLoader
from src.pipelines.router import OversizedStrategy


@dataclass(frozen=True)
class InputPanelOutcome:
    """Result of input rendering and optional 'Generate Study Material' submission."""

    submitted: bool
    document: SourceDocument | None
    plan: RoutingPlan | None
    retrieval_query: str | None
    error_message: str | None = None


def render_input_panel(
    settings: Settings,
    requested_budget: int,
    high_token_confirmed: bool,
    oversized_strategy: OversizedStrategy,
    active_document: SourceDocument | None,) -> InputPanelOutcome:
    """Render source input tabs, live routing preview, and generation trigger."""
    st.subheader("1. Source Material")
    source_tab = st.radio(
        "Choose input source:",
        options=("Pasted Notes / Text", "Video / Audio URL (yt-dlp)"),
        horizontal=True,
        key="source_mode_radio",
    )

    loaded_doc: SourceDocument | None = None
    load_error: str | None = None

    if source_tab == "Pasted Notes / Text":
        title_input = st.text_input(
            "Title (optional)",
            value=st.session_state.get("draft_title", ""),
            placeholder="e.g., Lecture 5: Attention & Transformers",
            key="draft_title",
        )
        raw_text = st.text_area(
            "Paste lecture notes, article text, or transcript",
            height=220,
            placeholder="Paste your study text here...",
            key="draft_text",
        )
        if raw_text.strip():
            try:
                loaded_doc = TextSourceLoader(raw_text=raw_text, title=title_input).load()
            except ValueError as exc:
                load_error = str(exc)
    else:
        url_input = st.text_input(
            "Video / Audio URL",
            placeholder="https://www.youtube.com/watch?v=...",
            key="draft_url",
        )
        fetch_clicked = st.button("Fetch Transcript via yt-dlp", key="fetch_yt_btn")
        if fetch_clicked:
            try:
                with st.spinner("Extracting captions via yt-dlp..."):
                    doc = YouTubeTranscriptLoader(url=url_input).load()
                st.session_state["fetched_yt_doc"] = doc
            except Exception as exc:
                load_error = f"Transcript extraction failed: {exc}"

        loaded_doc = st.session_state.get("fetched_yt_doc")
        if isinstance(loaded_doc, SourceDocument) and loaded_doc.source_kind == "youtube":
            st.success(f"Loaded transcript: **{loaded_doc.title}** ({loaded_doc.word_count:,} words)")

    preview_doc = loaded_doc or active_document
    preview_plan: RoutingPlan | None = None
    if preview_doc is not None:
        preview_plan = build_routing_plan(
            text=preview_doc.text,
            requested_budget=requested_budget,
            high_token_confirmed=high_token_confirmed,
            settings=settings,
            oversized_strategy=oversized_strategy,
        )
        c1, c2, c3 = st.columns(3)
        c1.metric("Estimated Tokens", f"{preview_plan.estimated_input_tokens:,}")
        c2.metric("Net Capacity", f"{preview_plan.net_input_capacity:,}")
        c3.metric("Planned Route", preview_plan.strategy)
        st.caption(preview_plan.reason)

    retrieval_query: str | None = None
    if oversized_strategy == "vector_fallback":
        retrieval_query = st.text_input(
            "Chroma retrieval focus query (optional)",
            placeholder="e.g., key algorithms, definitions, and exam topics",
            key="retrieval_query_input",
        ).strip() or None

    generate_clicked = st.button(
        "Generate Study Bundle",
        type="primary",
        disabled=(loaded_doc is None and active_document is None),
        key="generate_bundle_btn",
    )

    if load_error:
        st.error(load_error)

    return InputPanelOutcome(
        submitted=bool(generate_clicked),
        document=loaded_doc or active_document,
        plan=preview_plan,
        retrieval_query=retrieval_query,
        error_message=load_error,
    )