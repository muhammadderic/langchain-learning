from pathlib import Path


def load_notes(file_path: str) -> str:
    """Read raw study notes from a local text file and validate content."""
    path = Path(file_path)

    if not path.exists():
        raise FileNotFoundError(f"Notes file not found: {path}")

    if not path.is_file():
        raise ValueError(f"Expected a file path, not a directory: {path}")

    content = path.read_text(encoding="utf-8").strip()
    if not content:
        raise ValueError(f"Notes file is empty: {path}")

    return content


def main() -> None:
    notes = load_notes("notes.txt")
    print(f"Loaded {len(notes)} characters from notes.txt.")


if __name__ == "__main__":
    main()