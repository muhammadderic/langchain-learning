from dataclasses import dataclass

from langchain_core.documents import Document
import streamlit as st

from src.context.strategy import TaskMode
from src.ingestion.git_repo import cleanup_repo_dir, load_git_repo_documents
from src.ingestion.local_fs import load_local_directory


@dataclass(frozen=True)
class SidebarSelection:
    """User choices and loaded documents produced from the sidebar."""

    documents: list[Document]
    task_mode: TaskMode
    focus: str
    generate_clicked: bool


def _get_doc_path(doc: Document) -> str:
    """Extract normalized relative path for display and selection."""
    return str(doc.metadata.get("relative_path") or "unknown_file")


def render_sidebar(tmp_repos_dir: str = "tmp_repos") -> SidebarSelection:
    """Render repository ingestion controls, file selector, and generation options."""
    st.session_state.setdefault("loaded_docs", [])
    st.session_state.setdefault("loaded_source_label", "")
    st.session_state.setdefault("loaded_origin", "")
    st.session_state.setdefault("last_clone_path", "")

    with st.sidebar:
        st.header("Repository Source")
        source_type = st.radio(
            "Source type",
            options=["Local Folder", "Public Git URL"],
            horizontal=True,
        )

        if source_type == "Local Folder":
            source_input = st.text_input(
                "Local directory path",
                value=".",
                help="Enter a local folder path to scan for source/doc files.",
            )
            cleanup_after = False
        else:
            source_input = st.text_input(
                "Public Git URL (HTTP/HTTPS)",
                placeholder="https://github.com/pallets/click.git",
                help="Clones a shallow snapshot into tmp_repos/ (free/public repos only).",
            )
            cleanup_after = st.checkbox(
                "Delete cloned folder after loading",
                value=False,
            )

        load_clicked = st.button("Load Repository", type="primary", use_container_width=True)

        if load_clicked:
            cleaned_input = source_input.strip()
            if not cleaned_input:
                st.warning("Please provide a local folder path or public Git URL.")
            else:
                with st.spinner("Ingesting repository files..."):
                    try:
                        if source_type == "Local Folder":
                            docs = load_local_directory(cleaned_input, origin="local")
                            st.session_state["last_clone_path"] = ""
                        else:
                            docs = load_git_repo_documents(
                                cleaned_input,
                                tmp_root=tmp_repos_dir,
                                cleanup_after=cleanup_after,
                            )
                            # Track cloned path when kept in tmp_repos/
                            if not cleanup_after:
                                repo_slug = (
                                    cleaned_input.rstrip("/")
                                    .rsplit("/", maxsplit=1)[-1]
                                    .removesuffix(".git")
                                )
                                st.session_state["last_clone_path"] = (
                                    f"{tmp_repos_dir}/{repo_slug}"
                                )
                            else:
                                st.session_state["last_clone_path"] = ""

                        st.session_state["loaded_docs"] = docs
                        st.session_state["loaded_source_label"] = cleaned_input
                        st.session_state["loaded_origin"] = (
                            "local" if source_type == "Local Folder" else "git"
                        )
                        st.success(f"Loaded {len(docs)} candidate file(s).")
                    except Exception as exc:
                        st.error(f"Ingestion failed: {exc}")

        if st.session_state.get("last_clone_path"):
            if st.button("Clean Up Cloned Repo", use_container_width=True):
                cleanup_repo_dir(st.session_state["last_clone_path"])
                st.session_state["last_clone_path"] = ""
                st.info("Removed temporary cloned directory.")

        all_docs: list[Document] = st.session_state["loaded_docs"]
        available_paths = [_get_doc_path(doc) for doc in all_docs]

        st.divider()
        st.header("Files & Mode")

        selected_paths = st.multiselect(
            "Select files/modules to include",
            options=available_paths,
            default=available_paths,
            help="Leave all selected for full-repo scope or narrow down specific modules.",
        )

        selected_set = set(selected_paths)
        selected_docs = [doc for doc in all_docs if _get_doc_path(doc) in selected_set]

        mode_label = st.selectbox(
            "Output type",
            options=["README.md Draft", "Module Walkthrough"],
            index=0,
        )
        task_mode: TaskMode = "readme" if mode_label == "README.md Draft" else "walkthrough"

        focus = st.text_input(
            "Focus area / walkthrough question",
            value="Core modules, entry points, architecture, and setup",
            disabled=(task_mode == "readme"),
            help="Used for module walkthroughs and Chroma retrieval queries.",
        )

        generate_clicked = st.button(
            "Generate Markdown",
            type="primary",
            disabled=(len(selected_docs) == 0),
            use_container_width=True,
        )

    return SidebarSelection(
        documents=selected_docs,
        task_mode=task_mode,
        focus=focus,
        generate_clicked=generate_clicked,
    )