import pandas as pd
import streamlit as st

from receipt_parser.exporter import dataframe_to_csv_bytes, dataframe_to_excel_bytes


def render_editor_and_exports(
    line_items_df: pd.DataFrame,
    summary_df: pd.DataFrame,) -> pd.DataFrame:
    """Render the interactive data editor and CSV/XLSX download buttons.

    Args:
        line_items_df: Current line-item DataFrame stored in session state.
        summary_df: Receipt-level summary DataFrame for multi-sheet Excel export.

    Returns:
        The updated DataFrame reflecting any user edits in `st.data_editor`.
    """
    st.subheader("2. Inspect & Edit Extracted Line Items")
    st.caption("Double-click any cell to correct values, or add/remove rows before exporting.")

    edited_df = st.data_editor(
        line_items_df,
        num_rows="dynamic",
        use_container_width=True,
        key="receipt_line_items_editor",
        column_config={
            "source_file": st.column_config.TextColumn("Source File"),
            "vendor_name": st.column_config.TextColumn("Vendor"),
            "receipt_number": st.column_config.TextColumn("Receipt #"),
            "transaction_date": st.column_config.TextColumn("Date (YYYY-MM-DD)"),
            "currency": st.column_config.TextColumn("Currency", max_chars=3),
            "payment_method": st.column_config.TextColumn("Payment Method"),
            "line_number": st.column_config.NumberColumn("Line #", step=1),
            "description": st.column_config.TextColumn("Description"),
            "quantity": st.column_config.NumberColumn("Qty", min_value=0.0, format="%.2f"),
            "unit_price": st.column_config.NumberColumn("Unit Price", min_value=0.0, format="%.2f"),
            "line_total": st.column_config.NumberColumn("Line Total", format="%.2f"),
            "receipt_subtotal": st.column_config.NumberColumn("Receipt Subtotal", format="%.2f"),
            "receipt_tax": st.column_config.NumberColumn("Receipt Tax", format="%.2f"),
            "receipt_total": st.column_config.NumberColumn("Receipt Total", format="%.2f"),
        },
    )

    st.subheader("3. Export Clean Spreadsheet")
    col_csv, col_xlsx = st.columns(2)

    csv_bytes = dataframe_to_csv_bytes(edited_df)
    xlsx_bytes = dataframe_to_excel_bytes(edited_df, summary_df=summary_df)

    with col_csv:
        st.download_button(
            label="Download CSV (.csv)",
            data=csv_bytes,
            file_name="parsed_receipts.csv",
            mime="text/csv",
            use_container_width=True,
        )

    with col_xlsx:
        st.download_button(
            label="Download Excel (.xlsx)",
            data=xlsx_bytes,
            file_name="parsed_receipts.xlsx",
            mime="application/vnd.openxmlformats-officedocument.spreadsheetml.sheet",
            use_container_width=True,
        )

    return edited_df