from pathlib import Path
from typing import BinaryIO

from langchain_core.documents import Document


def _resolve_source_name(source: str | Path, file_obj: BinaryIO | None) -> str:
    """Return a clean display filename from a path or uploaded file object."""
    if file_obj is not None and getattr(file_obj, "name", None):
        return Path(str(file_obj.name)).name
    return Path(source).name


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
    return load_text_document(source, file_obj=file_obj)