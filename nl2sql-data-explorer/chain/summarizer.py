import json
from typing import Any

from dotenv import load_dotenv
from langchain_core.output_parsers import StrOutputParser
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq

load_dotenv()

MODEL_NAME = "openai/gpt-oss-20b"
MAX_ROWS_FOR_PROMPT = 50


def _format_rows_for_prompt(
    columns: list[str],
    rows: list[dict[str, Any]],
    max_rows: int = MAX_ROWS_FOR_PROMPT,
) -> tuple[str, bool]:
    """Serialize query rows cleanly for the prompt and flag if truncated."""
    if not rows:
        return "[]", False

    truncated = len(rows) > max_rows
    sample_rows = rows[:max_rows]
    payload = {
        "columns": columns,
        "returned_row_count": len(rows),
        "included_row_count": len(sample_rows),
        "rows": sample_rows,
    }
    return json.dumps(payload, default=str, indent=2), truncated


def _build_summarizer_chain():
    """Compose prompt, Groq chat model, and string parser using LCEL."""
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are a concise data analyst. Summarize SQL query results to answer the "
                "user's question accurately using ONLY the provided query results.\n"
                "Rules:\n"
                "- Be concise, clear, and factual.\n"
                "- Do not invent numbers, rows, or facts not present in the results.\n"
                "- If there are zero rows, clearly state that no matching records were found.\n"
                "- If results were truncated, note that the summary reflects the first subset shown.",
            ),
            (
                "human",
                "Question: {question}\n\n"
                "Executed SQL:\n{sql}\n\n"
                "Query Results (JSON):\n{results_json}\n\n"
                "Truncated: {truncated}",
            ),
        ]
    )

    llm = ChatGroq(model=MODEL_NAME, temperature=0.2)
    return prompt | llm | StrOutputParser()


def summarize_results(
    question: str,
    sql: str,
    columns: list[str],
    rows: list[dict[str, Any]],
) -> str:
    """Turn a question, SQL query, and result rows into a concise written summary."""
    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    if not rows:
        return "No matching records were returned for your question."

    results_json, truncated = _format_rows_for_prompt(columns, rows)
    chain = _build_summarizer_chain()
    return chain.invoke(
        {
            "question": question.strip(),
            "sql": sql.strip(),
            "results_json": results_json,
            "truncated": str(truncated),
        }
    ).strip()



if __name__ == "__main__":
    sample_summary = summarize_results(
        question="Which department has the highest total employee salary?",
        sql="SELECT d.name, SUM(e.salary_usd) AS total_salary FROM departments d JOIN employees e ON d.id = e.department_id GROUP BY d.id, d.name ORDER BY total_salary DESC LIMIT 1",
        columns=["name", "total_salary"],
        rows=[{"name": "Engineering", "total_salary": 257000.0}],
    )
    print("Sample Summary:\n", sample_summary)