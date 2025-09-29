from io import BytesIO

import pandas as pd
import streamlit as st

from receipt_parser.chain import extract_receipt_data
from receipt_parser.config import get_settings
from receipt_parser.exporter import receipts_to_line_items_df, receipts_to_summary_df
from receipt_parser.pdf_reader import PDFExtractionError, extract_text_from_pdf
from receipt_parser.schemas import ReceiptData
from ui.editor import render_editor_and_exports
from ui.uploader import render_raw_text_previews, render_uploader


def _init_session_state() -> None:
    """Initialize in-memory Streamlit session state keys."""
    if "extracted_texts" not in st.session_state:
        st.session_state.extracted_texts = {}
    if "receipts" not in st.session_state:
        st.session_state.receipts = []
    if "source_filenames" not in st.session_state:
        st.session_state.source_filenames = []
    if "line_items_df" not in st.session_state:
        st.session_state.line_items_df = pd.DataFrame()
    if "summary_df" not in st.session_state:
        st.session_state.summary_df = pd.DataFrame()


def main() -> None:
    st.set_page_config(
        page_title="Receipt to Sheet Parser",
        page_icon="🧾",
        layout="wide",
    )
    _init_session_state()

    st.title("🧾 Receipt & Invoice PDF to Spreadsheet Parser")
    st.caption(
        "Extract structured line items from digital PDFs using LangChain + Groq (`openai/gpt-oss-20b`), "
        "verify rows interactively, and export to CSV or Excel."
    )

    try:
        settings = get_settings()
    except ValueError as exc:
        st.error(str(exc))
        st.stop()

    uploaded_files, parse_clicked = render_uploader()

    if parse_clicked and uploaded_files:
        extracted_texts: dict[str, str] = {}
        parsed_receipts: list[ReceiptData] = []
        parsed_filenames: list[str] = []

        with st.spinner("Extracting PDF text and parsing structured receipt data..."):
            for uploaded_file in uploaded_files:
                try:
                    raw_bytes = BytesIO(uploaded_file.getvalue())
                    raw_text = extract_text_from_pdf(raw_bytes)
                    extracted_texts[uploaded_file.name] = raw_text

                    receipt_data = extract_receipt_data(raw_text, settings=settings)
                    parsed_receipts.append(receipt_data)
                    parsed_filenames.append(uploaded_file.name)
                except PDFExtractionError as exc:
                    st.warning(f"Skipped **{uploaded_file.name}**: {exc}")
                except Exception as exc:
                    st.error(f"Failed to parse **{uploaded_file.name}**: {exc}")

        st.session_state.extracted_texts = extracted_texts
        st.session_state.receipts = parsed_receipts
        st.session_state.source_filenames = parsed_filenames
        st.session_state.line_items_df = receipts_to_line_items_df(
            parsed_receipts, parsed_filenames
        )
        st.session_state.summary_df = receipts_to_summary_df(
            parsed_receipts, parsed_filenames
        )

        if parsed_receipts:
            st.success(f"Successfully parsed {len(parsed_receipts)} receipt(s).")

    render_raw_text_previews(st.session_state.extracted_texts)

    if not st.session_state.line_items_df.empty:
        st.divider()
        updated_df = render_editor_and_exports(
            line_items_df=st.session_state.line_items_df,
            summary_df=st.session_state.summary_df,
        )
        st.session_state.line_items_df = updated_df


if __name__ == "__main__":
    main()