import re
from dotenv import load_dotenv
from langchain_core.prompts import ChatPromptTemplate
from langchain_groq import ChatGroq
from pydantic import BaseModel, Field

from db.connection import ReadOnlyQueryError, _validate_read_only_sql
from db.schema import get_schema_text

load_dotenv()


MODEL_NAME = "openai/gpt-oss-20b"

# Write/DDL/utility keywords that must never appear in a generated read-only query
_FORBIDDEN_KEYWORDS = re.compile(
    r"\b(INSERT|UPDATE|DELETE|DROP|ALTER|CREATE|REPLACE|TRUNCATE|ATTACH|DETACH|PRAGMA|VACUUM|BEGIN|COMMIT|ROLLBACK|SAVEPOINT)\b",
    re.IGNORECASE,
)


class SQLQueryOutput(BaseModel):
    """Structured output returned by the NL2SQL chain."""

    sql: str = Field(
        description="A single read-only SQLite SELECT or WITH query answering the user's question."
    )
    explanation: str = Field(
        description="Brief, plain-English note on what the query retrieves."
    )


def validate_generated_sql(sql: str) -> str:
    """Enforce deterministic read-only safety rules on LLM-generated SQL."""
    # Reuse connection-level structural checks (non-empty, no stacked ';', starts with SELECT/WITH/EXPLAIN)
    cleaned = _validate_read_only_sql(sql)

    # Disallow EXPLAIN for end-user queries so we only execute data-fetching SELECT/WITH queries
    if cleaned.split()[0].upper() == "EXPLAIN":
        raise ReadOnlyQueryError("EXPLAIN statements are not allowed for data queries.")

    # Block mutating/administrative keywords even inside CTEs or subqueries
    match = _FORBIDDEN_KEYWORDS.search(cleaned)
    if match:
        raise ReadOnlyQueryError(
            f"Forbidden SQL keyword detected in generated query: '{match.group(1).upper()}'."
        )

    return cleaned


def _build_sql_chain():
    """Construct the schema-aware structured NL2SQL runnable."""
    prompt = ChatPromptTemplate.from_messages(
        [
            (
                "system",
                "You are a careful SQLite SQL generator. Given a database schema and a user "
                "question, write ONE safe, read-only SQLite query (SELECT or WITH) using only "
                "the tables and columns in the schema.\n"
                "Rules:\n"
                "- Never write INSERT, UPDATE, DELETE, DROP, ALTER, CREATE, or PRAGMA.\n"
                "- Do not include multiple statements or trailing semicolons.\n"
                "- Use explicit JOINs when combining tables and aggregate functions when asked for counts/totals/averages.\n\n"
                "Database Schema:\n{schema}",
            ),
            ("human", "{question}"),
        ]
    )

    llm = ChatGroq(model=MODEL_NAME, temperature=0.0)
    structured_llm = llm.with_structured_output(SQLQueryOutput)
    return prompt | structured_llm


def generate_sql(question: str, schema_text: str | None = None) -> SQLQueryOutput:
    """Generate and validate a read-only SQLite query from a natural-language question."""
    if not question or not question.strip():
        raise ValueError("Question cannot be empty.")

    resolved_schema = schema_text if schema_text is not None else get_schema_text()
    chain = _build_sql_chain()
    result: SQLQueryOutput = chain.invoke(
        {"schema": resolved_schema, "question": question.strip()}
    )

    result.sql = validate_generated_sql(result.sql)
    return result


if __name__ == "__main__":
    sample_q = "Which department has the highest total employee salary?"
    out = generate_sql(sample_q)
    print("SQL:", out.sql)
    print("Note:", out.explanation)