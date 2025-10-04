from pathlib import Path
import shutil
from urllib.parse import urlparse

from git import GitCommandError, Repo

from langchain_core.documents import Document
from src.ingestion.local_fs import load_local_directory


def _repo_name_from_url(git_url: str) -> str:
    """Derive a safe folder name from a public Git repository URL."""
    cleaned = git_url.strip().rstrip("/")
    path_part = urlparse(cleaned).path
    name = path_part.rsplit("/", maxsplit=1)[-1]
    if name.endswith(".git"):
        name = name[:-4]
    safe_name = "".join(ch if ch.isalnum() or ch in ("-", "_") else "_" for ch in name)
    return safe_name or "cloned_repo"


def cleanup_repo_dir(target_dir: str | Path) -> None:
    """Remove a cloned repository directory if it exists."""
    path = Path(target_dir)
    if path.exists():
        shutil.rmtree(path, ignore_errors=True)


def clone_public_repo(
    git_url: str,
    tmp_root: str | Path = Path("tmp_repos"),
    *,
    depth: int = 1,
    overwrite: bool = True,) -> Path:
    """Clone a public Git repository into tmp_repos/ and return its local path."""
    url = git_url.strip()
    parsed = urlparse(url)
    if parsed.scheme not in {"https", "http"} or not parsed.netloc:
        raise ValueError(f"Expected a public HTTP/HTTPS Git URL, got: {git_url!r}")

    dest_root = Path(tmp_root).resolve()
    dest_root.mkdir(parents=True, exist_ok=True)
    clone_dir = dest_root / _repo_name_from_url(url)

    if clone_dir.exists():
        if overwrite:
            cleanup_repo_dir(clone_dir)
        else:
            return clone_dir

    try:
        Repo.clone_from(url, clone_dir, depth=depth)
    except GitCommandError as exc:
        cleanup_repo_dir(clone_dir)
        raise RuntimeError(f"Failed to clone public repository {url!r}: {exc}") from exc

    return clone_dir


def load_git_repo_documents(
    git_url: str,
    tmp_root: str | Path = Path("tmp_repos"),
    *,
    depth: int = 1,
    cleanup_after: bool = False,) -> list[Document]:
    """Clone a public Git URL into tmp_repos/ and load filtered code Documents."""
    clone_dir = clone_public_repo(git_url, tmp_root=tmp_root, depth=depth)
    try:
        return load_local_directory(
            clone_dir,
            origin="git",
            source_label=git_url.strip(),
        )
    finally:
        if cleanup_after:
            cleanup_repo_dir(clone_dir)