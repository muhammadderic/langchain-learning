# Lecture Study Companion

A modular Streamlit study assistant (`lecture-study-companion`) powered by LangChain and Groq (`openai/gpt-oss-20b`) that transforms pasted lecture notes, articles, or video/audio transcripts (`yt-dlp`) into structured summaries, key-term glossaries, and interactive flashcards/quizzes—complete with token-budget guardrails, adaptive execution routing, and local SQLite/Chroma persistence.

---

## Key Features

- **Flexible Source Ingestion:** Paste raw notes/articles directly or extract captions/transcripts from video/audio URLs using `yt-dlp` (lightweight subtitle extraction with no heavy ASR).
- **Dynamic Token-Budget Guardrails:** Configure a token budget between `1,000` and `131,072` tokens (default `25,000`) while accounting for reserved system prompt and completion headroom (`1,500` + `4,096` tokens).
- **>100K Confirmation Gate:** Budgets above `100,000` tokens require explicit confirmation in the sidebar; otherwise, the guardrail automatically snaps back to the `25,000` default budget.
- **Adaptive Execution Routing:**
  - **Full-Context Route:** Single-pass structured LangChain execution when estimated tokens fit within net input capacity.
  - **Map-Reduce Fallback:** Chunked extraction (`RecursiveCharacterTextSplitter`) and synthesis for broad coverage on oversized inputs.
  - **Chroma Vector Retrieval Fallback:** Local Chroma indexing (`data/chroma`) and top-`k` similarity search for fast, bounded-token retrieval on oversized inputs.
- **Structured Multi-Tab Study Output:** Generates Pydantic-validated outputs rendered across **Summary**, **Glossary**, and interactive **Quiz / Flashcard** tabs.
- **Local SQLite Persistence:** Saves study sessions, summaries, glossary terms, flashcards, and card review progress in a local SQLite database (`data/study_companion.db`).

---

## Tech Stack

- **Language:** Python 3.13+
- **Orchestration & LLM:** `langchain`, `langchain-groq` (`openai/gpt-oss-20b`, 131K context ceiling on Groq free tier), `langchain-text-splitters`
- **Vector Store & Persistence:** `chromadb`, `langchain-chroma`, and standard-library `sqlite3`
- **Transcript Extraction & UI:** `yt-dlp`, `streamlit`, `python-dotenv`
- **Environment Management:** `uv`

---

## Project Structure

```text
lecture-study-companion/
├── .env                          # GROQ_API_KEY and local runtime settings (gitignored)
├── .env.example                  # Environment variable template
├── .gitignore                    # Ignores .env, .venv, SQLite DB, and local Chroma store
├── pyproject.toml                # Project metadata and dependencies managed via uv
├── app.py                        # Thin Streamlit entry point wiring UI modules and state
├── src/
│   ├── __init__.py
│   ├── config/                   # Constants, token presets (1K-131K), headroom & env loader
│   │   ├── __init__.py
│   │   └── settings.py
│   ├── ingestion/                # Source loaders & normalizers (pasted text, yt-dlp transcripts)
│   │   ├── __init__.py
│   │   ├── base.py
│   │   ├── text_source.py
│   │   └── youtube_source.py
│   ├── guardrails/               # Token estimation, budget math, routing plan & >100K gate
│   │   ├── __init__.py
│   │   ├── estimator.py
│   │   └── budget_gate.py
│   ├── pipelines/                # LangChain execution strategies & structured study outputs
│   │   ├── __init__.py
│   │   ├── schemas.py            # Pydantic models for Summary, Glossary, Flashcards/Quiz
│   │   ├── full_context.py       # Single-pass chain for inputs within effective budget
│   │   ├── map_reduce.py         # Chunked map-reduce chain for oversized inputs
│   │   ├── vector_fallback.py    # Chroma indexing & top-k retrieval fallback
│   │   └── router.py             # Dispatches full-context vs. chunked/Chroma strategy
│   ├── persistence/              # SQLite schema, connection & repository CRUD operations
│   │   ├── __init__.py
│   │   ├── db.py
│   │   └── repository.py
│   └── ui/                       # Modular Streamlit views & components
│       ├── __init__.py
│       ├── sidebar.py            # Token budget slider/presets & >100K confirmation gate UI
│       ├── input_panel.py        # Text / URL input & route preview
│       └── study_tabs.py         # Summary, Glossary, and interactive Quiz/Flashcard tabs
└── data/                         # Local SQLite DB & Chroma persistence directory (gitignored)
```

---

## Getting Started

### 1. Prerequisites
- Python **3.13+** (standard GIL-enabled build recommended)
- [`uv`](https://docs.astral.sh/uv/) installed
- A free-tier [Groq API key](https://console.groq.com/)

### 2. Install Dependencies
Clone the repository and sync dependencies with `uv`:

```bash
git clone https://github.com/<your-username>/lecture-study-companion.git
cd lecture-study-companion
uv python pin 3.13
uv sync
```

### 3. Configure Environment Variables
Copy `.env.example` to `.env` and add your Groq API key:

```bash
cp .env.example .env
```

Edit `.env`:

```dotenv
GROQ_API_KEY=your_groq_api_key_here
```

### 4. Run the Application

```bash
uv run streamlit run app.py
```

---

## How It Works

1. **Configure Guardrails:** Choose a token budget (`1K–131K`, default `25K`) and oversized fallback strategy (`map_reduce` or `vector_fallback`) in the sidebar. Budgets above `100K` require explicit confirmation or snap back to `25K`.
2. **Load & Preview Source:** Paste notes or fetch captions from a URL via `yt-dlp`. The guardrail layer estimates input tokens, subtracts system/completion headroom, and previews the chosen route (`full_context`, `map_reduce`, or `vector_fallback`).
3. **Generate & Persist:** The router executes the selected LangChain pipeline, validates the response into a `StudyBundle`, and stores the session, glossary, and flashcards in `data/study_companion.db`.
4. **Study & Review:** Explore the **Summary**, filter terms in the **Glossary**, reveal answers and track card reviews in **Quiz / Flashcard**, or reload past sessions anytime from the sidebar.