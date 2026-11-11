-- Stage 2 demo queries. See plan.md §8.
--
-- These are NOT run all at once. Open a second terminal next to the browser:
--     cd backend
--     sqlite3 trips.db
-- then paste ONE section at a time when the script reaches it.
--
-- Assumes a fresh database (uv run python init_db.py), logged in as Alex Chen.
-- Seed trips are 1-26, so the trip you create in the app will be trip 27.

-- ===== 0. Setup: paste once, right after opening sqlite3 =====
.headers on
.mode box
PRAGMA foreign_keys = ON;   -- the CLI starts with this off; the app turns it on in db.py
-- :trip = the trip you create in step 1 (no comment allowed on the .param line itself)
.param set :trip 27
.param list


-- ===== 1. INSERT: after saving the new trip in the app =====
SELECT * FROM Trips WHERE trip_id = :trip;

SELECT ta.trip_activity_id, ta.day_number, ta.start_time, ta.end_time, a.name, a.est_cost, ta.notes
FROM TripActivities ta
JOIN Activities a ON a.activity_id = ta.activity_id
WHERE ta.trip_id = :trip
ORDER BY ta.day_number, ta.start_time;

SELECT tt.trip_traveler_id, tt.user_id, u.name AS account_name, tt.display_name
FROM TripTravelers tt
LEFT JOIN Users u ON u.user_id = tt.user_id
WHERE tt.trip_id = :trip
ORDER BY tt.trip_traveler_id;


-- ===== 2. UPDATE: after editing the trip in the app =====
-- Run the three queries from section 1 again (press the up arrow in sqlite3),
-- and point out the new budget/dates and the removed and added itinerary rows.


-- ===== 3. DELETE: after deleting the trip in the app =====
-- All three should be 0: ON DELETE CASCADE removed the itinerary and traveler rows.
SELECT COUNT(*) AS trips          FROM Trips          WHERE trip_id = :trip;
SELECT COUNT(*) AS itinerary_rows FROM TripActivities WHERE trip_id = :trip;
SELECT COUNT(*) AS traveler_rows  FROM TripTravelers  WHERE trip_id = :trip;


-- ===== 4. REPORT check (optional): the same numbers the report shows =====
-- Filters: Chicago, Food, budget $150-$500, logged in as Alex (user 1).
-- Run before and after the edit; it should match the report's stat boxes.
SELECT COUNT(*)                                             AS num_trips,
       ROUND(AVG(num_days), 1)                              AS avg_days,
       ROUND(AVG(est_total), 2)                             AS avg_cost,
       ROUND(SUM(num_activities) * 1.0 / SUM(num_days), 1)  AS activities_per_day,
       ROUND(100.0 * SUM(over_budget) / COUNT(*))           AS pct_over_budget
FROM TripSummary s
WHERE s.trip_id IN (SELECT trip_id FROM TripTravelers WHERE user_id = 1)
  AND s.destination_id = 1
  AND s.budget BETWEEN 150 AND 500
  AND EXISTS (SELECT 1 FROM TripActivities ta
              JOIN Activities a ON a.activity_id = ta.activity_id
              WHERE ta.trip_id = s.trip_id AND a.category_id = 2);


-- ===== 5. DYNAMIC UI: insert a destination, then refresh the trip form =====
INSERT INTO Destinations (city, country) VALUES ('Lisbon', 'Portugal');
SELECT * FROM Destinations ORDER BY city;

-- Afterwards, remove it again (no trips use it yet, so nothing else is affected)
DELETE FROM Destinations WHERE city = 'Lisbon' AND country = 'Portugal';
