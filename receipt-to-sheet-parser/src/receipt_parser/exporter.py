from io import BytesIO
from typing import Iterable

import pandas as pd

from receipt_parser.schemas import ReceiptData


def receipts_to_line_items_df(
    receipts: Iterable[ReceiptData],
    source_filenames: Iterable[str] | None = None,) -> pd.DataFrame:
    """Flatten one or more ReceiptData objects into a line-item DataFrame.

    Each row represents a single line item enriched with receipt-level header fields
    so multi-receipt exports stay self-contained and easy to filter or edit.
    """
    receipt_list = list(receipts)
    filenames = list(source_filenames) if source_filenames is not None else []

    rows: list[dict[str, object]] = []
    for idx, receipt in enumerate(receipt_list):
        source_file = filenames[idx] if idx < len(filenames) else f"receipt_{idx + 1}.pdf"
        for item_idx, item in enumerate(receipt.line_items, start=1):
            rows.append(
                {
                    "source_file": source_file,
                    "vendor_name": receipt.vendor_name,
                    "receipt_number": receipt.receipt_number,
                    "transaction_date": (
                        receipt.transaction_date.isoformat()
                        if receipt.transaction_date is not None
                        else None
                    ),
                    "currency": receipt.currency,
                    "payment_method": receipt.payment_method,
                    "line_number": item_idx,
                    "description": item.description,
                    "quantity": float(item.quantity),
                    "unit_price": float(item.unit_price) if item.unit_price is not None else None,
                    "line_total": float(item.line_total),
                    "receipt_subtotal": (
                        float(receipt.subtotal) if receipt.subtotal is not None else None
                    ),
                    "receipt_tax": (
                        float(receipt.tax_amount) if receipt.tax_amount is not None else None
                    ),
                    "receipt_total": float(receipt.total_amount),
                }
            )

    columns = [
        "source_file",
        "vendor_name",
        "receipt_number",
        "transaction_date",
        "currency",
        "payment_method",
        "line_number",
        "description",
        "quantity",
        "unit_price",
        "line_total",
        "receipt_subtotal",
        "receipt_tax",
        "receipt_total",
    ]

    if not rows:
        return pd.DataFrame(columns=columns)

    return pd.DataFrame(rows, columns=columns)


def receipts_to_summary_df(
    receipts: Iterable[ReceiptData],
    source_filenames: Iterable[str] | None = None,) -> pd.DataFrame:
    """Build a one-row-per-receipt summary DataFrame for overview tables or sheets."""
    receipt_list = list(receipts)
    filenames = list(source_filenames) if source_filenames is not None else []

    rows: list[dict[str, object]] = []
    for idx, receipt in enumerate(receipt_list):
        source_file = filenames[idx] if idx < len(filenames) else f"receipt_{idx + 1}.pdf"
        rows.append(
            {
                "source_file": source_file,
                "vendor_name": receipt.vendor_name,
                "receipt_number": receipt.receipt_number,
                "transaction_date": (
                    receipt.transaction_date.isoformat()
                    if receipt.transaction_date is not None
                    else None
                ),
                "currency": receipt.currency,
                "payment_method": receipt.payment_method,
                "line_item_count": len(receipt.line_items),
                "subtotal": float(receipt.subtotal) if receipt.subtotal is not None else None,
                "tax_amount": (
                    float(receipt.tax_amount) if receipt.tax_amount is not None else None
                ),
                "total_amount": float(receipt.total_amount),
            }
        )

    columns = [
        "source_file",
        "vendor_name",
        "receipt_number",
        "transaction_date",
        "currency",
        "payment_method",
        "line_item_count",
        "subtotal",
        "tax_amount",
        "total_amount",
    ]

    if not rows:
        return pd.DataFrame(columns=columns)

    return pd.DataFrame(rows, columns=columns)


def dataframe_to_csv_bytes(df: pd.DataFrame) -> bytes:
    """Serialize a DataFrame into UTF-8 CSV bytes in memory."""
    buffer = BytesIO()
    df.to_csv(buffer, index=False, encoding="utf-8")
    buffer.seek(0)
    return buffer.getvalue()


def dataframe_to_excel_bytes(
    df: pd.DataFrame,
    sheet_name: str = "Line Items",
    summary_df: pd.DataFrame | None = None,
    summary_sheet_name: str = "Receipt Summary",) -> bytes:
    """Serialize one or two DataFrames into an in-memory .xlsx workbook via openpyxl."""
    buffer = BytesIO()
    with pd.ExcelWriter(buffer, engine="openpyxl") as writer:
        df.to_excel(writer, index=False, sheet_name=sheet_name)
        if summary_df is not None:
            summary_df.to_excel(writer, index=False, sheet_name=summary_sheet_name)
    buffer.seek(0)
    return buffer.getvalue()