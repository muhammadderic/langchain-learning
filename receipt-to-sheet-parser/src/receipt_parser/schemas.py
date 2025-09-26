from datetime import date
from decimal import Decimal
from typing import Optional

from pydantic import BaseModel, Field, field_validator


class LineItem(BaseModel):
    """A single purchased item or service row extracted from a receipt or invoice."""

    description: str = Field(
        ...,
        min_length=1,
        description="Name or description of the purchased item or service.",
    )
    quantity: Decimal = Field(
        default=Decimal("1"),
        gt=0,
        description="Quantity purchased. Defaults to 1 if not explicitly listed on the receipt.",
    )
    unit_price: Optional[Decimal] = Field(
        default=None,
        ge=0,
        description="Price per single unit before line-level discounts, if shown.",
    )
    line_total: Decimal = Field(
        ...,
        description="Total price for this line item (may be negative for discounts or credits).",
    )

    @field_validator("description")
    @classmethod
    def strip_description(cls, value: str) -> str:
        cleaned = value.strip()
        if not cleaned:
            raise ValueError("Line item description cannot be blank.")
        return cleaned


class ReceiptData(BaseModel):
    """Structured header metadata and itemized rows parsed from a receipt or invoice."""

    vendor_name: str = Field(
        ...,
        min_length=1,
        description="Merchant, supplier, or business name issuing the receipt/invoice.",
    )
    receipt_number: Optional[str] = Field(
        default=None,
        description="Receipt, invoice, or order reference number if present.",
    )
    transaction_date: Optional[date] = Field(
        default=None,
        description="Date of purchase or invoice issue date in ISO format (YYYY-MM-DD).",
    )
    currency: str = Field(
        default="USD",
        min_length=3,
        max_length=3,
        description="3-letter ISO 4217 currency code (e.g., USD, EUR, IDR). Infer from symbols like $ if unambiguous.",
    )
    line_items: list[LineItem] = Field(
        ...,
        min_length=1,
        description="Ordered list of individual purchased items, fees, or discounts on the receipt.",
    )
    subtotal: Optional[Decimal] = Field(
        default=None,
        description="Sum of line items before tax, if explicitly shown on the receipt.",
    )
    tax_amount: Optional[Decimal] = Field(
        default=None,
        ge=0,
        description="Total tax or VAT charged, if shown.",
    )
    total_amount: Decimal = Field(
        ...,
        description="Final grand total amount paid or due on the receipt.",
    )
    payment_method: Optional[str] = Field(
        default=None,
        description="Payment method used (e.g., Visa *4821, Cash, Bank Transfer), if shown.",
    )

    @field_validator("currency")
    @classmethod
    def normalize_currency(cls, value: str) -> str:
        cleaned = value.strip().upper()
        if len(cleaned) != 3 or not cleaned.isalpha():
            raise ValueError("Currency must be a 3-letter ISO code (e.g., USD).")
        return cleaned