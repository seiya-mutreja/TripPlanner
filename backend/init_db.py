# Rebuilds the database from db/schema_*.sql and db/seed.sql. See plan.md §3.
# Run from backend/:  uv run python init_db.py
import os
from pathlib import Path

from db import engine

DB_DIR = Path(__file__).parent / "db"


def run_script(path):
    """Run a whole .sql file (many statements) on a raw driver connection."""
    sql = path.read_text()
    conn = engine.raw_connection()
    try:
        cur = conn.cursor()
        if engine.dialect.name == "sqlite":
            cur.executescript(sql)
        else:
            cur.execute(sql)  # psycopg runs multiple statements when there are no params
        conn.commit()
    finally:
        conn.close()


def main():
    dialect = engine.dialect.name

    if dialect == "sqlite":
        # Seed IDs assume a fresh database, so start from an empty file.
        db_file = engine.url.database
        if db_file and os.path.exists(db_file):
            os.remove(db_file)
            print(f"Deleted {db_file}")

    schema = DB_DIR / f"schema_{'postgres' if dialect == 'postgresql' else 'sqlite'}.sql"
    run_script(schema)
    print(f"Ran {schema.name}")

    run_script(DB_DIR / "seed.sql")
    print("Ran seed.sql")


if __name__ == "__main__":
    main()
