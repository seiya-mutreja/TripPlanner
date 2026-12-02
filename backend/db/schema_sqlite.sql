CREATE TABLE Destinations (
  destination_id  INTEGER PRIMARY KEY,
  city            VARCHAR(100) NOT NULL,
  country         VARCHAR(100) NOT NULL,
  UNIQUE (city, country)
);

CREATE TABLE Categories (
  category_id  INTEGER PRIMARY KEY,
  name         VARCHAR(50) NOT NULL UNIQUE 
);

CREATE TABLE Activities (
  activity_id     INTEGER PRIMARY KEY,
  name            VARCHAR(150) NOT NULL,
  destination_id  INTEGER NOT NULL REFERENCES Destinations(destination_id),
  category_id     INTEGER NOT NULL REFERENCES Categories(category_id),
  est_cost        DECIMAL(8,2) NOT NULL DEFAULT 0 CHECK (est_cost >= 0),
  duration_min    INTEGER NOT NULL CHECK (duration_min > 0)
);

CREATE TABLE Users (                          
  user_id        INTEGER PRIMARY KEY,
  name           VARCHAR(100) NOT NULL,
  email          VARCHAR(150) NOT NULL UNIQUE, 
  password_hash  VARCHAR(255) NOT NULL          
);

CREATE TABLE Sessions (                        
  token_hash  CHAR(64) PRIMARY KEY,            
  user_id     INTEGER NOT NULL REFERENCES Users(user_id) ON DELETE CASCADE,
  expires_at  BIGINT NOT NULL             
);

CREATE TABLE Trips (                         
  trip_id         INTEGER PRIMARY KEY,
  title           VARCHAR(150) NOT NULL,
  owner_id        INTEGER NOT NULL REFERENCES Users(user_id),
  destination_id  INTEGER NOT NULL REFERENCES Destinations(destination_id),
  start_date      DATE NOT NULL,
  end_date        DATE NOT NULL,
  budget          DECIMAL(10,2) NOT NULL CHECK (budget >= 0),
  invite_code        CHAR(12) UNIQUE,           
  invite_expires_at  BIGINT,                   
  version            INTEGER NOT NULL DEFAULT 1,
  CHECK (end_date >= start_date)
);

CREATE TABLE TripActivities (                  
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

CREATE TABLE TripTravelers (                   
  trip_traveler_id   INTEGER PRIMARY KEY,
  trip_id            INTEGER NOT NULL REFERENCES Trips(trip_id) ON DELETE CASCADE,
  display_name       VARCHAR(100),             
  user_id            INTEGER REFERENCES Users(user_id),  
  CHECK ((display_name IS NULL) <> (user_id IS NULL)),  
  UNIQUE (trip_id, user_id)
);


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
