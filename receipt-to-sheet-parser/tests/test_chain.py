from datetime import date
from decimal import Decimal
from unittest.mock import patch

import pytest
from pydantic import ValidationError

from receipt_parser.chain import build_extraction_chain, extract_receipt_data
from receipt_parser.config import Settings
from receipt_parser.schemas import LineItem, ReceiptData


@pytest.fixture
def test_settings() -> Settings:
    """Provide deterministic test settings without requiring a real external API key."""
    return Settings(
        groq_api_key="gsk_test_dummy_key_for_unit_tests",
        groq_model="openai/gpt-oss-20b",
    )


@pytest.fixture
def sample_receipt_text() -> str:
    """Representative extracted text from a digital receipt."""
    return """\
--- Page 1 ---
Northbridge Office & Lab Supply Receipt #: REC-2026-0418
Date: 2026-04-18
420 Commerce Way, Suite 300, Austin, TX 78701
Currency: USD
Payment Method: Corporate Card (*4821)
USB-C Braided Data Cable (2m) 3 $14.50 $43.50
Archival Laser Printer Paper (Ream, 500 sheets) 4 $11.25 $45.00
Subtotal $88.50
Tax (8%) $7.08
Total $95.58
"""


def test_receipt_schema_normalizes_and_validates_fields() -> None:
    """Verify Pydantic coercion, currency normalization, and line item parsing."""
    receipt = ReceiptData(
        vendor_name="Northbridge Office & Lab Supply",
        receipt_number="REC-2026-0418",
        transaction_date="2026-04-18",
        currency="usd",
        line_items=[
            {
                "description": "  USB-C Braided Data Cable (2m)  ",
                "quantity": 3,
                "unit_price": "14.50",
                "line_total": "43.50",
            },
            LineItem(
                description="Promotional Discount",
                quantity=1,
                unit_price=None,
                line_total=Decimal("-5.00"),
            ),
        ],
        subtotal="83.50",
        tax_amount="6.68",
        total_amount="90.18",
        payment_method="Corporate Card (*4821)",
    )

    assert receipt.transaction_date == date(2026, 4, 18)
    assert receipt.currency == "USD"
    assert receipt.line_items[0].description == "USB-C Braided Data Cable (2m)"
    assert receipt.line_items[0].line_total == Decimal("43.50")
    assert receipt.line_items[1].line_total == Decimal("-5.00")
    assert receipt.total_amount == Decimal("90.18")


def test_receipt_schema_rejects_invalid_constraints() -> None:
    """Verify validation fails on missing line items, non-positive quantity, or bad currency."""
    with pytest.raises(ValidationError):
        ReceiptData(
            vendor_name="Test Shop",
            currency="US",  # Invalid 2-letter code
            line_items=[{"description": "Item A", "quantity": 1, "line_total": "10.00"}],
            total_amount="10.00",
        )

    with pytest.raises(ValidationError):
        ReceiptData(
            vendor_name="Test Shop",
            line_items=[{"description": "Item A", "quantity": 0, "line_total": "10.00"}],
            total_amount="10.00",
        )

    with pytest.raises(ValidationError):
        ReceiptData(
            vendor_name="Test Shop",
            line_items=[],  # At least one line item is required
            total_amount="10.00",
        )


def test_extract_receipt_data_rejects_empty_text(test_settings: Settings) -> None:
    """Verify empty or whitespace-only input fails before invoking the chain."""
    with pytest.raises(ValueError, match="empty text"):
        extract_receipt_data("   \n\t  ", settings=test_settings)


class _FakeStructuredChain:
    def __init__(self, output: ReceiptData) -> None:
        self._output = output
        self.last_input: dict[str, str] | None = None

    def invoke(self, payload: dict[str, str]) -> ReceiptData:
        self.last_input = payload
        return self._output


def test_build_extraction_chain_and_invoke_mocked(
    test_settings: Settings,
    sample_receipt_text: str,
) -> None:
    """Verify extraction pipeline invocation and return contract with a fake runnable."""
    expected = ReceiptData(
        vendor_name="Northbridge Office & Lab Supply",
        receipt_number="REC-2026-0418",
        transaction_date=date(2026, 4, 18),
        currency="USD",
        line_items=[
            LineItem(
                description="USB-C Braided Data Cable (2m)",
                quantity=Decimal("3"),
                unit_price=Decimal("14.50"),
                line_total=Decimal("43.50"),
            ),
        ],
        total_amount=Decimal("43.50"),
    )

    fake_chain = _FakeStructuredChain(expected)

    with patch("receipt_parser.chain.build_extraction_chain", return_value=fake_chain):
        result = extract_receipt_data(sample_receipt_text, settings=test_settings)

    assert result == expected
    assert fake_chain.last_input is not None
    assert "Northbridge Office & Lab Supply" in fake_chain.last_input["receipt_text"]