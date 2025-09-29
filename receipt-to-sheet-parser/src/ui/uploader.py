from streamlit.runtime.uploaded_file_manager import UploadedFile
import streamlit as st


def render_uploader() -> tuple[list[UploadedFile], bool]:
    """Render the multi-PDF upload widget and extraction trigger button.

    Returns:
        A tuple of (uploaded_files, parse_clicked).
    """
    st.subheader("1. Upload Digital Receipt / Invoice PDFs")
    uploaded_files = st.file_uploader(
        "Select one or more digital text-based PDF files",
        type=["pdf"],
        accept_multiple_files=True,
        help="Only digital PDFs with selectable text are supported (scanned images/OCR are out of scope).",
    )

    if uploaded_files:
        with st.expander(f"Selected files ({len(uploaded_files)})", expanded=False):
            for file in uploaded_files:
                size_kb = file.size / 1024
                st.write(f"- **{file.name}** ({size_kb:.1f} KB)")

    parse_clicked = st.button(
        "Extract Structured Data",
        type="primary",
        disabled=not bool(uploaded_files),
        use_container_width=True,
    )

    return uploaded_files or [], parse_clicked


def render_raw_text_previews(extracted_texts: dict[str, str]) -> None:
    """Display collapsible raw PDF text previews for debugging and verification."""
    if not extracted_texts:
        return

    with st.expander("Preview Extracted PDF Text", expanded=False):
        selected_file = st.selectbox(
            "Choose a parsed file to inspect raw text",
            options=list(extracted_texts.keys()),
            key="raw_text_preview_selector",
        )
        if selected_file:
            st.text_area(
                label=f"Raw text from {selected_file}",
                value=extracted_texts[selected_file],
                height=220,
                disabled=True,
            )