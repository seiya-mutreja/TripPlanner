-- Stage 3 indexes. init_db.py runs this after the schema, on SQLite and Postgres alike.
-- Evidence: `uv run python index_demo.py` (Postgres) prints EXPLAIN ANALYZE before and after each one.
--
-- Already indexed by the schema, so not repeated here:
--   * every PRIMARY KEY and UNIQUE constraint, e.g. Users(email) for login, Sessions(token_hash) for
--     every request, Trips(invite_code) for joining a trip.
--   * TripActivities(trip_id ...) and TripTravelers(trip_id ...): their UNIQUE constraints start with
--     trip_id, so loading one trip's itinerary or travelers already uses an index. A separate
--     index on trip_id alone would only duplicate them.

-- "Which trips is this user on?" Every trips list, trip page, report and the travelers dropdown
-- filters on this (VISIBLE_TO_USER in routes/trips.py, build_filter in routes/report.py).
-- The UNIQUE (trip_id, user_id) index starts with the wrong column for this lookup.
-- trip_id is included so the lookup never has to visit the table (an index-only scan).
CREATE INDEX idx_triptravelers_user ON TripTravelers(user_id, trip_id);

-- The itinerary form's activity dropdown: WHERE destination_id = :dest ORDER BY name
-- (routes/lookups.py). Including name returns the rows already sorted, so there's no sort step.
CREATE INDEX idx_activities_dest ON Activities(destination_id, name);

-- Every login and sign-up first clears expired sessions: DELETE ... WHERE expires_at < :now (auth.py).
CREATE INDEX idx_sessions_expires ON Sessions(expires_at);
