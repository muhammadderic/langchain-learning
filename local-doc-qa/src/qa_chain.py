from langchain_core.documents import Document
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_core.runnables import RunnablePassthrough
from langchain_groq import ChatGroq

from config import GROQ_API_KEY, GROQ_MODEL_NAME

SYSTEM_PROMPT = """You are a precise document Q&A assistant.
Answer the user's question using ONLY the provided context excerpts below.
Rules:
1. If the answer cannot be found in the context, state clearly: "I could not find that information in the uploaded documents."
2. Do not invent facts or pull in outside knowledge.
3. Keep your answer concise, accurate, and directly grounded in the excerpts.

Context:
{context}
"""


def get_llm(
    model_name: str = GROQ_MODEL_NAME,
    temperature: float = 0.0,) -> ChatGroq:
    """Initialize the Groq chat model from centralized config."""
    if not GROQ_API_KEY:
        raise ValueError("GROQ_API_KEY is missing. Set it in your .env file.")

    return ChatGroq(
        model=model_name,
        api_key=GROQ_API_KEY,
        temperature=temperature,
    )


def format_docs(docs: list[Document]) -> str:
    """Format retrieved Documents with source metadata for the LLM prompt."""
    formatted_chunks: list[str] = []
    for idx, doc in enumerate(docs, start=1):
        source = doc.metadata.get("source", "unknown")
        page = doc.metadata.get("page")
        location = f"{source} (page {page})" if page is not None else source
        formatted_chunks.append(f"[{idx}] Source: {location}\n{doc.page_content}")
    return "\n\n---\n\n".join(formatted_chunks)


def format_citations(docs: list[Document]) -> list[dict]:
    """Convert retrieved Documents into clean citation dicts for UI display."""
    citations: list[dict] = []
    for doc in docs:
        source = doc.metadata.get("source", "unknown")
        page = doc.metadata.get("page")
        label = f"{source} — Page {page}" if page is not None else source
        citations.append(
            {
                "label": label,
                "source": source,
                "page": page,
                "excerpt": doc.page_content.strip(),
            }
        )
    return citations


def build_rag_chain(retriever, llm: ChatGroq | None = None):
    """Build an LCEL RAG chain that returns both answer and source documents."""
    chat_model = llm or get_llm()
    prompt = ChatPromptTemplate.from_messages(
        [
            ("system", SYSTEM_PROMPT),
            ("human", "{question}"),
        ]
    )

    answer_chain = (
        RunnablePassthrough.assign(context=lambda x: format_docs(x["context"]))
        | prompt
        | chat_model
        | StrOutputParser()
    )

    rag_chain = RunnablePassthrough.assign(
        context=lambda x: retriever.invoke(x["question"])
    ).assign(answer=answer_chain)

    return rag_chain


def ask_question(rag_chain, question: str) -> dict:
    """Run a question through the RAG chain and return answer + structured citations."""
    result = rag_chain.invoke({"question": question})
    docs: list[Document] = result.get("context", [])
    return {
        "answer": result["answer"],
        "citations": format_citations(docs),
    }