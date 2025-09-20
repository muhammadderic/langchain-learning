from pathlib import Path
import sqlite3

DB_PATH = Path(__file__).resolve().parent.parent / "data" / "explorer.db"


SCHEMA_SQL = """
PRAGMA foreign_keys = ON;

CREATE TABLE IF NOT EXISTS departments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL UNIQUE,
    budget_usd REAL NOT NULL
);

CREATE TABLE IF NOT EXISTS employees (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    role TEXT NOT NULL,
    salary_usd REAL NOT NULL,
    department_id INTEGER NOT NULL,
    FOREIGN KEY (department_id) REFERENCES departments (id)
);

CREATE TABLE IF NOT EXISTS projects (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    name TEXT NOT NULL,
    status TEXT NOT NULL CHECK (status IN ('active', 'completed', 'planned')),
    department_id INTEGER NOT NULL,
    budget_usd REAL NOT NULL,
    FOREIGN KEY (department_id) REFERENCES departments (id)
);
"""


def seed_database(db_path: Path = DB_PATH, reset: bool = False) -> Path:
    """Create and seed the SQLite database idempotently."""
    db_path.parent.mkdir(parents=True, exist_ok=True)
    if reset and db_path.exists():
        db_path.unlink()

    with sqlite3.connect(db_path) as conn:
        conn.executescript(SCHEMA_SQL)

        existing = conn.execute("SELECT COUNT(*) FROM departments").fetchone()[0]
        if existing == 0:
            conn.executemany(
                "INSERT INTO departments (name, budget_usd) VALUES (?, ?)",
                [
                    ("Engineering", 450000.0),
                    ("Data", 280000.0),
                    ("Product", 190000.0),
                ],
            )
            conn.executemany(
                "INSERT INTO employees (name, role, salary_usd, department_id) VALUES (?, ?, ?, ?)",
                [
                    ("Maya Lin", "Backend Engineer", 125000.0, 1),
                    ("Noah Patel", "Platform Engineer", 132000.0, 1),
                    ("Liam O'Connor", "Data Analyst", 98000.0, 2),
                    ("Sofia Rossi", "ML Engineer", 138000.0, 2),
                    ("Ethan Brooks", "Product Manager", 118000.0, 3),
                ],
            )
            conn.executemany(
                "INSERT INTO projects (name, status, department_id, budget_usd) VALUES (?, ?, ?, ?)",
                [
                    ("Query Engine v2", "active", 1, 140000.0),
                    ("Warehouse Migration", "completed", 2, 110000.0),
                    ("Self-Serve Analytics", "active", 2, 85000.0),
                    ("Q3 Roadmap", "planned", 3, 45000.0),
                ],
            )
        conn.commit()

    return db_path


if __name__ == "__main__":
    created = seed_database()
    print(f"Seeded database at: {created}")