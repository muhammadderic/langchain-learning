from pathlib import Path
from typing import BinaryIO

from langchain_core.documents import Document
from pypdf import PdfReader


def _resolve_source_name(source: str | Path, file_obj: BinaryIO | None) -> str:
    """Return a clean display filename from a path or uploaded file object."""
    if file_obj is not None and getattr(file_obj, "name", None):
        return Path(str(file_obj.name)).name
    return Path(source).name


def load_pdf_documents(
    source: str | Path,
    file_obj: BinaryIO | None = None,) -> list[Document]:
    """Extract text per page with pypdf and return normalized Document objects."""
    source_name = _resolve_source_name(source, file_obj)
    reader = PdfReader(file_obj if file_obj is not None else str(source))

    documents: list[Document] = []
    for page_index, page in enumerate(reader.pages, start=1):
        extracted = (page.extract_text() or "").strip()
        if not extracted:
            # Skip empty or non-extractable pages (OCR is out of scope for v1)
            continue

        documents.append(
            Document(
                page_content=extracted,
                metadata={
                    "source": source_name,
                    "file_type": "pdf",
                    "page": page_index,
                },
            )
        )

    return documents


def load_text_document(
    source: str | Path,
    file_obj: BinaryIO | None = None,) -> list[Document]:
    """Read a UTF-8 text/note file and return a single normalized Document."""
    source_name = _resolve_source_name(source, file_obj)

    if file_obj is not None:
        raw_bytes = file_obj.read()
        text = raw_bytes.decode("utf-8")
    else:
        text = Path(source).read_text(encoding="utf-8")

    cleaned = text.strip()
    if not cleaned:
        return []

    return [
        Document(
            page_content=cleaned,
            metadata={
                "source": source_name,
                "file_type": "text",
                "page": None,
            },
        )
    ]


def load_documents(
    source: str | Path,
    file_obj: BinaryIO | None = None,
) -> list[Document]:
    """Dispatch loading by file extension (.pdf vs text/markdown notes)."""
    source_name = _resolve_source_name(source, file_obj).lower()
    if source_name.endswith(".pdf"):
        return load_pdf_documents(source, file_obj=file_obj)
    return load_text_document(source, file_obj=file_obj)