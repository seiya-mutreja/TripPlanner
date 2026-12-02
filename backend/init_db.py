# Rebuilds the database from db/schema_*.sql, db/indexes.sql and db/seed.sql. See plan.md §3.
# Run from backend/:  uv run python init_db.py
# WARNING: this deletes every row in the database DATABASE_URL points at, including Supabase.
import os
from pathlib import Path

from db import engine

DB_DIR = Path(__file__).parent / "db"

# Children before parents, so nothing is dropped while another table still refers to it.
# The view goes first because it reads from the tables.
POSTGRES_DROP = """
    DROP VIEW  IF EXISTS TripSummary;
    DROP TABLE IF EXISTS TripTravelers, TripActivities, Sessions, Trips,
                         Activities, Users, Categories, Destinations CASCADE;
"""


def run_script(sql):
    """Run a whole .sql script (many statements) on a raw driver connection."""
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

    # The seed's IDs assume empty tables numbered from 1, so start from scratch.
    if dialect == "sqlite":
        db_file = engine.url.database
        if db_file and os.path.exists(db_file):
            os.remove(db_file)
            print(f"Deleted {db_file}")
    elif dialect == "postgresql":
        # Drop only this app's objects, not the whole public schema: on Supabase that
        # schema also holds the permissions its own services rely on.
        run_script(POSTGRES_DROP)
        print(f"Dropped the old tables on {engine.url.host}")
    else:
        raise SystemExit(f"Unsupported database: {dialect}")

    schema = DB_DIR / f"schema_{'postgres' if dialect == 'postgresql' else 'sqlite'}.sql"
    run_script(schema.read_text())
    print(f"Ran {schema.name}")

    run_script((DB_DIR / "indexes.sql").read_text())
    print("Ran indexes.sql")

    run_script((DB_DIR / "seed.sql").read_text())
    print("Ran seed.sql")


if __name__ == "__main__":
    main()
