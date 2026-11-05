-- SQLite schema: tables + TripSummary view. See plan.md §3.
CREATE TABLE Destinations (
  destination_id  INTEGER PRIMARY KEY,
  city            VARCHAR(100) NOT NULL,
  country         VARCHAR(100) NOT NULL,
  UNIQUE (city, country)
);

CREATE TABLE Categories (
  category_id  INTEGER PRIMARY KEY,
  name         VARCHAR(50) NOT NULL UNIQUE      -- Museum, Food, Outdoors, Nightlife, ...
);

CREATE TABLE Activities (                      -- catalog of things to do
  activity_id     INTEGER PRIMARY KEY,
  name            VARCHAR(150) NOT NULL,
  destination_id  INTEGER NOT NULL REFERENCES Destinations(destination_id),
  category_id     INTEGER NOT NULL REFERENCES Categories(category_id),
  est_cost        DECIMAL(8,2) NOT NULL DEFAULT 0 CHECK (est_cost >= 0),
  duration_min    INTEGER NOT NULL CHECK (duration_min > 0)
);

CREATE TABLE Users (                           -- people who can log in
  user_id        INTEGER PRIMARY KEY,
  name           VARCHAR(100) NOT NULL,
  email          VARCHAR(150) NOT NULL UNIQUE,  -- always stored in lowercase
  password_hash  VARCHAR(255) NOT NULL          -- Argon2 hash, never the password itself
);

CREATE TABLE Sessions (                        -- one row per logged-in browser
  token_hash  CHAR(64) PRIMARY KEY,            -- SHA-256 of the cookie's token
  user_id     INTEGER NOT NULL REFERENCES Users(user_id) ON DELETE CASCADE,
  expires_at  BIGINT NOT NULL                  -- Unix time
);

CREATE TABLE Trips (                           -- MAIN TABLE (Requirement 1)
  trip_id         INTEGER PRIMARY KEY,
  title           VARCHAR(150) NOT NULL,
  owner_id        INTEGER NOT NULL REFERENCES Users(user_id),  -- whoever created the trip
  destination_id  INTEGER NOT NULL REFERENCES Destinations(destination_id),
  start_date      DATE NOT NULL,
  end_date        DATE NOT NULL,
  budget          DECIMAL(10,2) NOT NULL CHECK (budget >= 0),
  invite_code        CHAR(12) UNIQUE,           -- current code to join this trip; owner-only
  invite_expires_at  BIGINT,                    -- Unix time
  CHECK (end_date >= start_date)
);

CREATE TABLE TripActivities (                  -- SUPPORTING TABLE (Requirement 1)
  trip_activity_id  INTEGER PRIMARY KEY,
  trip_id           INTEGER NOT NULL REFERENCES Trips(trip_id) ON DELETE CASCADE,
  activity_id       INTEGER NOT NULL REFERENCES Activities(activity_id),
  day_number        INTEGER NOT NULL CHECK (day_number >= 1),
  start_time        TIME NOT NULL,
  end_time          TIME NOT NULL,
  notes             VARCHAR(255),
  CHECK (end_time > start_time),
  UNIQUE (trip_id, day_number, start_time)
);

CREATE TABLE TripTravelers (                   -- everyone on a trip, with or without an account
  trip_traveler_id   INTEGER PRIMARY KEY,
  trip_id            INTEGER NOT NULL REFERENCES Trips(trip_id) ON DELETE CASCADE,
  display_name       VARCHAR(100),              -- only for someone listed by name, with no account
  user_id            INTEGER REFERENCES Users(user_id),  -- joined: their name comes from Users
  CHECK ((display_name IS NULL) <> (user_id IS NULL)),   -- exactly one of the two
  UNIQUE (trip_id, user_id)
);

-- One row per trip with its computed totals. The report filters this view (§5).
CREATE VIEW TripSummary AS
SELECT t.trip_id, t.title,
       t.owner_id,
       (SELECT GROUP_CONCAT(name, ', ')
        FROM (SELECT COALESCE(u.name, tt.display_name) AS name
              FROM TripTravelers tt
              LEFT JOIN Users u ON u.user_id = tt.user_id
              WHERE tt.trip_id = t.trip_id
              ORDER BY tt.trip_traveler_id)) AS travelers,
       t.destination_id, d.city,
       t.start_date, t.end_date,
       CAST(julianday(t.end_date) - julianday(t.start_date) AS INTEGER) + 1 AS num_days,
       -- Postgres: (t.end_date - t.start_date + 1) AS num_days,
       COUNT(ta.trip_activity_id)   AS num_activities,
       COALESCE(SUM(a.est_cost), 0) AS est_total,
       t.budget,
       CASE WHEN COALESCE(SUM(a.est_cost), 0) > t.budget THEN 1 ELSE 0 END AS over_budget
FROM Trips t
JOIN Destinations d  ON d.destination_id = t.destination_id
LEFT JOIN TripActivities ta ON ta.trip_id    = t.trip_id
LEFT JOIN Activities a      ON a.activity_id = ta.activity_id
GROUP BY t.trip_id, t.title, t.owner_id, t.destination_id, d.city,
         t.start_date, t.end_date, t.budget;
