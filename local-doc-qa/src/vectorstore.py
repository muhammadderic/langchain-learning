from langchain_core.documents import Document
from langchain_core.vectorstores import InMemoryVectorStore
from langchain_huggingface import HuggingFaceEmbeddings

from config import EMBEDDING_MODEL_NAME, TOP_K


def get_embeddings(
    model_name: str = EMBEDDING_MODEL_NAME,) -> HuggingFaceEmbeddings:
    """Initialize local HuggingFace sentence-transformers embeddings on CPU."""
    return HuggingFaceEmbeddings(
        model_name=model_name,
        model_kwargs={"device": "cpu"},
        encode_kwargs={"normalize_embeddings": True},
    )


def build_vector_store(
    chunks: list[Document],
    embeddings: HuggingFaceEmbeddings | None = None,) -> InMemoryVectorStore:
    """Create an in-memory vector store and index chunked Documents."""
    if not chunks:
        raise ValueError("Cannot build a vector store from an empty list of chunks.")

    embedding_model = embeddings or get_embeddings()
    vector_store = InMemoryVectorStore(embedding=embedding_model)
    vector_store.add_documents(documents=chunks)
    return vector_store


def get_retriever(
    vector_store: InMemoryVectorStore,
    top_k: int = TOP_K,):
    """Return a top-k similarity retriever from the vector store."""
    if top_k <= 0:
        raise ValueError("top_k must be greater than 0.")

    return vector_store.as_retriever(
        search_type="similarity",
        search_kwargs={"k": top_k},
    )