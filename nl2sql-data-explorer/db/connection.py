# ---------------------------------------------------------------------------
# `params`: values to bind to the `?` placeholders in `sql` (positional).
#
#   - Must be a tuple; its length must equal the number of `?` markers.
#   - Allowed element types: None, int, float, str, bytes, bool (bool -> 0/1).
#   - Order matters: the 1st element fills the 1st `?`, the 2nd fills the 2nd, ...
#
# Examples:
#
#   run_readonly_query("SELECT * FROM users WHERE id = ?", (42,))
#       # binds 42 to the single `?`
#
#   run_readonly_query(
#       "SELECT * FROM orders WHERE user_id = ? AND status = ?",
#       (42, "shipped"),
#   )
#       # 1st `?` <- 42, 2nd `?` <- "shipped"
#
#   run_readonly_query("SELECT * FROM users WHERE name = ?", ("O'Brien",))
#       # quotes/backslashes are safe; SQLite handles escaping for you
#
#   run_readonly_query("SELECT * FROM events WHERE id IN (?, ?, ?)", (1, 2, 3))
#       # one `?` per value; do NOT interpolate a list like "(1,2,3)" into the SQL
#
#   run_readonly_query("SELECT * FROM users")            # no placeholders -> ()
#   run_readonly_query("SELECT * FROM users", ())        # same thing
#   run_readonly_query("SELECT * FROM users", None)      # NOT allowed by the type hint
#
# Do NOT build SQL with f-strings/`%`/`.format()` to inject values — always use
# `?` + `params`. The read-only guard only inspects the SQL text; parameter
# binding is what keeps values from being interpreted as SQL.
#
# Note: this function only supports positional `?` placeholders. Named
# placeholders (":id", "$id", "@id") would require passing a dict, which the
# current `tuple[Any, ...]` signature does not allow.
# ---------------------------------------------------------------------------

from pathlib import Path
import sqlite3
from typing import Any

from db.seed import DB_PATH, seed_database


class ReadOnlyQueryError(ValueError):
    """Raised when a query violates read-only execution rules."""


def _validate_read_only_sql(sql: str) -> str:
    """Basic structural check before hitting SQLite's read-only connection."""
    cleaned = sql.strip().rstrip(";").strip()
    if not cleaned:
        raise ReadOnlyQueryError("Query cannot be empty.")

    # Reject stacked statements (semicolons inside the query)
    if ";" in cleaned:
        raise ReadOnlyQueryError("Multiple SQL statements are not allowed.")

    first_keyword = cleaned.split()[0].upper()
    if first_keyword not in {"SELECT", "WITH", "EXPLAIN"}:
        raise ReadOnlyQueryError(
            f"Only read-only SELECT/WITH queries are allowed, got '{first_keyword}'."
        )

    return cleaned


def get_readonly_connection(db_path: Path = DB_PATH) -> sqlite3.Connection:
    """Open a SQLite connection in read-only URI mode."""
    if not db_path.exists():
        seed_database(db_path)

    # Convert the file path to a URI (e.g., file:///.../explorer.db) and append '?mode=ro' to enforce read-only access
    uri = f"{db_path.resolve().as_uri()}?mode=ro"
    # Connect to SQLite with uri=True so it parses the '?mode=ro' flag instead of treating it as a literal filename
    conn = sqlite3.connect(uri, uri=True)
    # Format query results as sqlite3.Row objects so columns can be accessed by name (like a dict) instead of just index
    conn.row_factory = sqlite3.Row
    return conn


def run_readonly_query(
    sql: str,
    params: tuple[Any, ...] = (),
    db_path: Path = DB_PATH,
) -> tuple[list[str], list[dict[str, Any]]]:
    """Execute a read-only SQL query and return (columns, rows_as_dicts)."""
    validated_sql = _validate_read_only_sql(sql)

    try:
        with get_readonly_connection(db_path) as conn:
            cursor = conn.execute(validated_sql, params)
            columns = [desc[0] for desc in cursor.description] if cursor.description else []
            rows = [dict(row) for row in cursor.fetchall()]
            return columns, rows
    except sqlite3.Error as exc:
        raise ReadOnlyQueryError(f"SQLite execution failed: {exc}") from exc