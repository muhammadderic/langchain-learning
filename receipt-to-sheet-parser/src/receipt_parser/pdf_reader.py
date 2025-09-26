import logging
from pathlib import Path
from typing import BinaryIO

import pdfplumber

logging.getLogger("pdfminer").setLevel(logging.ERROR)


class PDFExtractionError(Exception):
    """Raised when a PDF cannot be opened or contains no extractable digital text."""


def extract_text_from_pdf(source: str | Path | BinaryIO) -> str:
    """Extract raw text from a digital PDF file path or open binary stream.

    Args:
        source: Path to a `.pdf` file or a binary file-like object.

    Returns:
        Concatenated text across all pages, separated by page markers.

    Raises:
        FileNotFoundError: If a path is provided and does not exist.
        PDFExtractionError: If the file cannot be read as a PDF or yields no text.
    """
    if isinstance(source, (str, Path)):
        path = Path(source)
        if not path.is_file():
            raise FileNotFoundError(f"PDF file not found: {path}")
        if path.suffix.lower() != ".pdf":
            raise PDFExtractionError(f"Expected a .pdf file, got: {path.name}")
        target: str | Path | BinaryIO = path
    else:
        target = source

    pages_text: list[str] = []

    try:
        with pdfplumber.open(target) as pdf:
            if not pdf.pages:
                raise PDFExtractionError("PDF contains no pages.")

            for page_index, page in enumerate(pdf.pages, start=1):
                page_text = (page.extract_text() or "").strip()
                if page_text:
                    pages_text.append(f"--- Page {page_index} ---\n{page_text}")
    except PDFExtractionError:
        raise
    except Exception as exc:
        raise PDFExtractionError(f"Failed to parse PDF text: {exc}") from exc

    combined_text = "\n\n".join(pages_text).strip()
    if not combined_text:
        raise PDFExtractionError(
            "No selectable text found in PDF. This project only supports "
            "digital text-based PDFs (OCR and scanned images are out of scope)."
        )

    return combined_text