from langchain_core.prompts import ChatPromptTemplate

RECEIPT_SYSTEM_PROMPT: str = """\
You are a precise financial document extraction engine.
Your task is to extract structured receipt or invoice data from raw text extracted from a digital PDF.

Rules:
1. Extract only information explicitly present or unambiguously inferable from the provided receipt text.
2. Never invent or guess missing values (such as receipt numbers, dates, subtotals, tax amounts, or unit prices); use null/None when absent.
3. Preserve exact item descriptions as printed, stripping only leading/trailing whitespace.
4. Keep line items in their original top-to-bottom order, including discount or fee lines if present.
5. Normalize dates to ISO format (YYYY-MM-DD) and currencies to 3-letter ISO 4217 codes (e.g., USD, EUR, IDR) when determinable.
6. Return numeric amounts without currency symbols or thousands separators.
"""

RECEIPT_USER_PROMPT: str = """\
Extract structured receipt data from the following PDF text:

<receipt_text>
{receipt_text}
</receipt_text>
"""


def build_receipt_prompt() -> ChatPromptTemplate:
    """Create the chat prompt template for structured receipt extraction."""
    return ChatPromptTemplate.from_messages(
        [
            ("system", RECEIPT_SYSTEM_PROMPT),
            ("human", RECEIPT_USER_PROMPT),
        ]
    )