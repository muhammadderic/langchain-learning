import streamlit as st

from src.config import Settings, get_settings
from src.context.strategy import StrategyDecision, select_generation_strategy
from src.context.tokens import TokenBudget, build_token_budget
from src.generation.full_ctx import GenerationResult, generate_full_context
from src.generation.llm import build_chat_model
from src.generation.map_reduce import generate_map_reduce
from src.generation.retriever import generate_with_retrieval
from src.ui.metrics import render_metrics
from src.ui.preview import render_markdown_preview
from src.ui.sidebar import render_sidebar
from src.ui.themes import DEFAULT_THEME_KEY, THEMES, inject_theme


def main() -> None:
    """Run the Streamlit Repository Documentation & Code-Understanding Assistant."""
    st.set_page_config(
        page_title="Repository Documentation & Code-Understanding Assistant",
        layout="wide",
    )

    # Inject the active theme before any widget renders so the stylesheet
    # applies to every element in this run. DEFAULT_THEME_KEY in themes.py
    # is the single source of truth — no runtime switching.
    inject_theme(THEMES[DEFAULT_THEME_KEY])

    st.title("Repository Documentation & Code-Understanding Assistant")
    st.caption("Powered by LangChain, Groq (`openai/gpt-oss-20b`), Chroma, and Streamlit.")

    st.session_state.setdefault("last_result", None)

    try:
        settings = get_settings()
    except ValueError as exc:
        st.error(str(exc))
        st.stop()

    sidebar_state = render_sidebar(tmp_repos_dir=str(settings.tmp_repos_dir))

    # Build a synthetic chat model reference only when needed for token hooks;
    # build_token_budget falls back cleanly when llm is None.
    budget: TokenBudget = build_token_budget(
        sidebar_state.documents,
        context_window=settings.context_window,
        headroom_tokens=settings.headroom_tokens,
    )
    decision: StrategyDecision = select_generation_strategy(
        budget,
        task_mode=sidebar_state.task_mode,
    )

    render_metrics(budget, decision)

    if sidebar_state.generate_clicked and sidebar_state.documents:
        with st.spinner(f"Running `{decision.strategy}` workflow..."):
            try:
                llm = build_chat_model(settings)
                if decision.strategy == "full_context":
                    result = generate_full_context(
                        sidebar_state.documents,
                        llm,
                        task_mode=sidebar_state.task_mode,
                        focus=sidebar_state.focus,
                    )
                elif decision.strategy == "chroma_retrieval":
                    result = generate_with_retrieval(
                        sidebar_state.documents,
                        llm,
                        task_mode=sidebar_state.task_mode,
                        focus=sidebar_state.focus,
                    )
                else:
                    result = generate_map_reduce(
                        sidebar_state.documents,
                        llm,
                        task_mode=sidebar_state.task_mode,
                        focus=sidebar_state.focus,
                    )
                st.session_state["last_result"] = result
            except Exception as exc:
                st.error(f"Generation failed: {exc}")

    render_markdown_preview(st.session_state["last_result"])


if __name__ == "__main__":
    main()