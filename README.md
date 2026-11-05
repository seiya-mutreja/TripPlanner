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

## Logging in

Sign up with any email, or use a demo account from `db/seed.sql`. All six share one password:

- **Password:** `ZggsgjFKq4Vd`
- **Emails:** `alex.chen@example.com`, `priya.patel@example.com`, `jordan.smith@example.com`, `maria.garcia@example.com`, `sam.okafor@example.com`, `taylor.kim@example.com`

These demo accounts hold only sample data. Don't reuse this password anywhere else.

**How login is protected:**

- Passwords are stored only as Argon2 hashes.
- The session token lives in an `HttpOnly`, `SameSite=Lax` cookie, and the database stores only its SHA-256 hash.
- Sessions expire after 7 days and end on logout.
- Set `COOKIE_SECURE=true` when serving over HTTPS.
- All SQL uses bound parameters, and every trip query is limited to the logged-in user.
- A wrong password and an unknown email give the same error. Five failed logins lock that email out for 15 minutes.

**Who can do what on a trip:**

| | Creator | Traveler who has joined | Everyone else |
| --- | --- | --- | --- |
| View and edit the trip and itinerary | Yes | Yes | No (404) |
| Change the travelers, delete the trip | Yes | No | No (404) |

**How someone joins a trip:** the creator adds them by name, gets a one-time invite code and sends it to them. They enter it on the Join a Trip page, with an account under any email. Codes are random, stored only as a SHA-256 hash, work once and expire after 14 days. Replacing a code or removing the traveler cancels it. Email addresses never grant access to a trip, because they aren't verified.

## Known limitations

- **Email addresses aren't verified**, so an account's email doesn't prove who owns it. This doesn't affect trip access, which needs an invite code.
- **Anyone holding an invite code can use it**, so send it only to that person. If it goes astray before it's used, replace it.
- **Sign-up reveals if an email is already registered**, because it says the account exists.
- **The failed-attempt counters for logins and invite codes are kept in memory**, so they reset when the server restarts and aren't shared between server processes.
- **Sign-up has no rate limit.**
- **There's no password reset or password change**, because both need a mail service or more account pages.
- **The report's Traveler filter matches by name**, so one person listed under two names appears twice.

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
| 11/4 | Claude Code | Replaced the trips table with clickable stamp cards (`TripsPage`, `TripScene` artwork); moved Delete into edit mode | In the browser: 4 per row at desktop width, 1 on a phone; clicked through to the right trip; cancelled and confirmed deletes from the trips page and report; tested a very long title |
| 11/4 | Claude Code | Added login (`auth.py`, `routes/auth.py`, `AuthPage`: Argon2 hashes, hashed session tokens, `HttpOnly` cookie) and several travelers per trip (`Users`, `Sessions`, `TripTravelers` tables, travelers section in the form); limited every trip query to the logged-in user | Scripted API checks on a scratch database: logged-out requests get 401, other users' trips get 404, companion and owner permissions, email linking at sign-up, lockout, rollback, logout, expired sessions; then tested the pages in the browser |
| 11/4 | Claude Code | Added 8 seed trips (33 itinerary rows) for the Alex Chen demo account, so the report has more to filter when logged in | SQL checks: no foreign-key errors, every activity in its trip's city, every day within the trip, no overlaps, times match activity durations, every trip has its owner as a traveler; compared the report's numbers in the browser with SQL |
| 11/4 | Claude Code | Replaced email linking with one-time invite codes (`create_invite`, `redeem_invite`, `JoinPage`, codes in the trip form); travelers keep their ids when the form is saved | Scripted API checks on a scratch database: signing up with an email gives no trips, codes work once, expire and can be replaced, only the owner can create them, guessing locks out, only the hash is stored, removing a traveler revokes access; then tested the flow in the browser |
