"""Study output tabs: Summary, Glossary, and interactive Quiz/Flashcard review."""

from __future__ import annotations

import streamlit as st

from src.persistence.repository import FlashcardRecord, StudyRepository
from src.pipelines.schemas import StudyBundle


def render_study_tabs(
    bundle: StudyBundle | None,
    route_strategy: str | None,
    session_id: int | None,
    flashcards: list[FlashcardRecord] | None,
    repository: StudyRepository,) -> None:
    """Render Summary, Glossary, and Quiz/Flashcard tabs for the active study bundle."""
    st.subheader("2. Study Materials")

    if bundle is None:
        st.info("Provide source material on the left and click **Generate Study Bundle**, or select a saved session from the sidebar.")
        return

    meta_parts = [f"**Route:** `{route_strategy or 'full_context'}`"]
    if session_id is not None:
        meta_parts.append(f"**Saved Session ID:** `#{session_id}`")
    st.markdown(" · ".join(meta_parts))

    tab_summary, tab_glossary, tab_cards = st.tabs(
        ["Summary", "Glossary", "Quiz / Flashcard"]
    )

    with tab_summary:
        st.markdown(f"### {bundle.summary.title}")
        st.write(bundle.summary.overview)

        st.markdown("#### Key Takeaways")
        for point in bundle.summary.key_takeaways:
            st.markdown(f"- {point}")

        if bundle.summary.sections:
            st.markdown("#### Outline / Sections")
            for idx, sec in enumerate(bundle.summary.sections, start=1):
                st.markdown(f"{idx}. {sec}")

    with tab_glossary:
        if not bundle.glossary:
            st.caption("No glossary terms were extracted for this session.")
        else:
            search_term = st.text_input(
                "Filter glossary terms",
                placeholder="Type a term or keyword...",
                key="glossary_filter",
            ).strip().lower()
            filtered = [
                item
                for item in bundle.glossary
                if not search_term
                or search_term in item.term.lower()
                or search_term in item.definition.lower()
            ]
            for item in filtered:
                with st.expander(f"**{item.term}**", expanded=False):
                    st.write(item.definition)
                    if item.context_note:
                        st.caption(f"Context: {item.context_note}")

    with tab_cards:
        cards_to_show = flashcards if flashcards else []
        if not cards_to_show and bundle.flashcards:
            st.caption("Unsaved preview cards:")
            for i, card in enumerate(bundle.flashcards, start=1):
                with st.expander(f"Card {i} ({card.difficulty}): {card.question}", expanded=False):
                    if card.hint:
                        st.caption(f"Hint: {card.hint}")
                    st.write(f"**Answer:** {card.answer}")
            return

        if not cards_to_show:
            st.caption("No flashcards or quiz items were generated for this session.")
            return

        for idx, card in enumerate(cards_to_show, start=1):
            header = (
                f"Card {idx} · `{card.difficulty}` · Reviewed {card.review_count}x: "
                f"{card.question}"
            )
            with st.expander(header, expanded=(idx == 1)):
                if card.hint:
                    st.caption(f"Hint: {card.hint}")
                reveal_key = f"reveal_card_{card.id}"
                show_answer = st.checkbox("Reveal Answer", key=reveal_key)
                if show_answer:
                    st.success(card.answer)
                if st.button("Mark Reviewed", key=f"review_btn_{card.id}"):
                    updated = repository.mark_flashcard_reviewed(card.id)
                    if updated is not None:
                        st.session_state["active_flashcards"] = [
                            updated if c.id == updated.id else c for c in cards_to_show
                        ]
                        st.rerun()