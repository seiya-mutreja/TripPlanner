# Trip Itinerary Planner (CS348)

A database-backed web app for planning trips: pick a destination, dates and a budget, build a day-by-day itinerary from a catalog of activities, and view a filtered report of trips with cost and length statistics.

**Live app:** https://trip-planner-web-854352479379.us-central1.run.app (the first load can take a few seconds while the server starts)

**Stack:** React + Vite (`frontend/`) · FastAPI + SQLAlchemy Core with raw SQL (`backend/`) · PostgreSQL on Supabase, or SQLite for quick local runs

**Layout:**

- `backend/db/`: `schema_postgres.sql`, `schema_sqlite.sql`, `indexes.sql`, `seed.sql`
- `backend/routes/`: API endpoints (`trips.py`, `report.py`, `lookups.py`, `auth.py`)
- `backend/models.py`: request validation
- `backend/index_demo.py`, `backend/txn_demo.py`: index and concurrency evidence
- `frontend/src/pages/`: the app's pages
- `backend/Dockerfile`, `frontend/Dockerfile`, `frontend/nginx/`: deployment

## Setup

**You'll need:** Python 3.12, [uv](https://docs.astral.sh/uv/) and Node.js.

**Backend** (from `backend/`):

```bash
cp .env.example .env
uv sync
uv run python init_db.py
uv run uvicorn main:app --reload
```

**Database:** `.env.example` defaults to a local SQLite file (`trips.db`). To use Postgres instead:

1. In Supabase, open **Connect** and copy the **Session pooler** URL (port 5432).
2. Set `DATABASE_URL=postgresql+psycopg://...` in `.env`. The commented line in `.env.example` shows the format.

`init_db.py` rebuilds whichever database `DATABASE_URL` points at, from the schema, `indexes.sql` and `seed.sql`. **It deletes the app's existing data there.** Run it again any time you want a fresh copy of the sample data.

**Frontend** (from `frontend/`):

```bash
npm install
npm run dev
```

Then open http://localhost:5173.

## Deployment

The app runs on Google Cloud Run as two services, with the database on Supabase:

```
Browser → trip-planner-web (nginx) → /api/* → trip-planner-api (FastAPI) → Supabase Postgres
```

- **Frontend** (`frontend/Dockerfile`): Node builds the React app, and nginx serves it and forwards `/api/` to the backend. The browser only ever talks to one site, so the login cookie works without CORS or third-party cookies.
- **Backend** (`backend/Dockerfile`): FastAPI on uvicorn. The database URL comes from Google Secret Manager, and `COOKIE_SECURE=true` limits the login cookie to HTTPS. It runs as one instance, because the failed-login counters are kept in memory.
- **Health check:** `/api/health` confirms the API can reach the database.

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

|  | Creator | Traveler who has joined | Everyone else |
| --- | --- | --- | --- |
| View and edit the trip and itinerary | Yes | Yes | No (404) |
| Change the travelers, delete the trip | Yes | No | No (404) |

**How someone joins a trip:** each trip has one invite code, which only its creator can see, on the trip's edit page. They share it, and anyone who enters it on the Join a Trip page appears on the trip under their own account name. The code works for any number of people, so it suits group invites, and stops working after 24 hours or as soon as the creator replaces it. Email addresses never grant access to a trip, because they aren't verified. The creator can also list someone by name only, which gives them no access.

## Known limitations

- **Email addresses aren't verified**, so an account's email doesn't prove who owns it. This doesn't affect trip access, which needs an invite code.
- **Anyone holding a trip's current invite code can join**, and any number of people can use it for 24 hours. If it reaches the wrong person, get a new code and remove anyone who shouldn't be on the trip. Replacing a code doesn't remove people who already joined.
- **Invite codes are stored as plain text**, unlike passwords and session tokens, because the creator needs to see the current code at any time. Anyone who reads the database could use an unexpired code.
- **A name listed by the creator isn't connected to a later join.** If someone is listed by name and then joins, they appear twice until the creator removes the name.
- **Sign-up reveals if an email is already registered**, because it says the account exists.
- **The failed-attempt counters for logins and invite codes are kept in memory**, so they reset when the server restarts and aren't shared between server processes.
- **Sign-up has no rate limit.**
- **There's no password reset or password change**, because both need a mail service or more account pages.
- **The report's Traveler filter matches by name**, so one person listed under two names appears twice.

## SQL injection protection

**Access method:** SQLAlchemy 2.1 Core with `text()`, the psycopg 3 driver, and PostgreSQL (SQLite locally). There's no ORM, but the protection is the same one an ORM relies on: bound parameters. Every value from a user is passed to the database separately from the SQL text, so it can only ever be treated as data.

How each layer does this:

1. **SQLAlchemy** `text()`**:** every query in `routes/` and `auth.py` is a fixed string with `:name` placeholders, and the values go in a separate dict, e.g. `conn.execute(text("SELECT ... WHERE email = :email"), {"email": body.email})`.
   - The `text()`[ reference](https://docs.sqlalchemy.org/en/21/core/sqlelement.html#sqlalchemy.sql.expression.text) documents `:name` as the way to specify bind parameters.
   - The tutorial's [Sending Parameters](https://docs.sqlalchemy.org/en/21/tutorial/dbapi_transactions.html#sending-parameters) section ("Always use bound parameters") says values should always go in as parameters rather than being written into the SQL string, and names this as the way to avoid SQL injection when data is untrusted.
2. **psycopg 3:** SQLAlchemy hands psycopg the SQL with `%(name)s` placeholders, plus the values. Running the server with `SQL_ECHO=1` shows both, on separate log lines.
   - psycopg's [Passing parameters to SQL queries](https://www.psycopg.org/psycopg3/docs/basic/params.html#danger-sql-injection) warns never to merge values into a query with `%` or `+`, because that is what makes SQL injection possible. The app never does this with user input.
   - psycopg 3 uses [server-side binding](https://www.psycopg.org/psycopg3/docs/basic/from_pg2.html#server-side-binding): it "sends the query and the parameters to the server separately".
3. **PostgreSQL:** the [extended query protocol](https://www.postgresql.org/docs/current/protocol-flow.html#PROTOCOL-FLOW-EXT-QUERY) parses the query text first (a Parse message), and the parameter values only arrive afterwards (a Bind message). The query's structure is fixed before any value is seen, so a value can't add SQL to it.

**Places where SQL text is built in Python**, and why each is safe:

| Where | What is inserted into the SQL text | Why user input can't get in |
| --- | --- | --- |
| `routes/report.py` → `build_filter` | `WHERE` conditions for the filters that are set | Each condition is a fixed string written in the code. The filter values go into `params`. |
| `routes/report.py` → `IN :cats` | One placeholder per chosen category | Uses `bindparam("cats", expanding=True)`. Per the `bindparam`[ reference](https://docs.sqlalchemy.org/en/21/core/sqlelement.html#sqlalchemy.sql.expression.bindparam.params.expanding), this turns the list into a matching number of parameter slots, so the ids are still bound values. |
| `routes/report.py` → `ORDER_BY` | The sort columns | Column names can't be bound parameters, so `sort` only picks a key from a fixed dict, and an unknown key gets a 400. |
| `VISIBLE_TO_USER`, `SET_NEW_INVITE`, `TIME_PARAM`, `FOR_UPDATE` | Fixed fragments of SQL | They are constants in the code and contain only `:name` placeholders. |

**Extra layers:**

- Pydantic checks every input's type and range before any SQL runs. For example, `destination_id=1 OR 1=1` is rejected with a 422 because it isn't an integer.
- Supabase's public REST API can't read the tables: Row Level Security is on and access is revoked in `schema_postgres.sql`.

**Tested:**

- A trip titled `'; DROP TABLE Trips; --` is stored and shown as plain text.
- Logging in with the email `' OR 1=1 --` is rejected.
- `/report?traveler=' OR '1'='1` matches 0 trips, not all of them.
- `sort=title;DROP TABLE Trips` returns a 400.

## Indexes

`backend/db/indexes.sql` adds three indexes, each for a query the app runs often. Primary keys and UNIQUE constraints already have indexes, for example `Users(email)` for login and `Trips(invite_code)` for joining. The UNIQUE constraints on `TripActivities` and `TripTravelers` start with `trip_id`, so loading one trip's itinerary or travelers needs no extra index.

| Index | Query it serves | Without → with (50,000 trips) |
| --- | --- | --- |
| `TripTravelers(user_id, trip_id)` | "Which trips is this user on?", used by the trips list, trip page, report and travelers dropdown. The existing UNIQUE `(trip_id, user_id)` index starts with the wrong column. | Trips list 3.5 → 0.8 ms; travelers dropdown 2.9 → 0.15 ms (index-only scan) |
| `Activities(destination_id, name)` | The activity dropdown: `WHERE destination_id = :dest ORDER BY name`, returned already sorted | 1.8 → 0.08 ms |
| `Sessions(expires_at)` | The expired-session cleanup on every login and sign-up | 3.1 → 0.03 ms |

**Evidence:** `uv run python index_demo.py` (from `backend/`, Postgres).

- It adds 50,000 trips inside one transaction, because with the 26 seed trips Postgres reads whole tables anyway.
- It prints the `EXPLAIN ANALYZE` plan of each query, first without and then with its index, and then rolls everything back.
- In the plans, sequential scans (and a skip scan of the wrong-column index) become scans of the new indexes.

**Tried and rejected:** an index on `Trips(destination_id, start_date)`, meant for the report's filters, only went from 51 to 42 ms. The real cost is that the `TripSummary` view totals every trip in the chosen city before keeping only the user's trips, which a query rewrite would fix rather than an index.

## Transactions, concurrent access and isolation levels

Concurrency is a real concern here, because a trip is shared: everyone who has joined with the invite code can edit it, from their own browser, at the same time. All of the following applies on Postgres, which is the database the app runs on.

### Transactions

Every write runs inside one `with engine.begin() as conn:` block. SQLAlchemy [commits at the end of the block, or rolls back if an exception is raised](https://docs.sqlalchemy.org/en/21/tutorial/dbapi_transactions.html#committing-changes).

- **Saving a trip** (`create_trip` / `update_trip` in `routes/trips.py`) writes the `Trips` row, its `TripActivities` and its `TripTravelers` in that one transaction. If any itinerary row is invalid (an activity from another city, or two activities in the same slot), the route raises an error and the whole save is undone, so a trip is never half-saved.
- **Other writes** are one transaction each: deleting a trip (`ON DELETE CASCADE` removes its rows in the same transaction), joining with a code, changing the invite code, and signing up.

### Isolation level: READ COMMITTED, plus targeted protection

The app runs at **READ COMMITTED**, Postgres's [default level](https://www.postgresql.org/docs/current/transaction-iso.html#XACT-READ-COMMITTED). It is set explicitly with `create_engine(isolation_level=...)` in `db.py`, so it's a stated choice rather than an accident.

- At this level, each statement sees only the data committed before that statement began.
- A transaction that wants to change a row someone else is changing waits for the other transaction to commit or roll back.
- Saves to *different* trips never wait for each other, and reads never block writes.

On its own, READ COMMITTED would leave these problems in this app. Each one is handled where it occurs:

| Concurrent situation | What would go wrong | What the app does |
| --- | --- | --- |
| Two travelers save the same trip at the same moment | Both saves delete and re-insert the itinerary at once | `lock_trip_or_404` starts every change to a trip with `SELECT ... FOR UPDATE` on its `Trips` row. A [row lock](https://www.postgresql.org/docs/current/explicit-locking.html#LOCKING-ROWS) stops other transactions from locking or changing that row until this transaction ends, so the second save waits, then runs. |
| B saves a form loaded before A's save | B's form silently overwrites A's changes (a "lost update"). No lock can prevent this, because loading and saving are separate requests. | **Optimistic check:** `Trips.version` is sent with the form, and `UPDATE ... SET version = version + 1 WHERE trip_id = :id AND version = :version` changes 0 rows if anyone saved since. That 0 becomes a 409 "Someone else saved changes… reload" message. |
| The owner removes B while B's save waits for the lock | B passed the "is on this trip" check before the lock, so the save would still go through | The lock is taken *first*, and membership is checked in a *separate* statement after it. Under READ COMMITTED that statement sees the latest committed travelers, so B gets a 404 and nothing is saved. |
| A trip is saved while the report runs its 3 queries (trips, stats, category totals) | At READ COMMITTED each query sees its own moment, so the totals could disagree with the trip list | The report runs at **REPEATABLE READ** for its one connection (`Connection.execution_options(isolation_level=...)`, reset when the connection returns to the pool). [Repeatable Read](https://www.postgresql.org/docs/current/transaction-iso.html#XACT-REPEATABLE-READ) gives all three queries one snapshot. Because the transaction only reads, it never gets a serialization failure. |

### Why not SERIALIZABLE (or REPEATABLE READ) for everything?

- [Serializable](https://www.postgresql.org/docs/current/transaction-iso.html#XACT-SERIALIZABLE) would also detect these conflicts, but by aborting one of the transactions with a serialization failure. Postgres says applications at that level must be ready to retry such transactions, so every write path would need a retry loop, and users could see failures under load.
- It still wouldn't catch the stale-form case, which spans two requests. That needs the version check anyway.
- A row lock only on the trip being saved, plus the version check, gives the same correctness here. It only makes people wait when they save the *same* trip at the same moment, and it gives clear messages instead of retries.
- REPEATABLE READ is used only where its one snapshot is needed, the report, and only for reading, which is where it is cheap.

**SQLite (local development only)** has no isolation levels to choose: it allows one writing transaction at a time for the whole database. `FOR UPDATE` is added only on Postgres. The version check works on both.

**Demonstrated by** `backend/txn_demo.py` (`uv run python txn_demo.py`, Postgres), which runs each situation in the table through the real API:

- The second save waits about 3 s, then succeeds.
- The stale save gets a 409, and the first save survives.
- The removed traveler's save gets a 404.
- After a concurrent save, REPEATABLE READ keeps its first numbers while READ COMMITTED sees the new ones.

## AI Usage

| Date | Tool | Task it helped with | How it was verified |
| --- | --- | --- | --- |
| 10/26 | Claude | Project plan, schema draft, report query outline | Checked the schema against CS348 notes |
| 10/31 | Claude Code | Revised the project plan for the FastAPI + React stack, SQLite locally and Postgres on a GCP VM | Reviewed against the existing repo and the course rubric |
| 10/31 | Claude Code | Created the project folder structure (`backend/`, `frontend/src/pages/`, placeholder files, `.gitignore`) | Checked that `.env`, `trips.db` and `.venv` are not committed |
| 10/31 | Claude Code | Help with GitHub repo setup and opening `trips.db` in a SQLite viewer | Confirmed the push on GitHub and viewed the tables |
| 10/31 | Claude Code | Tested schema constraints (CHECK, FOREIGN KEY, UNIQUE, ON DELETE CASCADE) on a throwaway database | Each invalid insert was rejected and the cascade removed the itinerary rows |
| 10/31 | Claude Code | Generated `backend/db/seed.sql` (5 destinations, 40 activities, 18 trips, 93 itinerary rows) | SQL checks: no foreign-key errors, every activity is in its trip's city, every `day_number` is within the trip length; checked the `TripSummary` totals. Also did some trial queries to check the seed data's return values. |
| 11/2 | Claude Code | Wrote lookup endpoints (`routes/lookups.py`), `GET /api/trips`, `fetch_all` helper in `db.py`, router wiring in `main.py` | Called each endpoint against the seeded DB; checked row counts, ordering, and that a missing `destination_id` returns 422 |
| 11/2 | Claude Code | Frontend wiring: Vite `/api` proxy, `getJSON` helper, React Router routes + nav bar in `App.jsx`, basic nav/layout CSS | Ran both servers; all routes load, `/api/trips` returns 18 trips through the proxy; ESLint clean. Did a review of the frontend, noted changes to be made later. |
| 11/2 | Claude Code | Wrote `init_db.py` to rebuild the database from the schema and seed files | Ran it twice on a scratch database; counts matched the existing `trips.db` (18 trips, 93 itinerary rows, 5 over budget) and deleting a trip cascaded to its itinerary rows |
| 11/2 | Claude Code | Built `TripsPage` (trips table from `GET /api/trips`, over-budget highlighting, Edit links) and table CSS | Opened `/trips` in the browser: all 18 seeded trips shown, over-budget rows highlighted, no console errors |
| 11/3 | Claude Code | Reviewed the remaining plan for gaps (overlapping activities, activity/city check, DB-specific error text, Postgres reset in `init_db.py`, date-range meaning) and suggested additions | I decided which suggestions to go ahead with |
| 11/3 | Claude Code | Wrote `models.py` (`TripIn`, `ItineraryItem`) with checks for dates, times, day numbers within the trip, and overlapping activities | Ran 12 sample inputs (valid trips, each invalid case, an SQL-injection title) and checked each was accepted or rejected with the right message. |
| 11/3 | Claude Code | Wrote trip endpoints in `routes/trips.py` (get one, create, update, delete), each save in one transaction; activities outside the trip's city roll back the whole save; `sendJSON` helper; Delete button on `TripsPage` | On a scratch database: create/update/delete checked row by row in `sqlite3`; a bad 3rd itinerary row left trip and row counts unchanged (rollback); bad update left the trip untouched; 404/409/422 cases; injection title stored as plain text; deleted a test trip through the browser |
| 11/3 | Claude Code | Built `TripFormPage` (new/edit form, itinerary rows, activities filtered by city, end time filled from duration, live cost vs budget, destination-change notice, backend errors shown) | In the browser: created a trip (overlap error shown, then fixed and saved), edited it (changed city, removed a row, added a note), confirmed rows in `sqlite3`, then deleted the test trip |
| 11/3 | Claude Code | Redesigned the frontend with a scrapbook theme (boho palette, postage stamps, postmark, compass, map backdrop) in `Decor.jsx`, `index.css`, `App.css` | Checked the trips list (desktop and phone width) and trip form (desktop) in the browser; ESLint clean; no data changed |
| 11/3 | Claude Code | Wrote the report endpoint (`routes/report.py`: filters, whitelisted sort, stats, category breakdown) and `ReportPage` (filters kept in the URL, stats, tables, empty state); trip form returns to the report with its filters | Compared trips, stats and category totals with independent hand-written SQL for 5 filter combinations (all matched); before/after: edited a matching trip from the report and saw cost, % over budget and category rows change as expected, then restored the trip; injection attempts in `sort` and `destination_id` were rejected |
| 11/4 | Claude Code | Replaced the trips table with clickable stamp cards (`TripsPage`, `TripScene` artwork); moved Delete into edit mode | In the browser: 4 per row at desktop width, 1 on a phone; clicked through to the right trip; cancelled and confirmed deletes from the trips page and report; tested a very long title |
| 11/4 | Claude Code | Added login (`auth.py`, `routes/auth.py`, `AuthPage`: Argon2 hashes, hashed session tokens, `HttpOnly` cookie) and several travelers per trip (`Users`, `Sessions`, `TripTravelers` tables, travelers section in the form); limited every trip query to the logged-in user | Scripted API checks on a scratch database: logged-out requests get 401, other users' trips get 404, companion and owner permissions, email linking at sign-up, lockout, rollback, logout, expired sessions; then tested the pages in the browser |
| 11/4 | Claude Code | Added 8 seed trips (33 itinerary rows) for the Alex Chen demo account, so the report has more to filter when logged in | SQL checks: no foreign-key errors, every activity in its trip's city, every day within the trip, no overlaps, times match activity durations, every trip has its owner as a traveler; compared the report's numbers in the browser with SQL |
| 11/4 | Claude Code | Replaced email linking with one-time invite codes (`create_invite`, `redeem_invite`, `JoinPage`, codes in the trip form); travelers keep their ids when the form is saved | Scripted API checks on a scratch database: signing up with an email gives no trips, codes work once, expire and can be replaced, only the owner can create them, guessing locks out, only the hash is stored, removing a traveler revokes access; then tested the flow in the browser |
| 11/4 | Claude Code | Changed invite codes from per-traveler to per-trip: owner-only, replaced on every join; joiners appear under their account name | Scripted API checks on a scratch database: only the owner receives the code (not companions, the trips list or the report), the old code stops working after a join, 6 simultaneous joins let exactly one in, manual refresh and expiry cancel codes, joined names can't be changed by the owner; then tested the flow in the browser |
| 11/4 | Claude Code | Made trip invite codes reusable for group invites: valid for 24 hours or until replaced, instead of changing on each join | Scripted API checks on a scratch database: the code stays the same after a join, several people can use it, 6 simultaneous joins all succeed, one person submitting 4 times at once adds one row, expiry and replacement stop it; then tested in the browser |
| 11/4 | Claude Code | Reviewed the project against the rubric as a TA would, on a clean copy set up from the README; fixed what it found: clean errors instead of 500s on bad input, 365-day trip limit, password rule, validation errors no longer echo input, `display_name` stored only for name-only travelers, report error message, phone layout, removed template leftovers and unused CORS code | 139 scripted API checks on a scratch database, with no 500 errors in the server log; ESLint and production build pass; checked the pages in the browser at desktop and phone widths |
| 11/10 | Claude Code | Wrote the Stage 2 demo script and `backend/db/demo.sql` (both removed before submission), the `sqlite3` queries for each demo step; fixed a `.param` line that a trailing comment broke | Ran every section in `sqlite3` on a fresh `init_db.py` database and checked the numbers matched the script; did a practice run before recording |
| 12/1 | Claude Code | Explained what Stage 3 needs and why showing isolation needs Postgres; compared moving to the SQLAlchemy ORM with keeping Core `text()` | I chose Supabase for Postgres, and chose to keep raw SQL with `text()` |
| 12/1 | Claude Code | Ported the app to Postgres: `schema_postgres.sql` (identity ids, `string_agg` in the view); `init_db.py` rebuilds either SQLite or Postgres; TIME casts and `HH:MM` output in `routes/trips.py`; Row Level Security and revoked API-role access for Supabase | 44 scripted API checks passed on both SQLite and Supabase; checked in SQL that Supabase's `anon` role can't read any table; I set up the Supabase project and looked at the tables in its Table Editor |
| 12/1 | Claude Code | Debugged setup problems: the direct Supabase host is IPv6-only (switched to the Session pooler URL); the `.venv` broke after the project folder moved (rebuilt with `uv sync`); sign-up failed until `init_db.py` created the tables | I updated `.env` myself; the server then started and sign-up worked against Supabase |
| 12/1 | Claude Code | Stage 3 indexes (`db/indexes.sql`) and `index_demo.py`, which shows `EXPLAIN ANALYZE` without and with each index on 50,000 trips it rolls back afterwards | Plans changed from sequential/skip scans to the new indexes (4–100× faster); dropped a planned `Trips(destination_id, start_date)` index after it only went from 51 to 42 ms; the smoke test still passed after the demo, so the rollback left the data untouched; I read the queries each index serves in the routes |
| 12/1 | Claude Code | Concurrency control: `FOR UPDATE` row lock before the membership check, a `Trips.version` check that refuses stale forms, a REPEATABLE READ snapshot for the report, and READ COMMITTED set explicitly; `txn_demo.py` runs four races through the API | `txn_demo.py` on Supabase: the second save waits about 3 s, a stale save gets 409, a removed traveler gets 404, and the snapshot numbers stay the same; 3 new smoke-test checks passed on Postgres and SQLite; checked the stale-form message and reload-then-save in the browser |
| 12/1 | Claude Code | Stage 3 demo script and `db/demo_stage3.sql` for Supabase's SQL Editor (both removed before submission), and a `SQL_ECHO=1` option that logs each query with its parameters | Dry-ran every command and SQL section on Supabase; tried the injection inputs (login email, trip title, report URL) and checked each was treated as data |
| 12/2 | Claude Code | Wrote the "SQL injection protection" section above, citing the SQLAlchemy, psycopg and PostgreSQL docs, after a TA said the write-up needs documentation references | Checked each claim against the docs pages and the installed SQLAlchemy 2.1.6 docstrings, and left out one claim the docs didn't support |
| 12/2 | Claude Code | Drafted the log entries from 11/10 on, from the git history and the session | I corrected the "verified" column to match what I actually did |
| 12/5 | Claude Code | Wrote the "Transactions, concurrent access and isolation levels" section above from the Stage 3 rubric item, citing the PostgreSQL and SQLAlchemy docs | Checked each claim against the docs pages (e.g. read-only transactions are exempt from serialization failures at Repeatable Read, not at Serializable), and against the code and `txn_demo.py` output |
| 12/7 | Claude Code | Cleaned up for submission: removed the planning doc and demo scripts, shortened code comments, added Postgres setup and an Indexes section to this README | Ran the API tests on Postgres and SQLite, ESLint and a production build after the changes; read through the README |
| 12/10 | Claude Code | Wrote the Dockerfiles, nginx proxy config, ignore files and `/api/health` route for Cloud Run, limited the database connection pool, and gave me the `gcloud` commands; fixed a misplaced `gcloud` install | Ran the install, build and start steps in clean folders first; I ran the deployment myself. On the live site, checked the health route through nginx, page loads, that logged-out requests get 401, and signing up |
