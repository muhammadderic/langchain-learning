import streamlit as st

from src.generation.full_ctx import GenerationResult


def render_markdown_preview(result: GenerationResult | None) -> None:
    """Render generated Markdown via st.code and provide a st.download_button."""
    if result is None:
        st.caption("Select files in the sidebar and click **Generate Markdown** to create output.")
        return

    filename = "README_draft.md" if result.task_mode == "readme" else "module_walkthrough.md"

    st.subheader("Generated Markdown Preview")
    st.caption(
        f"Strategy used: `{result.strategy}` | Mode: `{result.task_mode}` | "
        f"Estimated prompt tokens: `{result.prompt_tokens_estimate:,}`"
    )

    st.download_button(
        label=f"Download {filename}",
        data=result.markdown,
        file_name=filename,
        mime="text/markdown",
    )

    # Wrap st.code in a card container so the Markdown reads as a document
    # surface rather than a raw dump. Styling comes from --code-bg and
    # --border-strong, so it adapts to whichever theme DEFAULT_THEME_KEY selects.
    st.markdown('<div class="md-preview-card">', unsafe_allow_html=True)
    st.code(result.markdown, language="markdown")
    st.markdown("</div>", unsafe_allow_html=True)