from pathlib import Path
import sqlite3

from db.seed import DB_PATH, seed_database


def _fetch_table_names(conn: sqlite3.Connection) -> list[str]:
    """Return user-defined table names (excluding SQLite internal tables)."""
    rows = conn.execute(
        """
        SELECT name
        FROM sqlite_master
        WHERE type = 'table' AND name NOT LIKE 'sqlite_%'
        ORDER BY name
        """
    ).fetchall()
    return [row[0] for row in rows]


def _format_table_schema(conn: sqlite3.Connection, table_name: str) -> str:
    """Format columns, types, constraints, and foreign keys for a single table."""
    # PRAGMA table_info returns: (cid, name, type, notnull, dflt_value, pk)
    columns = conn.execute(f"PRAGMA table_info({table_name})").fetchall()
    # PRAGMA foreign_key_list returns: (id, seq, table, from, to, on_update, on_delete, match)
    foreign_keys = conn.execute(f"PRAGMA foreign_key_list({table_name})").fetchall()

    fk_by_col = {fk[3]: (fk[2], fk[4]) for fk in foreign_keys}

    lines = [f"Table: {table_name}", "Columns:"]
    for _, col_name, col_type, notnull, default_val, pk in columns:
        type_str = col_type if col_type else "ANY"
        flags: list[str] = []
        if pk:
            flags.append("PRIMARY KEY")
        if notnull and not pk:
            flags.append("NOT NULL")
        if default_val is not None:
            flags.append(f"DEFAULT {default_val}")
        if col_name in fk_by_col:
            ref_table, ref_col = fk_by_col[col_name]
            flags.append(f"FK -> {ref_table}.{ref_col}")

        flag_text = f" ({', '.join(flags)})" if flags else ""
        lines.append(f"  - {col_name}: {type_str}{flag_text}")

    return "\n".join(lines)


def get_schema_text(db_path: Path = DB_PATH) -> str:
    """Extract and format the full database schema as prompt-ready text."""
    if not db_path.exists():
        seed_database(db_path)

    with sqlite3.connect(db_path) as conn:
        table_names = _fetch_table_names(conn)
        if not table_names:
            return "No tables found in database."

        formatted_tables = [_format_table_schema(conn, name) for name in table_names]

    return "\n\n".join(formatted_tables)


if __name__ == "__main__":
    print(get_schema_text())