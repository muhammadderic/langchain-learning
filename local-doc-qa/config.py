import os
from dotenv import load_dotenv

# Load variables from .env into os.environ if present
load_dotenv()

GROQ_API_KEY: str | None = os.getenv("GROQ_API_KEY")
GROQ_MODEL_NAME: str = "openai/gpt-oss-20b"
EMBEDDING_MODEL_NAME: str = "sentence-transformers/all-MiniLM-L6-v2"

CHUNK_SIZE: int = 800
CHUNK_OVERLAP: int = 120
TOP_K: int = 4