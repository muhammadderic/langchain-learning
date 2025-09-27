from langchain_core.runnables import Runnable
from langchain_groq import ChatGroq

from receipt_parser.config import Settings, get_settings
from receipt_parser.prompts import build_receipt_prompt
from receipt_parser.schemas import ReceiptData


def build_extraction_chain(settings: Settings | None = None) -> Runnable[dict[str, str], ReceiptData]:
    """Build a deterministic LCEL chain that extracts ReceiptData from raw receipt text.

    Args:
        settings: Optional pre-loaded Settings instance. Loads from environment if omitted.

    Returns:
        An LCEL Runnable accepting `{"receipt_text": "..."}` and returning a validated `ReceiptData` instance.
    """
    resolved_settings = settings or get_settings()

    llm = ChatGroq(
        model=resolved_settings.groq_model,
        api_key=resolved_settings.groq_api_key,
        temperature=0.0,
        max_retries=2,
    )

    structured_llm = llm.with_structured_output(ReceiptData)
    prompt = build_receipt_prompt()

    return prompt | structured_llm


def extract_receipt_data(receipt_text: str, settings: Settings | None = None) -> ReceiptData:
    """Invoke the extraction chain on raw receipt text and return a validated ReceiptData model.

    Args:
        receipt_text: Plain text extracted from a digital receipt/invoice PDF.
        settings: Optional pre-loaded Settings instance.

    Raises:
        ValueError: If `receipt_text` is empty or whitespace-only.
    """
    cleaned_text = receipt_text.strip()
    if not cleaned_text:
        raise ValueError("Cannot extract receipt data from empty text.")

    chain = build_extraction_chain(settings=settings)
    result = chain.invoke({"receipt_text": cleaned_text})

    if not isinstance(result, ReceiptData):
        raise TypeError(f"Expected ReceiptData instance, got {type(result).__name__}.")

    return result