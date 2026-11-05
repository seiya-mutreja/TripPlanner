-- Sample data shared by SQLite and Postgres. Run on a fresh database only.
-- IDs are left out, so each table numbers its rows 1, 2, 3, ... in insert order.
-- The comments record those IDs so later inserts can refer to them.
PRAGMA foreign_keys = ON;

-- 1 Chicago, 2 New York, 3 Paris, 4 Tokyo, 5 Toronto
INSERT INTO Destinations (city, country) VALUES
  ('Chicago',  'USA'),
  ('New York', 'USA'),
  ('Paris',    'France'),
  ('Tokyo',    'Japan'),
  ('Toronto',  'Canada');

-- 1 Museum, 2 Food, 3 Outdoors, 4 Nightlife, 5 Shopping, 6 Tours
INSERT INTO Categories (name) VALUES
  ('Museum'), ('Food'), ('Outdoors'), ('Nightlife'), ('Shopping'), ('Tours');

-- 1 Alex, 2 Priya, 3 Jordan, 4 Maria, 5 Sam, 6 Taylor
-- Demo accounts: all share the Argon2 hash of the demo password in the README.
INSERT INTO Users (name, email, password_hash) VALUES
  ('Alex Chen',    'alex.chen@example.com', '$argon2id$v=19$m=65536,t=3,p=4$vKbEKtVoK77lt5PAzg+C4A$UxDozMD80wNNjYXYIkobge6IhrN9sTfA+az0BLAaoTM'),
  ('Priya Patel',  'priya.patel@example.com', '$argon2id$v=19$m=65536,t=3,p=4$vKbEKtVoK77lt5PAzg+C4A$UxDozMD80wNNjYXYIkobge6IhrN9sTfA+az0BLAaoTM'),
  ('Jordan Smith', 'jordan.smith@example.com', '$argon2id$v=19$m=65536,t=3,p=4$vKbEKtVoK77lt5PAzg+C4A$UxDozMD80wNNjYXYIkobge6IhrN9sTfA+az0BLAaoTM'),
  ('Maria Garcia', 'maria.garcia@example.com', '$argon2id$v=19$m=65536,t=3,p=4$vKbEKtVoK77lt5PAzg+C4A$UxDozMD80wNNjYXYIkobge6IhrN9sTfA+az0BLAaoTM'),
  ('Sam Okafor',   'sam.okafor@example.com', '$argon2id$v=19$m=65536,t=3,p=4$vKbEKtVoK77lt5PAzg+C4A$UxDozMD80wNNjYXYIkobge6IhrN9sTfA+az0BLAaoTM'),
  ('Taylor Kim',   'taylor.kim@example.com', '$argon2id$v=19$m=65536,t=3,p=4$vKbEKtVoK77lt5PAzg+C4A$UxDozMD80wNNjYXYIkobge6IhrN9sTfA+az0BLAaoTM');

-- (name, destination_id, category_id, est_cost, duration_min)
INSERT INTO Activities (name, destination_id, category_id, est_cost, duration_min) VALUES
  -- Chicago: activity_id 1-8
  ('Art Institute of Chicago',          1, 1,  35.00, 180),  -- 1
  ('Field Museum',                      1, 1,  30.00, 150),  -- 2
  ('Deep-Dish Pizza Lunch',             1, 2,  40.00,  90),  -- 3
  ('West Loop Food Tour',               1, 2,  75.00, 180),  -- 4
  ('Lakefront Trail Bike Ride',         1, 3,  25.00, 120),  -- 5
  ('Millennium Park & The Bean',        1, 3,   0.00,  60),  -- 6
  ('Green Mill Jazz Club',              1, 4,  20.00, 120),  -- 7
  ('Architecture River Cruise',         1, 6,  55.00,  90),  -- 8
  -- New York: activity_id 9-16
  ('The Metropolitan Museum of Art',    2, 1,  30.00, 180),  -- 9
  ('MoMA',                              2, 1,  30.00, 150),  -- 10
  ('Chelsea Market Food Crawl',         2, 2,  60.00, 120),  -- 11
  ('Katz''s Delicatessen',              2, 2,  35.00,  60),  -- 12
  ('Central Park Walk',                 2, 3,   0.00, 120),  -- 13
  ('Broadway Show',                     2, 4, 180.00, 180),  -- 14
  ('Fifth Avenue Shopping',             2, 5, 250.00, 180),  -- 15
  ('Statue of Liberty Ferry Tour',      2, 6,  25.00, 240),  -- 16
  -- Paris: activity_id 17-24
  ('Louvre Museum',                     3, 1,  22.00, 240),  -- 17
  ('Musée d''Orsay',                    3, 1,  16.00, 180),  -- 18
  ('Le Marais Food Tour',               3, 2, 110.00, 180),  -- 19
  ('Seine Dinner Cruise',               3, 2, 150.00, 150),  -- 20
  ('Luxembourg Gardens',                3, 3,   0.00,  90),  -- 21
  ('Moulin Rouge Show',                 3, 4, 140.00, 120),  -- 22
  ('Galeries Lafayette',                3, 5, 200.00, 120),  -- 23
  ('Eiffel Tower Summit Tour',          3, 6,  35.00, 120),  -- 24
  -- Tokyo: activity_id 25-32
  ('Tokyo National Museum',             4, 1,   7.00, 150),  -- 25
  ('teamLab Planets',                   4, 1,  25.00, 120),  -- 26
  ('Tsukiji Outer Market Breakfast',    4, 2,  30.00,  90),  -- 27
  ('Sushi Omakase Dinner',              4, 2, 180.00, 120),  -- 28
  ('Meiji Shrine & Yoyogi Park',        4, 3,   0.00,  90),  -- 29
  ('Golden Gai Bar Hop',                4, 4,  50.00, 150),  -- 30
  ('Akihabara Electronics Shopping',    4, 5, 150.00, 180),  -- 31
  ('Mt. Fuji Day Tour',                 4, 6, 120.00, 600),  -- 32
  -- Toronto: activity_id 33-40
  ('Royal Ontario Museum',              5, 1,  26.00, 180),  -- 33
  ('Art Gallery of Ontario',            5, 1,  25.00, 150),  -- 34
  ('St. Lawrence Market',               5, 2,  25.00,  90),  -- 35
  ('Kensington Market Food Walk',       5, 2,  45.00, 120),  -- 36
  ('Toronto Islands Ferry & Bike',      5, 3,  15.00, 240),  -- 37
  ('Distillery District Night Out',     5, 4,  60.00, 150),  -- 38
  ('Eaton Centre Shopping',             5, 5, 120.00, 120),  -- 39
  ('CN Tower EdgeWalk',                 5, 6, 195.00,  90);  -- 40

-- (title, owner_id, destination_id, start_date, end_date, budget)
-- Trips 2, 5, 9, 12 and 15 are over budget on purpose.
INSERT INTO Trips (title, owner_id, destination_id, start_date, end_date, budget) VALUES
  ('Chicago Food Weekend',     1, 1, '2026-01-16', '2026-01-18',  200.00),  -- 1
  ('Chicago Museum Tour',      2, 1, '2026-03-05', '2026-03-08',  150.00),  -- 2  over
  ('Summer in Chicago',        3, 1, '2026-07-10', '2026-07-14',  500.00),  -- 3
  ('NYC First Visit',          1, 2, '2026-02-12', '2026-02-15',  600.00),  -- 4
  ('Broadway & Shopping',      4, 2, '2026-05-21', '2026-05-23',  400.00),  -- 5  over
  ('NYC Art Weekend',          6, 2, '2026-09-18', '2026-09-20',  250.00),  -- 6
  ('Holiday in New York',      5, 2, '2026-12-18', '2026-12-22',  900.00),  -- 7
  ('Paris Spring Getaway',     2, 3, '2026-04-02', '2026-04-06',  700.00),  -- 8
  ('Paris Food Lovers',        4, 3, '2026-06-11', '2026-06-13',  300.00),  -- 9  over
  ('Paris Museums Week',       6, 3, '2026-10-05', '2026-10-11',  800.00),  -- 10
  ('Tokyo Adventure',          3, 4, '2026-03-20', '2026-03-26', 1200.00),  -- 11
  ('Tokyo Food & Nightlife',   5, 4, '2026-08-07', '2026-08-09',  250.00),  -- 12 over
  ('Cherry Blossom Trip',      1, 4, '2026-04-01', '2026-04-05',  600.00),  -- 13
  ('Toronto Long Weekend',     2, 5, '2026-05-15', '2026-05-18',  350.00),  -- 14
  ('Toronto Thrills',          3, 5, '2026-08-20', '2026-08-22',  250.00),  -- 15 over
  ('Toronto Family Visit',     6, 5, '2026-11-26', '2026-11-29',  400.00),  -- 16
  ('Quick Chicago Trip',       4, 1, '2026-10-23', '2026-10-24',  100.00),  -- 17
  ('Tokyo Luxury Week',        6, 4, '2027-01-08', '2027-01-14', 2000.00);  -- 18

-- (trip_id, activity_id, day_number, start_time, end_time, notes)
-- Each trip only uses activities from its own city, and day_number stays within the trip length.
INSERT INTO TripActivities (trip_id, activity_id, day_number, start_time, end_time, notes) VALUES
  -- 1 Chicago Food Weekend (3 days)
  (1,  3, 1, '12:00', '13:30', 'Get the butter crust'),
  (1,  4, 1, '15:00', '18:00', NULL),
  (1,  6, 2, '10:00', '11:00', NULL),
  (1,  7, 2, '20:00', '22:00', 'Cash cover at the door'),
  -- 2 Chicago Museum Tour (4 days)
  (2,  1, 1, '10:00', '13:00', NULL),
  (2,  2, 2, '10:00', '12:30', 'See Sue the T. rex'),
  (2,  8, 3, '14:00', '15:30', NULL),
  (2,  3, 3, '18:00', '19:30', NULL),
  (2,  5, 4, '09:00', '11:00', NULL),
  -- 3 Summer in Chicago (5 days)
  (3,  5, 1, '08:00', '10:00', NULL),
  (3,  6, 1, '11:00', '12:00', NULL),
  (3,  8, 2, '10:00', '11:30', 'Book tickets ahead'),
  (3,  4, 2, '13:00', '16:00', NULL),
  (3,  1, 3, '10:00', '13:00', NULL),
  (3,  7, 4, '21:00', '23:00', NULL),
  (3,  3, 5, '12:00', '13:30', NULL),
  -- 4 NYC First Visit (4 days)
  (4, 16, 1, '09:00', '13:00', 'Take the early ferry'),
  (4, 13, 1, '14:00', '16:00', NULL),
  (4,  9, 2, '10:00', '13:00', NULL),
  (4, 12, 2, '13:30', '14:30', NULL),
  (4, 14, 3, '19:00', '22:00', NULL),
  (4, 11, 4, '11:00', '13:00', NULL),
  -- 5 Broadway & Shopping (3 days)
  (5, 15, 1, '10:00', '13:00', NULL),
  (5, 14, 1, '19:00', '22:00', 'Orchestra seats'),
  (5, 12, 2, '12:00', '13:00', NULL),
  (5, 10, 2, '14:00', '16:30', NULL),
  -- 6 NYC Art Weekend (3 days)
  (6,  9, 1, '10:00', '13:00', NULL),
  (6, 10, 2, '10:00', '12:30', NULL),
  (6, 11, 2, '13:00', '15:00', NULL),
  (6, 13, 3, '09:00', '11:00', NULL),
  -- 7 Holiday in New York (5 days)
  (7, 13, 1, '10:00', '12:00', 'Ice skating if open'),
  (7, 15, 1, '13:00', '16:00', 'Holiday windows'),
  (7, 14, 2, '19:00', '22:00', NULL),
  (7,  9, 3, '10:00', '13:00', NULL),
  (7, 11, 3, '14:00', '16:00', NULL),
  (7, 16, 4, '09:00', '13:00', NULL),
  (7, 12, 5, '12:00', '13:00', NULL),
  -- 8 Paris Spring Getaway (5 days)
  (8, 24, 1, '10:00', '12:00', NULL),
  (8, 21, 1, '14:00', '15:30', NULL),
  (8, 17, 2, '09:00', '13:00', 'Timed entry ticket'),
  (8, 19, 2, '15:00', '18:00', NULL),
  (8, 18, 3, '10:00', '13:00', NULL),
  (8, 20, 3, '19:00', '21:30', NULL),
  (8, 22, 4, '21:00', '23:00', NULL),
  (8, 23, 5, '11:00', '13:00', NULL),
  -- 9 Paris Food Lovers (3 days)
  (9, 19, 1, '10:00', '13:00', NULL),
  (9, 20, 1, '19:00', '21:30', 'Window table'),
  (9, 21, 2, '10:00', '11:30', NULL),
  (9, 18, 2, '13:00', '16:00', NULL),
  (9, 22, 3, '21:00', '23:00', NULL),
  -- 10 Paris Museums Week (7 days)
  (10, 17, 1, '09:00', '13:00', NULL),
  (10, 18, 2, '10:00', '13:00', NULL),
  (10, 24, 3, '10:00', '12:00', NULL),
  (10, 21, 4, '10:00', '11:30', NULL),
  (10, 19, 5, '10:00', '13:00', NULL),
  (10, 23, 6, '14:00', '16:00', NULL),
  -- 11 Tokyo Adventure (7 days)
  (11, 29, 1, '10:00', '11:30', NULL),
  (11, 25, 1, '13:00', '15:30', NULL),
  (11, 27, 2, '08:00', '09:30', NULL),
  (11, 26, 2, '11:00', '13:00', 'Wear shorts, there is water'),
  (11, 32, 3, '07:00', '17:00', 'Bus leaves from Shinjuku'),
  (11, 31, 4, '12:00', '15:00', NULL),
  (11, 30, 5, '20:00', '22:30', NULL),
  (11, 28, 6, '19:00', '21:00', NULL),
  -- 12 Tokyo Food & Nightlife (3 days)
  (12, 27, 1, '08:00', '09:30', NULL),
  (12, 28, 1, '19:00', '21:00', NULL),
  (12, 30, 2, '20:00', '22:30', NULL),
  (12, 31, 3, '10:00', '13:00', NULL),
  -- 13 Cherry Blossom Trip (5 days)
  (13, 29, 1, '09:00', '10:30', NULL),
  (13, 25, 2, '10:00', '12:30', NULL),
  (13, 26, 3, '14:00', '16:00', NULL),
  (13, 27, 4, '08:00', '09:30', NULL),
  -- 14 Toronto Long Weekend (4 days)
  (14, 35, 1, '10:00', '11:30', NULL),
  (14, 33, 1, '13:00', '16:00', NULL),
  (14, 37, 2, '10:00', '14:00', NULL),
  (14, 38, 3, '19:00', '21:30', NULL),
  (14, 36, 4, '11:00', '13:00', NULL),
  -- 15 Toronto Thrills (3 days)
  (15, 40, 1, '11:00', '12:30', 'Not for the faint of heart'),
  (15, 39, 1, '14:00', '16:00', NULL),
  (15, 38, 2, '20:00', '22:30', NULL),
  (15, 34, 3, '10:00', '12:30', NULL),
  -- 16 Toronto Family Visit (4 days)
  (16, 34, 1, '10:00', '12:30', NULL),
  (16, 35, 2, '09:00', '10:30', NULL),
  (16, 39, 2, '13:00', '15:00', NULL),
  -- 17 Quick Chicago Trip (2 days)
  (17,  6, 1, '10:00', '11:00', NULL),
  (17,  1, 1, '12:00', '15:00', NULL),
  (17,  3, 2, '12:00', '13:30', NULL),
  -- 18 Tokyo Luxury Week (7 days)
  (18, 28, 1, '19:00', '21:00', NULL),
  (18, 32, 2, '07:00', '17:00', NULL),
  (18, 31, 3, '11:00', '14:00', NULL),
  (18, 26, 4, '10:00', '12:00', NULL),
  (18, 30, 5, '20:00', '22:30', NULL),
  (18, 25, 6, '10:00', '12:30', NULL);

-- More trips for the Alex Chen demo account, so the report has plenty to filter when logged in as Alex.
-- Trips 19, 23 and 25 are over budget on purpose.
INSERT INTO Trips (title, owner_id, destination_id, start_date, end_date, budget) VALUES
  ('Chicago Museum Weekend',   1, 1, '2026-02-20', '2026-02-22',  100.00),  -- 19 over
  ('Lakefront Escape',         1, 1, '2026-06-05', '2026-06-07',  250.00),  -- 20
  ('Chicago Fall Getaway',     1, 1, '2026-09-25', '2026-09-28',  400.00),  -- 21
  ('New York Food Trip',       1, 2, '2026-05-08', '2026-05-10',  300.00),  -- 22
  ('New York Shopping Spree',  1, 2, '2026-11-20', '2026-11-22',  300.00),  -- 23 over
  ('Paris Long Weekend',       1, 3, '2026-06-25', '2026-06-28',  500.00),  -- 24
  ('Paris Anniversary',        1, 3, '2026-10-14', '2026-10-16',  350.00),  -- 25 over
  ('Toronto Summer Visit',     1, 5, '2026-08-01', '2026-08-04',  450.00);  -- 26

INSERT INTO TripActivities (trip_id, activity_id, day_number, start_time, end_time, notes) VALUES
  (19,  1, 1, '10:00', '13:00', NULL),
  (19,  3, 1, '13:30', '15:00', 'Lunch after the museum'),
  (19,  2, 2, '10:00', '12:30', NULL),
  (20,  6, 1, '09:00', '10:00', NULL),
  (20,  5, 1, '10:30', '12:30', NULL),
  (20,  4, 2, '11:00', '14:00', NULL),
  (20,  8, 2, '15:00', '16:30', NULL),
  (20,  7, 2, '20:00', '22:00', NULL),
  (21,  1, 1, '10:00', '13:00', NULL),
  (21,  3, 2, '12:00', '13:30', NULL),
  (21,  8, 2, '15:00', '16:30', NULL),
  (21,  4, 3, '11:00', '14:00', NULL),
  (21,  7, 3, '20:00', '22:00', NULL),
  (22, 12, 1, '12:00', '13:00', NULL),
  (22, 13, 1, '14:00', '16:00', NULL),
  (22, 14, 1, '19:30', '22:30', NULL),
  (22, 11, 2, '11:00', '13:00', NULL),
  (23, 15, 1, '10:00', '13:00', NULL),
  (23, 12, 2, '12:00', '13:00', NULL),
  (23, 14, 2, '19:30', '22:30', NULL),
  (24, 17, 1, '09:30', '13:30', NULL),
  (24, 21, 2, '10:00', '11:30', NULL),
  (24, 19, 2, '13:00', '16:00', NULL),
  (24, 18, 3, '10:00', '13:00', NULL),
  (24, 24, 4, '10:00', '12:00', NULL),
  (25, 23, 1, '11:00', '13:00', NULL),
  (25, 20, 1, '19:00', '21:30', NULL),
  (25, 22, 2, '21:00', '23:00', NULL),
  (26, 33, 1, '10:00', '13:00', NULL),
  (26, 36, 1, '14:00', '16:00', NULL),
  (26, 37, 2, '10:00', '14:00', NULL),
  (26, 38, 3, '18:00', '20:30', NULL),
  (26, 40, 4, '11:00', '12:30', NULL);

-- Every trip's owner is one of its travelers.
INSERT INTO TripTravelers (trip_id, display_name, user_id)
SELECT t.trip_id, u.name, u.user_id
FROM Trips t JOIN Users u ON u.user_id = t.owner_id
ORDER BY t.trip_id;

-- Companions: some have joined (user_id set), the rest are just names until they use an invite code.
INSERT INTO TripTravelers (trip_id, display_name, user_id) VALUES
  ( 1, 'Priya Patel',  2),
  ( 1, 'Mei Chen',     NULL),
  ( 7, 'Chidi Okafor', NULL),
  ( 8, 'Anika Patel',  NULL),
  (11, 'Alex Chen',    1),
  (16, 'Sam Okafor',   5),
  (19, 'Priya Patel',  2),
  (22, 'Jordan Smith', 3),
  (24, 'Mei Chen',     NULL),
  (26, 'Sam Okafor',   5);
