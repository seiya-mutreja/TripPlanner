# Stage 3 index evidence: EXPLAIN ANALYZE for the queries in db/indexes.sql, without and then with
# their indexes. Postgres only. Run from backend/:  uv run python index_demo.py
#
# Everything happens in one transaction that is rolled back at the end, so the database is left
# exactly as it was. The 26 seed trips are too few for an index to matter (Postgres just reads
# the whole table), so the transaction first adds 50,000 trips from 5,000 made-up users.
# While it runs (about 20 s), the dropped indexes lock their tables, so the app waits.
import time

from db import engine

INDEXES = {
    "idx_triptravelers_user": "CREATE INDEX idx_triptravelers_user ON TripTravelers(user_id, trip_id)",
    "idx_activities_dest": "CREATE INDEX idx_activities_dest ON Activities(destination_id, name)",
    "idx_sessions_expires": "CREATE INDEX idx_sessions_expires ON Sessions(expires_at)",
}

BULK_DATA = """
INSERT INTO Destinations (city, country)
  SELECT 'Bench City ' || i, 'Benchland' FROM generate_series(1, 500) i;
INSERT INTO Activities (name, destination_id, category_id, est_cost, duration_min)
  SELECT 'Bench activity ' || i,
         (SELECT MIN(destination_id) FROM Destinations WHERE country = 'Benchland') + i % 500,
         (SELECT MIN(category_id) FROM Categories), i % 200, 60
  FROM generate_series(1, 20000) i;
INSERT INTO Users (name, email, password_hash)
  SELECT 'Bench User ' || i, 'bench' || i || '@example.test', 'not-a-real-hash'
  FROM generate_series(1, 5000) i;
INSERT INTO Trips (title, owner_id, destination_id, start_date, end_date, budget)
  SELECT 'Bench trip ' || i,
         (SELECT MIN(user_id) FROM Users WHERE email LIKE 'bench%') + i % 5000,
         (SELECT MIN(destination_id) FROM Destinations WHERE country = 'Benchland') + i % 500,
         DATE '2026-01-01' + i % 700, DATE '2026-01-01' + i % 700 + 3, 500
  FROM generate_series(1, 50000) i;
INSERT INTO TripTravelers (trip_id, user_id)
  SELECT trip_id, owner_id FROM Trips WHERE title LIKE 'Bench trip %';
INSERT INTO TripTravelers (trip_id, display_name)
  SELECT trip_id, 'Friend' FROM Trips WHERE title LIKE 'Bench trip %';
INSERT INTO TripActivities (trip_id, activity_id, day_number, start_time, end_time)
  SELECT t.trip_id, a.activity_id, d, TIME '10:00', TIME '12:00'
  FROM Trips t CROSS JOIN generate_series(1, 3) d
  JOIN LATERAL (SELECT activity_id FROM Activities WHERE destination_id = t.destination_id LIMIT 1) a ON true
  WHERE t.title LIKE 'Bench trip %';
INSERT INTO Sessions (token_hash, user_id, expires_at)
  SELECT md5(i::text) || md5((-i)::text),
         (SELECT MIN(user_id) FROM Users WHERE email LIKE 'bench%') + i % 5000,
         EXTRACT(EPOCH FROM now())::bigint + 86400
  FROM generate_series(1, 30000) i;
"""

# The app's own queries (same SQL as the routes), with Alex as the logged-in user.
QUERIES = [
    (
        "Trips list (routes/trips.py) -> idx_triptravelers_user",
        """SELECT * FROM TripSummary
           WHERE trip_id IN (SELECT trip_id FROM TripTravelers WHERE user_id = %(me)s)
           ORDER BY start_date""",
    ),
    (
        "Travelers dropdown (routes/lookups.py) -> idx_triptravelers_user",
        """SELECT DISTINCT COALESCE(u.name, tt.display_name) AS name
           FROM TripTravelers tt
           LEFT JOIN Users u ON u.user_id = tt.user_id
           WHERE tt.trip_id IN (SELECT trip_id FROM TripTravelers WHERE user_id = %(me)s)
           ORDER BY name""",
    ),
    (
        "Activity dropdown (routes/lookups.py) -> idx_activities_dest",
        """SELECT activity_id, name, est_cost, duration_min
           FROM Activities
           WHERE destination_id = %(dest)s
           ORDER BY name""",
    ),
    (
        "Expired-session cleanup at login (auth.py) -> idx_sessions_expires",
        "DELETE FROM Sessions WHERE expires_at < %(now)s",
    ),
]


def explain(cur, sql, params):
    cur.execute(sql, params)  # warm-up run, so the first timing isn't just a cold cache
    cur.execute("EXPLAIN (ANALYZE, BUFFERS OFF) " + sql, params)
    plan = [line for (line,) in cur.fetchall()]
    ms = float(plan[-1].split(":")[1].split()[0])  # "Execution Time: 1.234 ms"
    return plan, ms


def run_all(cur, params, label):
    print(f"\n{'=' * 30} {label} {'=' * 30}")
    times = []
    for title, sql in QUERIES:
        plan, ms = explain(cur, sql, params)
        times.append(ms)
        print(f"\n--- {title}")
        print("\n".join("    " + line for line in plan))
    return times


def reset_id_sequences(conn):
    """Sequences ignore ROLLBACK, so put each id counter back to its table's largest id.
    Otherwise the next real trip would get id 50,027 instead of 27."""
    cur = conn.cursor()
    for table, col in [
        ("destinations", "destination_id"), ("activities", "activity_id"), ("users", "user_id"),
        ("trips", "trip_id"), ("tripactivities", "trip_activity_id"), ("triptravelers", "trip_traveler_id"),
    ]:
        cur.execute(
            f"SELECT setval(pg_get_serial_sequence('{table}', '{col}'),"
            f" COALESCE((SELECT MAX({col}) FROM {table}), 1), (SELECT COUNT(*) > 0 FROM {table}))"
        )
    conn.commit()


def main():
    if engine.dialect.name != "postgresql":
        raise SystemExit("index_demo.py needs Postgres (DATABASE_URL); SQLite has no EXPLAIN ANALYZE")

    conn = engine.raw_connection()
    try:
        cur = conn.cursor()
        print("Loading 50,000 bench trips (rolled back at the end)...")
        start = time.time()
        cur.execute(BULK_DATA)
        cur.execute("SELECT user_id FROM Users WHERE email = 'alex.chen@example.com'")
        me = cur.fetchone()[0]
        cur.execute("SELECT destination_id FROM Destinations WHERE city = 'Bench City 7'")
        params = {"me": me, "dest": cur.fetchone()[0], "now": int(time.time())}
        for name in INDEXES:
            cur.execute(f"DROP INDEX IF EXISTS {name}")
        cur.execute("ANALYZE")
        print(f"Loaded in {time.time() - start:.0f} s")

        before = run_all(cur, params, "WITHOUT the indexes")
        for ddl in INDEXES.values():
            cur.execute(ddl)
        cur.execute("ANALYZE")
        after = run_all(cur, params, "WITH the indexes")

        print(f"\n{'=' * 30} Summary (execution time) {'=' * 30}")
        for (title, _), b, a in zip(QUERIES, before, after):
            print(f"  {title.split(' (')[0]:<34} {b:8.3f} ms -> {a:7.3f} ms")
    finally:
        conn.rollback()
        reset_id_sequences(conn)
        conn.close()
        print("\nRolled back: the bench data is gone and the indexes are as they were.")


if __name__ == "__main__":
    main()
