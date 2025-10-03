from pathlib import Path

from langchain_core.documents import Document

DEFAULT_IGNORED_DIRS: frozenset[str] = frozenset(
    {
        ".git",
        ".hg",
        ".svn",
        "__pycache__",
        ".pytest_cache",
        ".mypy_cache",
        ".ruff_cache",
        ".venv",
        "venv",
        "env",
        "node_modules",
        "dist",
        "build",
        "target",
        "tmp_repos",
        ".chroma",
    }
)

DEFAULT_ALLOWED_EXTENSIONS: frozenset[str] = frozenset(
    {
        ".py",
        ".rs",
        ".js",
        ".ts",
        ".tsx",
        ".jsx",
        ".go",
        ".java",
        ".c",
        ".cpp",
        ".h",
        ".hpp",
        ".cs",
        ".rb",
        ".php",
        ".sh",
        ".ps1",
        ".sql",
        ".md",
        ".txt",
        ".rst",
        ".toml",
        ".yaml",
        ".yml",
        ".json",
        ".ini",
        ".cfg",
        ".env.example",
        "Dockerfile",
    }
)

DEFAULT_MAX_FILE_BYTES: int = 512_000  # 512 KB per-file safety guard during raw read


def _is_ignored_path(path: Path, root: Path, ignored_dirs: frozenset[str]) -> bool:
    """Return True if any relative path component matches an ignored directory."""
    try:
        rel_parts = path.relative_to(root).parts
    except ValueError:
        return True
    return any(part in ignored_dirs for part in rel_parts)


def _is_candidate_file(
    file_path: Path,
    allowed_extensions: frozenset[str],
    max_file_bytes: int,) -> bool:
    """Filter out binaries, oversized raw files, and unsupported extensions."""
    if not file_path.is_file():
        return False

    name = file_path.name
    suffix = file_path.suffix.lower()
    ext_allowed = (name in allowed_extensions) or (suffix in allowed_extensions)
    if not ext_allowed:
        return False

    try:
        if file_path.stat().st_size > max_file_bytes:
            return False
        raw = file_path.read_bytes()
    except OSError:
        return False

    # Null bytes are a reliable indicator of binary content
    return b"\x00" not in raw


def load_local_directory(
    root_path: str | Path,
    *,
    origin: str = "local",
    source_label: str | None = None,
    ignored_dirs: frozenset[str] = DEFAULT_IGNORED_DIRS,
    allowed_extensions: frozenset[str] = DEFAULT_ALLOWED_EXTENSIONS,
    max_file_bytes: int = DEFAULT_MAX_FILE_BYTES,) -> list[Document]:
    """Scan a local directory and return filtered LangChain Documents."""
    root = Path(root_path).resolve()
    if not root.exists() or not root.is_dir():
        raise FileNotFoundError(f"Directory does not exist or is not a folder: {root}")

    documents: list[Document] = []
    label = source_label or str(root)

    for path in sorted(root.rglob("*")):
        if _is_ignored_path(path, root, ignored_dirs):
            continue
        if not _is_candidate_file(path, allowed_extensions, max_file_bytes):
            continue

        try:
            content = path.read_text(encoding="utf-8", errors="replace")
        except OSError:
            continue

        rel_path = path.relative_to(root).as_posix()
        documents.append(
            Document(
                page_content=content,
                metadata={
                    "source": label,
                    "origin": origin,
                    "relative_path": rel_path,
                    "extension": path.suffix.lower() or path.name,
                },
            )
        )

    return documents