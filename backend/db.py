# Engine setup. See plan.md §2.
# DATABASE_URL picks the database: SQLite locally, or Postgres (Supabase) for Stage 3.
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, event, make_url, text

load_dotenv()
DATABASE_URL = os.environ["DATABASE_URL"]
IS_POSTGRES = make_url(DATABASE_URL).get_backend_name() == "postgresql"

# Isolation (plan.md §9): every transaction runs at READ COMMITTED, Postgres's default, stated
# here so it's a deliberate choice. Each statement sees the data committed when it starts.
# What READ COMMITTED alone doesn't cover is handled where it matters:
#   * saving a trip locks the trip's row first (SELECT ... FOR UPDATE in routes/trips.py)
#   * a save made from an out-of-date form is refused (the version check in routes/trips.py)
#   * the report reads one snapshot for all three of its queries (REPEATABLE READ in routes/report.py)
# SQLite has no isolation levels to choose: it lets only one transaction write at a time.
# pre_ping checks a pooled connection before using it, because a remote database
# (Supabase) closes connections that sit idle for a while.
engine = create_engine(
    DATABASE_URL,
    pool_pre_ping=True,
    **({"isolation_level": "READ COMMITTED"} if IS_POSTGRES else {}),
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
