# Trip Itinerary Planner (CS348)

A database-backed web app for planning trips: pick a destination, dates and a budget, build a day-by-day itinerary from a catalog of activities, and view a filtered report of trips with cost and length statistics.

**Stack:** React + Vite (`frontend/`) · FastAPI + SQLAlchemy Core (`backend/`) · SQLite locally, PostgreSQL for deployment

## Setup

**Backend** (from `backend/`):

```bash
cp .env.example .env
uv sync
uv run python init_db.py
uv run uvicorn main:app --reload
```

`init_db.py` deletes `trips.db` (if it exists) and rebuilds it from `db/schema_sqlite.sql` and `db/seed.sql`. Run it again any time you want a fresh copy of the sample data.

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
| 11/2 | Claude Code | Wrote `init_db.py` to rebuild the database from the schema and seed files | Ran it twice on a scratch database; counts matched the existing `trips.db` (18 trips, 93 itinerary rows, 5 over budget) and deleting a trip cascaded to its itinerary rows |
| 11/2 | Claude Code | Built `TripsPage` (trips table from `GET /api/trips`, over-budget highlighting, Edit links) and table CSS | Opened `/trips` in the browser: all 18 seeded trips shown, over-budget rows highlighted, no console errors |
| 11/3 | Claude Code | Reviewed the remaining plan for gaps (overlapping activities, activity/city check, DB-specific error text, Postgres reset in `init_db.py`, date-range meaning) and suggested additions | Read each suggestion against `plan.md` and the rubric; chose which to build in Stage 2 and which to leave for Stage 3 |
| 11/3 | Claude Code | Wrote `models.py` (`TripIn`, `ItineraryItem`) with checks for dates, times, day numbers within the trip, and overlapping activities | Ran 12 sample inputs (valid trips, each invalid case, an SQL-injection title) and checked each was accepted or rejected with the right message |
| 11/3 | Claude Code | Wrote trip endpoints in `routes/trips.py` (get one, create, update, delete), each save in one transaction; activities outside the trip's city roll back the whole save; `sendJSON` helper; Delete button on `TripsPage` | On a scratch database: create/update/delete checked row by row in `sqlite3`; a bad 3rd itinerary row left trip and row counts unchanged (rollback); bad update left the trip untouched; 404/409/422 cases; injection title stored as plain text; deleted a test trip through the browser |
| 11/3 | Claude Code | Built `TripFormPage` (new/edit form, itinerary rows, activities filtered by city, end time filled from duration, live cost vs budget, destination-change notice, backend errors shown) | In the browser: created a trip (overlap error shown, then fixed and saved), edited it (changed city, removed a row, added a note), confirmed rows in `sqlite3`, then deleted the test trip |
| 11/3 | Claude Code | Redesigned the frontend with a scrapbook theme (boho palette, postage stamps, postmark, compass, map backdrop) in `Decor.jsx`, `index.css`, `App.css` | Checked the trips list (desktop and phone width) and trip form (desktop) in the browser; ESLint clean; no data changed |
| 11/3 | Claude Code | Wrote the report endpoint (`routes/report.py`: filters, whitelisted sort, stats, category breakdown) and `ReportPage` (filters kept in the URL, stats, tables, empty state); trip form returns to the report with its filters | Compared trips, stats and category totals with independent hand-written SQL for 5 filter combinations (all matched); before/after: edited a matching trip from the report and saw cost, % over budget and category rows change as expected, then restored the trip; injection attempts in `sort` and `destination_id` were rejected |
