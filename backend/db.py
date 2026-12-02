# Engine setup. See plan.md §2.
# DATABASE_URL picks the database: SQLite locally, or Postgres (Supabase) for Stage 3.
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, event, text

load_dotenv()
# pre_ping checks a pooled connection before using it, because a remote database
# (Supabase) closes connections that sit idle for a while.
engine = create_engine(os.environ["DATABASE_URL"], pool_pre_ping=True)
IS_POSTGRES = engine.dialect.name == "postgresql"

# SQLite ignores foreign keys unless each connection turns them on. Postgres always enforces them.
if engine.dialect.name == "sqlite":
    @event.listens_for(engine, "connect")
    def _fk_on(dbapi_conn, _):
        dbapi_conn.execute("PRAGMA foreign_keys = ON")


def fetch_all(sql, params=None):
    """Run a SELECT and return its rows as a list of dicts."""
    with engine.connect() as conn:
        return conn.execute(text(sql), params or {}).mappings().all()
