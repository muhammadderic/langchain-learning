import os
from dotenv import load_dotenv

load_dotenv()


def get_groq_api_key() -> str:
    """Return GROQ_API_KEY or raise a clear error if missing."""
    api_key = os.getenv("GROQ_API_KEY", "").strip()
    if not api_key:
        raise ValueError(
            "GROQ_API_KEY is missing. Add it to your .env file before running the app."
        )
    return api_key


# LLM & Embedding defaults (free-tier friendly)
GROQ_MODEL_NAME: str = "openai/gpt-oss-20b"
EMBEDDING_MODEL_NAME: str = "sentence-transformers/all-MiniLM-L6-v2"

# RAG defaults
CHUNK_SIZE: int = 800
CHUNK_OVERLAP: int = 120
TOP_K_RESULTS: int = 4