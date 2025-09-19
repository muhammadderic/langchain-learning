import streamlit as st

from config import CHUNK_OVERLAP, CHUNK_SIZE, TOP_K
from src.chunker import chunk_documents
from src.loaders import load_documents
from src.qa_chain import ask_question, build_rag_chain
from src.vectorstore import build_vector_store, get_embeddings, get_retriever


@st.cache_resource(show_spinner="Loading local embedding model...")
def cached_embeddings():
    """Cache the local HuggingFace embedding model across Streamlit reruns."""
    return get_embeddings()


def _compute_files_signature(uploaded_files) -> tuple:
    """Build a lightweight signature from uploaded file names and byte sizes."""
    return tuple((f.name, f.size) for f in uploaded_files)


def _index_uploaded_files(uploaded_files):
    """Load, chunk, and index uploaded PDF/text files into a RAG chain."""
    all_docs = []
    for uploaded_file in uploaded_files:
        # Reset pointer in case the file was previously read
        uploaded_file.seek(0)
        docs = load_documents(uploaded_file.name, file_obj=uploaded_file)
        all_docs.extend(docs)

    if not all_docs:
        raise ValueError("No readable text found in the uploaded files.")

    chunks = chunk_documents(
        all_docs,
        chunk_size=CHUNK_SIZE,
        chunk_overlap=CHUNK_OVERLAP,
    )
    vector_store = build_vector_store(chunks, embeddings=cached_embeddings())
    retriever = get_retriever(vector_store, top_k=TOP_K)
    return build_rag_chain(retriever), len(all_docs), len(chunks)


def _init_session_state() -> None:
    """Initialize session state keys safely."""
    st.session_state.setdefault("messages", [])
    st.session_state.setdefault("rag_chain", None)
    st.session_state.setdefault("indexed_signature", None)
    st.session_state.setdefault("index_summary", None)


def _render_citations(citations: list[dict]) -> None:
    """Render expandable source citation blocks for an assistant response."""
    if not citations:
        return

    with st.expander(f"Sources ({len(citations)})"):
        for idx, item in enumerate(citations, start=1):
            st.markdown(f"**[{idx}] {item['label']}**")
            st.caption(item["excerpt"])
            if idx < len(citations):
                st.divider()


def main() -> None:
    st.set_page_config(
        page_title="Local Document & PDF Q&A Assistant",
        layout="wide",
    )
    _init_session_state()

    st.title("Local Document & PDF Q&A Assistant")
    st.caption(
        "Upload PDF or text/note files, index them locally, and ask grounded questions with source citations."
    )

    with st.sidebar:
        st.header("Documents")
        uploaded_files = st.file_uploader(
            "Upload PDF or text files",
            type=["pdf", "txt", "md"],
            accept_multiple_files=True,
        )

        clear_chat = st.button("Clear Chat History", use_container_width=True)
        if clear_chat:
            st.session_state.messages = []
            st.rerun()

        if not uploaded_files:
            st.session_state.rag_chain = None
            st.session_state.indexed_signature = None
            st.session_state.index_summary = None
            st.info("Upload one or more `.pdf`, `.txt`, or `.md` files to get started.")
        else:
            current_sig = _compute_files_signature(uploaded_files)
            if current_sig != st.session_state.indexed_signature:
                try:
                    with st.spinner("Indexing documents..."):
                        chain, doc_count, chunk_count = _index_uploaded_files(
                            uploaded_files
                        )
                    st.session_state.rag_chain = chain
                    st.session_state.indexed_signature = current_sig
                    st.session_state.index_summary = (
                        f"Indexed {doc_count} section(s) into {chunk_count} chunk(s)."
                    )
                except Exception as exc:
                    st.session_state.rag_chain = None
                    st.error(f"Failed to index files: {exc}")

            if st.session_state.index_summary:
                st.success(st.session_state.index_summary)

    # Render prior chat history
    for msg in st.session_state.messages:
        with st.chat_message(msg["role"]):
            st.markdown(msg["content"])
            if msg["role"] == "assistant":
                _render_citations(msg.get("citations", []))

    # Chat input and Q&A execution
    prompt = st.chat_input("Ask a question about your uploaded documents...")
    if prompt:
        st.session_state.messages.append({"role": "user", "content": prompt})
        with st.chat_message("user"):
            st.markdown(prompt)

        if st.session_state.rag_chain is None:
            reply = "Please upload at least one valid PDF or text file in the sidebar first."
            with st.chat_message("assistant"):
                st.markdown(reply)
            st.session_state.messages.append(
                {"role": "assistant", "content": reply, "citations": []}
            )
            return

        with st.chat_message("assistant"):
            try:
                with st.spinner("Searching documents and generating grounded answer..."):
                    result = ask_question(st.session_state.rag_chain, prompt)
                st.markdown(result["answer"])
                _render_citations(result["citations"])
                st.session_state.messages.append(
                    {
                        "role": "assistant",
                        "content": result["answer"],
                        "citations": result["citations"],
                    }
                )
            except Exception as exc:
                error_msg = f"Error generating response: {exc}"
                st.error(error_msg)
                st.session_state.messages.append(
                    {"role": "assistant", "content": error_msg, "citations": []}
                )


if __name__ == "__main__":
    main()