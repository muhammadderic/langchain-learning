from __future__ import annotations

import time
from typing import Any

import pandas as pd
import streamlit as st
from dotenv import load_dotenv

from chain.sql_gen import generate_sql
from chain.summarizer import summarize_results
from db.connection import ReadOnlyQueryError, run_readonly_query
from db.schema import get_schema_text
from db.seed import seed_database

load_dotenv()

STARTER_PROMPTS = [
    "Which department has the highest total employee salary?",
    "List all active projects with their department name and budget.",
    "What is the average employee salary per department?",
    "Which employees earn more than $120,000?",
]

HISTORY_LIMIT = 20


# ---------------------------------------------------------------------------
# Styling
# ---------------------------------------------------------------------------
def _inject_styles() -> None:
    """Inject global + widget-level CSS. Call once, right after set_page_config."""
    st.markdown(
        """
        <style>
        /* ---------- Layout ---------- */
        .block-container {
            padding-top: 2rem;
            padding-bottom: 3rem;
            max-width: 1200px;
        }

        /* ---------- Header ---------- */
        .app-header {
            display: flex;
            align-items: center;
            gap: 0.75rem;
            margin-bottom: 0.25rem;
        }
        .app-header h1 {
            font-size: 2rem;
            font-weight: 700;
            letter-spacing: -0.02em;
            color: #0F172A;
            margin: 0;
        }
        .app-header .badge {
            background: #EEF2FF;
            color: #4F46E5;
            font-size: 0.75rem;
            font-weight: 600;
            padding: 0.2rem 0.55rem;
            border-radius: 999px;
            border: 1px solid #C7D2FE;
        }
        .app-subtitle {
            color: #64748B;
            font-size: 0.95rem;
            margin-bottom: 1.25rem;
        }

        /* ---------- Sidebar ---------- */
        section[data-testid="stSidebar"] {
            background: #FFFFFF;
            border-right: 1px solid #E2E8F0;
        }
        section[data-testid="stSidebar"] h3 {
            font-size: 0.8rem;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: #64748B;
        }

        /* ---------- Query bar ---------- */
        div[data-testid="stTextInput"] input {
            border-radius: 10px !important;
            border: 1px solid #CBD5E1 !important;
            padding: 0.65rem 0.9rem !important;
            font-size: 0.95rem !important;
            background: #FFFFFF !important;
            transition: border-color 0.15s ease, box-shadow 0.15s ease;
        }
        div[data-testid="stTextInput"] input:focus {
            border-color: #4F46E5 !important;
            box-shadow: 0 0 0 3px rgba(79, 70, 229, 0.15) !important;
        }

        /* ---------- Buttons ---------- */
        div.stButton > button {
            border-radius: 10px;
            border: 1px solid #E2E8F0;
            background: #FFFFFF;
            color: #0F172A;
            font-weight: 500;
            transition: all 0.15s ease;
        }
        div.stButton > button:hover {
            border-color: #4F46E5;
            color: #4F46E5;
            background: #EEF2FF;
        }
        /* Primary (Run Query) */
        div.stButton > button[kind="primary"] {
            background: #4F46E5;
            color: #FFFFFF;
            border: 1px solid #4F46E5;
            font-weight: 600;
        }
        div.stButton > button[kind="primary"]:hover {
            background: #4338CA;
            border-color: #4338CA;
            color: #FFFFFF;
        }

        /* ---------- Metrics (KPI strip) ---------- */
        div[data-testid="stMetric"] {
            background: #FFFFFF;
            border: 1px solid #E2E8F0;
            border-radius: 12px;
            padding: 0.9rem 1rem;
            box-shadow: 0 1px 2px rgba(15, 23, 42, 0.04);
        }
        div[data-testid="stMetricLabel"] {
            font-size: 0.75rem !important;
            text-transform: uppercase;
            letter-spacing: 0.06em;
            color: #64748B !important;
        }
        div[data-testid="stMetricValue"] {
            font-size: 1.4rem !important;
            font-weight: 700;
            color: #0F172A !important;
        }

        /* ---------- Tabs ---------- */
        div[data-baseweb="tab-list"] {
            gap: 0.25rem;
            border-bottom: 1px solid #E2E8F0;
        }
        button[data-baseweb="tab"] {
            border-radius: 8px 8px 0 0;
            padding: 0.55rem 1rem;
            font-weight: 500;
            color: #64748B;
        }
        button[data-baseweb="tab"][aria-selected="true"] {
            color: #4F46E5;
            background: #EEF2FF;
        }

        /* ---------- Expanders ---------- */
        div[data-testid="stExpander"] {
            border: 1px solid #E2E8F0;
            border-radius: 10px;
            background: #FFFFFF;
        }

        /* ---------- Code blocks ---------- */
        div[data-testid="stCodeBlock"] pre {
            background: #F1F5F9 !important;
            border-radius: 10px !important;
            border: 1px solid #E2E8F0 !important;
        }

        /* ---------- Dataframe ---------- */
        div[data-testid="stDataFrame"] {
            border: 1px solid #E2E8F0;
            border-radius: 10px;
            overflow: hidden;
        }

        /* ---------- Alerts ---------- */
        div[data-testid="stAlert"] {
            border-radius: 10px;
        }

        /* ---------- Download button ---------- */
        div.stDownloadButton > button {
            border-radius: 10px;
            border: 1px solid #E2E8F0;
            background: #FFFFFF;
            color: #4F46E5;
            font-weight: 500;
        }
        div.stDownloadButton > button:hover {
            background: #EEF2FF;
            border-color: #4F46E5;
        }
        </style>
        """,
        unsafe_allow_html=True,
    )


# ---------------------------------------------------------------------------
# Data / pipeline helpers (unchanged from previous refactor)
# ---------------------------------------------------------------------------
@st.cache_data(show_spinner=False)
def _load_schema() -> str:
    seed_database()
    return get_schema_text()


def _run_nl2sql_pipeline(question: str, schema_text: str) -> dict[str, Any]:
    sql_result = generate_sql(question=question, schema_text=schema_text)
    start = time.perf_counter()
    columns, rows = run_readonly_query(sql_result.sql)
    elapsed_ms = (time.perf_counter() - start) * 1000.0
    summary = summarize_results(
        question=question, sql=sql_result.sql, columns=columns, rows=rows
    )
    return {
        "question": question,
        "sql": sql_result.sql,
        "explanation": sql_result.explanation,
        "columns": columns,
        "rows": rows,
        "summary": summary,
        "elapsed_ms": elapsed_ms,
    }


def _results_to_dataframe(result: dict[str, Any]) -> pd.DataFrame:
    rows, columns = result["rows"], result["columns"]
    if not rows:
        return pd.DataFrame(columns=columns)
    if isinstance(rows[0], dict):
        return pd.DataFrame(rows)
    return pd.DataFrame(rows, columns=columns)


def _push_history(result: dict[str, Any]) -> None:
    history = st.session_state.query_history
    if history and history[0]["question"] == result["question"]:
        history[0] = result
    else:
        history.insert(0, result)
    del history[HISTORY_LIMIT:]


# ---------------------------------------------------------------------------
# Render helpers
# ---------------------------------------------------------------------------
def _render_kpi_strip(result: dict[str, Any]) -> None:
    c1, c2, c3, c4 = st.columns(4)
    c1.metric("Rows", f"{len(result['rows']):,}")
    c2.metric("Columns", len(result["columns"]))
    c3.metric("Query time", f"{result['elapsed_ms']:.1f} ms")
    c4.metric("Access mode", "Read-only")


def _render_results_tab(result: dict[str, Any]) -> None:
    df = _results_to_dataframe(result)
    if df.empty:
        st.info("Query ran successfully, but returned 0 rows.")
        return
    st.dataframe(df, use_container_width=True, hide_index=True)
    st.download_button(
        "Download results as CSV",
        data=df.to_csv(index=False).encode("utf-8"),
        file_name="nl2sql_results.csv",
        mime="text/csv",
    )


def _render_history_tab() -> None:
    history = st.session_state.query_history
    if not history:
        st.info("No queries yet. Ask a question to build up your history.")
        return
    for idx, entry in enumerate(history):
        with st.expander(entry["question"], expanded=False):
            st.caption(
                f"{len(entry['rows']):,} rows · "
                f"{len(entry['columns'])} columns · "
                f"{entry['elapsed_ms']:.1f} ms"
            )
            st.code(entry["sql"], language="sql")
            st.markdown(entry["summary"])
            if st.button("Re-run this question", key=f"rerun_{idx}"):
                st.session_state.question_input = entry["question"]
                st.session_state.pending_run = True
                st.rerun()


def _render_current_result(result: dict[str, Any]) -> None:
    st.divider()
    _render_kpi_strip(result)
    tab_results, tab_summary, tab_sql, tab_history = st.tabs(
        ["📊 Results", "🧾 Summary", "🔍 SQL", "📜 History"]
    )
    with tab_results:
        _render_results_tab(result)
    with tab_summary:
        st.markdown(result["summary"])
    with tab_sql:
        st.code(result["sql"], language="sql")
        if result["explanation"]:
            st.caption(result["explanation"])
    with tab_history:
        _render_history_tab()


# ---------------------------------------------------------------------------
# Main
# ---------------------------------------------------------------------------
def main() -> None:
    st.set_page_config(
        page_title="NL2SQL Data Explorer",
        page_icon="📊",
        layout="wide",
    )
    _inject_styles()  # <-- the only line that changes rendering

    # Header
    st.markdown(
        """
        <div class="app-header">
            <h1>NL2SQL Data Explorer</h1>
            <span class="badge">read-only</span>
        </div>
        <div class="app-subtitle">
            Ask questions in plain English over a local SQLite database.
        </div>
        """,
        unsafe_allow_html=True,
    )

    # Session state
    if "question_input" not in st.session_state:
        st.session_state.question_input = STARTER_PROMPTS[0]
    if "last_result" not in st.session_state:
        st.session_state.last_result = None
    if "query_history" not in st.session_state:
        st.session_state.query_history = []
    if "pending_run" not in st.session_state:
        st.session_state.pending_run = False

    schema_text = _load_schema()

    # Sidebar
    with st.sidebar:
        st.subheader("Starter Prompts")
        for idx, prompt in enumerate(STARTER_PROMPTS):
            if st.button(prompt, key=f"starter_{idx}", use_container_width=True):
                st.session_state.question_input = prompt

        st.divider()
        st.subheader("Recently asked")
        if st.session_state.query_history:
            for idx, entry in enumerate(st.session_state.query_history[:5]):
                if st.button(
                    entry["question"], key=f"recent_{idx}", use_container_width=True
                ):
                    st.session_state.question_input = entry["question"]
                    st.session_state.pending_run = True
                    st.rerun()
            if st.button("Clear history", use_container_width=True):
                st.session_state.query_history = []
                st.rerun()
        else:
            st.caption("No queries yet.")

        st.divider()
        with st.expander("Database Schema", expanded=False):
            st.code(schema_text, language="text")

    # Query bar
    input_col, button_col = st.columns([5, 1], vertical_alignment="bottom")
    with input_col:
        question = st.text_input(
            "Enter your question",
            key="question_input",
            placeholder="e.g., How many projects are currently active?",
            label_visibility="collapsed",
        )
    with button_col:
        run_clicked = st.button("Run Query", type="primary", use_container_width=True)

    # Execution
    should_run = run_clicked or st.session_state.pending_run
    st.session_state.pending_run = False

    if should_run:
        cleaned = question.strip()
        if not cleaned:
            st.warning("Please enter a question before running a query.")
        else:
            try:
                with st.spinner(
                    "Generating SQL, querying SQLite, and summarizing results..."
                ):
                    result = _run_nl2sql_pipeline(cleaned, schema_text)
                st.session_state.last_result = result
                _push_history(result)
            except ReadOnlyQueryError as exc:
                st.session_state.last_result = None
                st.error(f"Query blocked or failed safety/execution check: {exc}")
            except Exception as exc:  # noqa: BLE001
                st.session_state.last_result = None
                st.error(f"Something went wrong while processing your question: {exc}")

    # Results
    result = st.session_state.last_result
    if result:
        _render_current_result(result)
    else:
        st.divider()
        st.subheader("📜 History")
        _render_history_tab()


if __name__ == "__main__":
    main()