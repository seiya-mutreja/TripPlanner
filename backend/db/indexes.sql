-- Indexes, run by init_db.py after the schema. Evidence: index_demo.py (EXPLAIN ANALYZE).
-- PRIMARY KEY and UNIQUE constraints already have indexes, including the UNIQUE ones on
-- TripActivities and TripTravelers that start with trip_id, so trip_id needs no extra index.

-- "Which trips is this user on?": trips list, trip page, report, travelers dropdown.
-- UNIQUE (trip_id, user_id) starts with the wrong column; trip_id makes it index-only.
CREATE INDEX idx_triptravelers_user ON TripTravelers(user_id, trip_id);

-- Activity dropdown: WHERE destination_id = :dest ORDER BY name (rows come back sorted).
CREATE INDEX idx_activities_dest ON Activities(destination_id, name);

-- Expired-session cleanup on every login and sign-up (auth.py).
CREATE INDEX idx_sessions_expires ON Sessions(expires_at);
