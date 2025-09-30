# Receipt to Sheet Parser Project

A lightweight Streamlit application that extracts structured header and line-item data from digital receipt and invoice PDFs using `pdfplumber`, LangChain (`ChatPromptTemplate` + `.with_structured_output()`), Pydantic validation, and Groq's free-tier API (`openai/gpt-oss-20b`), then exports verified rows to `.csv` or `.xlsx`.

## Features
- **Digital PDF Text Extraction:** Reads selectable text from multi-page PDFs via `pdfplumber` (no OCR or vision models required).
- **Schema-Enforced LLM Extraction:** Uses a deterministic LCEL chain (`prompt | llm.with_structured_output(ReceiptData)`) with Pydantic validation (`Decimal` monetary amounts, ISO dates, 3-letter currency codes).
- **Interactive Review & Editing:** Inspect raw PDF text previews and edit extracted line items in `st.data_editor` before downloading.
- **In-Memory Spreadsheet Export:** Download clean `.csv` or multi-sheet `.xlsx` files generated via `pandas` and `openpyxl`.

## Project Structure
```text
receipt-to-sheet-parser/
├── .env
├── pyproject.toml
├── README.md
├── app.py
├── src/receipt_parser/
│   ├── config.py
│   ├── schemas.py
│   ├── pdf_reader.py
│   ├── prompts.py
│   ├── chain.py
│   └── exporter.py
├── ui/
│   ├── uploader.py
│   └── editor.py
└── tests/
    ├── sample_receipts/
    └── test_chain.py
```

## Setup & Running Locally (Windows / `uv`)

1. **Install dependencies:**PowerShell
    ```powershell
    uv sync
    ```
    
2. **Configure environment variables:**
Create a `.env` file in the project root:Code snippet
    ```
    GROQ_API_KEY=your_groq_api_key_here
    ```
    
3. **Run unit tests:**PowerShell
    ```powershell
    uv run --with pytest pytest tests/ -v
    ```
    
4. **Launch the Streamlit app:**PowerShell
    ```powershell
    uv run streamlit run app.py
    ```