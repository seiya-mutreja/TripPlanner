# Engine setup + SQLite foreign-key pragma. See plan.md §2.
import os
from dotenv import load_dotenv
from sqlalchemy import create_engine, event, text

load_dotenv()
engine = create_engine(os.environ["DATABASE_URL"])

if engine.dialect.name == "sqlite":
    @event.listens_for(engine, "connect")
    def _fk_on(dbapi_conn, _):
        dbapi_conn.execute("PRAGMA foreign_keys = ON")
