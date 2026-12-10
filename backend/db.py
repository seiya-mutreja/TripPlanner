# Engine setup. DATABASE_URL picks the database: SQLite locally, or Postgres (Supabase).
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, event, make_url, text

load_dotenv()
DATABASE_URL = os.environ["DATABASE_URL"]
IS_POSTGRES = make_url(DATABASE_URL).get_backend_name() == "postgresql"

# READ COMMITTED (Postgres's default), set explicitly. Trip saves add a row lock and a version
# check (routes/trips.py); the report reads one REPEATABLE READ snapshot (routes/report.py).
# pre_ping replaces pooled connections that Supabase closed while idle.
# SQL_ECHO=1 logs each statement with its bound parameters.
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    echo=os.environ.get("SQL_ECHO") == "1",
    # At most 10 connections: Supabase's Session pooler allows about 15 clients in total
    **({"isolation_level": "READ COMMITTED", "pool_size": 5, "max_overflow": 5} if IS_POSTGRES else {}),
)

# SQLite ignores foreign keys unless each connection turns them on. Postgres always enforces them.
if not IS_POSTGRES:
    @event.listens_for(engine, "connect")
    def _fk_on(dbapi_conn, _):
        dbapi_conn.execute("PRAGMA foreign_keys = ON")


def fetch_all(sql, params=None):
    """Run a SELECT and return its rows as a list of dicts."""
    with engine.connect() as conn:
        return conn.execute(text(sql), params or {}).mappings().all()
