# Trip Itinerary Planner (CS348)

A database-backed web app for planning trips: pick a destination, dates and a budget, build a day-by-day itinerary from a catalog of activities, and view a filtered report of trips with cost and length statistics.

**Stack:** React + Vite (`frontend/`) · FastAPI + SQLAlchemy Core (`backend/`) · SQLite locally, PostgreSQL for deployment

## Setup

**Backend** (from `backend/`):

```bash
cp .env.example .env
uv sync
rm -f trips.db
sqlite3 trips.db < db/schema_sqlite.sql
sqlite3 trips.db < db/seed.sql
uv run uvicorn main:app --reload
```

**Frontend** (from `frontend/`):

```bash
npm install
npm run dev
```

Then open http://localhost:5173.

## AI Usage

| Date | Tool | Task it helped with | How I verified / modified it |
| --- | --- | --- | --- |
| 10/26 | Claude | Project plan, schema draft, report query outline | Checked the schema against CS348 notes |
| 10/31 | Claude Code | Revised `plan.md` for the FastAPI + React stack, SQLite locally and Postgres on a GCP VM | Reviewed against the existing repo and the course rubric |
| 10/31 | Claude Code | Created the project folder structure (`backend/`, `frontend/src/pages/`, placeholder files, `.gitignore`) | Checked that `.env`, `trips.db` and `.venv` are not committed |
| 10/31 | Claude Code | Help with GitHub repo setup and opening `trips.db` in a SQLite viewer | Confirmed the push on GitHub and viewed the tables |
| 10/31 | Claude Code | Tested schema constraints (CHECK, FOREIGN KEY, UNIQUE, ON DELETE CASCADE) on a throwaway database | Each invalid insert was rejected and the cascade removed the itinerary rows |
| 10/31 | Claude Code | Generated `backend/db/seed.sql` (5 destinations, 40 activities, 18 trips, 93 itinerary rows) | SQL checks: no foreign-key errors, every activity is in its trip's city, every `day_number` is within the trip length; checked the `TripSummary` totals |
| 11/2 | Claude Code | Wrote lookup endpoints (`routes/lookups.py`), `GET /api/trips`, `fetch_all` helper in `db.py`, router wiring in `main.py` | Called each endpoint against the seeded DB; checked row counts, ordering, and that a missing `destination_id` returns 422 |
| 11/2 | Claude Code | Frontend wiring: Vite `/api` proxy, `getJSON` helper, React Router routes + nav bar in `App.jsx`, basic nav/layout CSS | Ran both servers; all routes load, `/api/trips` returns 18 trips through the proxy; ESLint clean |
