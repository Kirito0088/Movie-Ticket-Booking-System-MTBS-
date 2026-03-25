-- ============================================================
-- Movie Ticket Booking System (MTBS) - Full Database Schema
-- Created for DBMS Mini Project
-- ============================================================

CREATE DATABASE IF NOT EXISTS mtbs;
USE mtbs;

-- ============================================================
-- TABLE 1: USERS
-- Stores registered user accounts (Admin + Customer)
-- ============================================================
CREATE TABLE IF NOT EXISTS Users (
    user_id       INT AUTO_INCREMENT PRIMARY KEY,
    username      VARCHAR(50)  NOT NULL UNIQUE,
    password_hash VARCHAR(255) NOT NULL,
    full_name     VARCHAR(100) NOT NULL,
    email         VARCHAR(100) NOT NULL UNIQUE,
    phone         VARCHAR(15),
    role          ENUM('admin', 'customer') NOT NULL DEFAULT 'customer',
    created_at    DATETIME DEFAULT CURRENT_TIMESTAMP,
    CONSTRAINT chk_email CHECK (email LIKE '%@%.%')
);

-- ============================================================
-- TABLE 2: MOVIES
-- Stores movie catalogue (static dataset)
-- ============================================================
CREATE TABLE IF NOT EXISTS Movies (
    movie_id      INT AUTO_INCREMENT PRIMARY KEY,
    title         VARCHAR(150) NOT NULL,
    genre         VARCHAR(80)  NOT NULL,
    language      ENUM('English', 'Hindi', 'Telugu', 'Tamil', 'Other') NOT NULL DEFAULT 'English',
    duration_min  INT          NOT NULL CHECK (duration_min > 0),
    rating        ENUM('U', 'UA', 'A', 'S') NOT NULL DEFAULT 'UA',
    release_date  DATE         NOT NULL,
    description   TEXT,
    is_active     TINYINT(1)   NOT NULL DEFAULT 1
);

-- ============================================================
-- TABLE 3: THEATRES
-- Stores cinema halls / multiplexes
-- ============================================================
CREATE TABLE IF NOT EXISTS Theatres (
    theatre_id    INT AUTO_INCREMENT PRIMARY KEY,
    name          VARCHAR(100) NOT NULL,
    location      VARCHAR(200) NOT NULL,
    city          VARCHAR(60)  NOT NULL,
    total_screens INT          NOT NULL DEFAULT 1 CHECK (total_screens >= 1)
);

-- ============================================================
-- TABLE 4: SCREENS
-- Each theatre has multiple screens
-- ============================================================
CREATE TABLE IF NOT EXISTS Screens (
    screen_id     INT AUTO_INCREMENT PRIMARY KEY,
    theatre_id    INT         NOT NULL,
    screen_number INT         NOT NULL,
    total_seats   INT         NOT NULL CHECK (total_seats > 0),
    screen_type   ENUM('2D', '3D', 'IMAX', '4DX') NOT NULL DEFAULT '2D',
    FOREIGN KEY (theatre_id) REFERENCES Theatres(theatre_id) ON DELETE CASCADE,
    UNIQUE (theatre_id, screen_number)
);

-- ============================================================
-- TABLE 5: SHOWS
-- A show = one movie at one screen on one date+time
-- ============================================================
CREATE TABLE IF NOT EXISTS Shows (
    show_id       INT AUTO_INCREMENT PRIMARY KEY,
    movie_id      INT          NOT NULL,
    screen_id     INT          NOT NULL,
    show_date     DATE         NOT NULL,
    show_time     TIME         NOT NULL,
    base_price    DECIMAL(7,2) NOT NULL CHECK (base_price > 0),
    available_seats INT        NOT NULL,
    FOREIGN KEY (movie_id)  REFERENCES Movies(movie_id)  ON DELETE CASCADE,
    FOREIGN KEY (screen_id) REFERENCES Screens(screen_id) ON DELETE CASCADE
);

-- ============================================================
-- TABLE 6: SEATS
-- Individual seat records per screen
-- ============================================================
CREATE TABLE IF NOT EXISTS Seats (
    seat_id       INT AUTO_INCREMENT PRIMARY KEY,
    screen_id     INT          NOT NULL,
    seat_number   VARCHAR(10)  NOT NULL,   -- e.g. A1, B12
    seat_type     ENUM('Regular', 'Premium', 'Recliner') NOT NULL DEFAULT 'Regular',
    FOREIGN KEY (screen_id) REFERENCES Screens(screen_id) ON DELETE CASCADE,
    UNIQUE (screen_id, seat_number)
);

-- ============================================================
-- TABLE 7: BOOKINGS
-- Each booking by a user for a show (can have multiple seats)
-- ============================================================
CREATE TABLE IF NOT EXISTS Bookings (
    booking_id    INT AUTO_INCREMENT PRIMARY KEY,
    user_id       INT          NOT NULL,
    show_id       INT          NOT NULL,
    booking_time  DATETIME     DEFAULT CURRENT_TIMESTAMP,
    total_amount  DECIMAL(8,2) NOT NULL,
    num_seats     INT          NOT NULL CHECK (num_seats >= 1),
    status        ENUM('confirmed', 'cancelled', 'pending') NOT NULL DEFAULT 'confirmed',
    FOREIGN KEY (user_id) REFERENCES Users(user_id)    ON DELETE CASCADE,
    FOREIGN KEY (show_id) REFERENCES Shows(show_id)    ON DELETE CASCADE
);

-- ============================================================
-- TABLE 8: BOOKING_SEATS (Junction table - Booking ↔ Seat)
-- Tracks which specific seat belongs to which booking
-- ============================================================
CREATE TABLE IF NOT EXISTS Booking_Seats (
    booking_seat_id INT AUTO_INCREMENT PRIMARY KEY,
    booking_id      INT NOT NULL,
    seat_id         INT NOT NULL,
    show_id         INT NOT NULL,
    FOREIGN KEY (booking_id) REFERENCES Bookings(booking_id) ON DELETE CASCADE,
    FOREIGN KEY (seat_id)    REFERENCES Seats(seat_id)       ON DELETE CASCADE,
    FOREIGN KEY (show_id)    REFERENCES Shows(show_id)       ON DELETE CASCADE,
    UNIQUE (seat_id, show_id)   -- a seat can only be booked once per show
);

-- ============================================================
-- SAMPLE DATA INSERTS
-- ============================================================

-- USERS (password_hash = sha2('password', 256) equivalent stored as plain for demo)
INSERT INTO Users (username, password_hash, full_name, email, phone, role) VALUES
('admin',      'admin123',   'Admin User',          'admin@mtbs.com',       '9000000000', 'admin'),
('rahul_mk',   'rahul123',   'Rahul Mehta',         'rahul@gmail.com',      '9876543210', 'customer'),
('priya_shah', 'priya123',   'Priya Shah',          'priya@gmail.com',      '9765432109', 'customer'),
('arjun_s',    'arjun123',   'Arjun Singh',         'arjun@gmail.com',      '9654321098', 'customer'),
('sneha_r',    'sneha123',   'Sneha Reddy',         'sneha@gmail.com',      '9543210987', 'customer');

-- MOVIES (10 current / upcoming 2025 releases beloved by Gen-Z)
INSERT INTO Movies (title, genre, language, duration_min, rating, release_date, description) VALUES
('Thunderbolts*',                  'Superhero/Action',    'English', 127, 'UA', '2025-05-02',
 'Marvel anti-heroes team up in this action-packed blockbuster starring Florence Pugh and Sebastian Stan.'),

('Superman (2025)',                 'Superhero/Action',    'English', 130, 'UA', '2025-07-11',
 'James Gunn reboots the iconic Man of Steel with David Corenswet in the lead role.'),

('Mission: Impossible – The Final Reckoning', 'Action/Thriller', 'English', 169, 'UA', '2025-05-21',
 'Tom Cruise returns as Ethan Hunt in the epic conclusion of the MI franchise.'),

('The Fantastic Four: First Steps', 'Superhero/Adventure', 'English', 130, 'UA', '2025-07-25',
 'The Fantastic Four join the MCU in a retro-futuristic adventure set in the 1960s.'),

('Jurassic World: Rebirth',        'Sci-Fi/Adventure',    'English', 121, 'UA', '2025-07-02',
 'A new chapter in the Jurassic franchise with a fresh cast deep in uncharted territory.'),

('Sikandar',                       'Action/Drama',        'Hindi',   155, 'UA', '2025-03-30',
 'Salman Khan stars as Sikandar in this high-octane action drama releasing on Eid.'),

('Raid 2',                         'Crime/Thriller',      'Hindi',   148, 'UA', '2025-05-01',
 'Ajay Devgn reprises his role as the fearless IRS officer in this gripping sequel.'),

('War 2',                          'Action/Spy',          'Hindi',   160, 'UA', '2025-08-14',
 'Hrithik Roshan and NTR Jr. face off in YRF Spy Universe\'s most explosive chapter.'),

('Chhaava',                        'Period/Action',       'Hindi',   150, 'UA', '2025-02-14',
 'Vicky Kaushal plays Chhatrapati Sambhaji Maharaj in this epic historical war drama.'),

('Sitaare Zameen Par',             'Drama/Comedy',        'Hindi',   140, 'U',  '2025-06-20',
 'Aamir Khan coaches a special-needs football team to victory in this heartwarming drama.');

-- THEATRES
INSERT INTO Theatres (name, location, city, total_screens) VALUES
('PVR Cinemas - Phoenix Mall',  'Phoenix Mall, Kurla West',        'Mumbai',    5),
('INOX Multiplex - Forum Mall', 'Forum Mall, Koramangala',         'Bengaluru', 4),
('Cinepolis - DLF Promenade',   'DLF Promenade, Vasant Kunj',     'New Delhi',  6),
('PVR IMAX - Orion Mall',       'Orion Mall, Rajajinagar',         'Bengaluru', 3);

-- SCREENS
INSERT INTO Screens (theatre_id, screen_number, total_seats, screen_type) VALUES
(1, 1, 150, '2D'),
(1, 2, 100, '3D'),
(1, 3, 80,  'IMAX'),
(2, 1, 120, '2D'),
(2, 2, 90,  '3D'),
(3, 1, 200, 'IMAX'),
(3, 2, 150, '4DX'),
(4, 1, 120, 'IMAX');

-- SEATS for Screen 1 (rows A–J, 15 seats each = 150 seats)
INSERT INTO Seats (screen_id, seat_number, seat_type)
SELECT 1, CONCAT(r, c), 
       CASE WHEN r IN ('A','B','C') THEN 'Recliner'
            WHEN r IN ('D','E','F') THEN 'Premium'
            ELSE 'Regular' END
FROM (SELECT 'A' r UNION SELECT 'B' UNION SELECT 'C' UNION SELECT 'D' UNION SELECT 'E'
               UNION SELECT 'F' UNION SELECT 'G' UNION SELECT 'H' UNION SELECT 'I' UNION SELECT 'J') rows,
     (SELECT 1 c UNION SELECT 2 UNION SELECT 3 UNION SELECT 4 UNION SELECT 5
              UNION SELECT 6 UNION SELECT 7 UNION SELECT 8 UNION SELECT 9 UNION SELECT 10
              UNION SELECT 11 UNION SELECT 12 UNION SELECT 13 UNION SELECT 14 UNION SELECT 15) cols;

-- SEATS for Screen 4 (rows A–H, 15 seats each = 120 seats)
INSERT INTO Seats (screen_id, seat_number, seat_type)
SELECT 4, CONCAT(r, c),
       CASE WHEN r IN ('A','B') THEN 'Recliner'
            WHEN r IN ('C','D','E') THEN 'Premium'
            ELSE 'Regular' END
FROM (SELECT 'A' r UNION SELECT 'B' UNION SELECT 'C' UNION SELECT 'D'
               UNION SELECT 'E' UNION SELECT 'F' UNION SELECT 'G' UNION SELECT 'H') rows,
     (SELECT 1 c UNION SELECT 2 UNION SELECT 3 UNION SELECT 4 UNION SELECT 5
              UNION SELECT 6 UNION SELECT 7 UNION SELECT 8 UNION SELECT 9 UNION SELECT 10
              UNION SELECT 11 UNION SELECT 12 UNION SELECT 13 UNION SELECT 14 UNION SELECT 15) cols;

-- SHOWS (movie + screen + date + time + price)
INSERT INTO Shows (movie_id, screen_id, show_date, show_time, base_price, available_seats) VALUES
(1, 1, '2026-03-26', '10:00:00', 250.00, 150),
(1, 2, '2026-03-26', '13:30:00', 350.00, 100),
(2, 3, '2026-03-27', '11:00:00', 450.00,  80),
(3, 1, '2026-03-26', '17:00:00', 280.00, 150),
(4, 2, '2026-03-27', '14:00:00', 350.00, 100),
(5, 3, '2026-03-28', '10:30:00', 400.00,  80),
(6, 4, '2026-03-26', '09:30:00', 220.00, 120),
(7, 4, '2026-03-27', '12:00:00', 220.00, 120),
(8, 4, '2026-03-28', '16:00:00', 230.00, 120),
(9, 1, '2026-03-29', '10:00:00', 240.00, 150),
(10,1, '2026-03-30', '14:00:00', 200.00, 150);

-- BOOKINGS
INSERT INTO Bookings (user_id, show_id, total_amount, num_seats, status) VALUES
(2, 1, 500.00, 2, 'confirmed'),
(3, 6, 440.00, 2, 'confirmed'),
(4, 7, 220.00, 1, 'confirmed'),
(5, 3, 900.00, 2, 'confirmed');

-- BOOKING_SEATS (linking bookings to specific seats)
INSERT INTO Booking_Seats (booking_id, seat_id, show_id) VALUES
(1, 1, 1),   -- Booking 1 → Seat A1 on Show 1
(1, 2, 1),   -- Booking 1 → Seat A2 on Show 1
(2, 151, 6), -- Booking 2 → Seat A1 of Screen4 on Show 6
(2, 152, 6),
(3, 153, 7),
(4, 61, 3),  -- Screen 1 seat
(4, 62, 3);

-- Update available_seats after bookings
UPDATE Shows SET available_seats = 148 WHERE show_id = 1;
UPDATE Shows SET available_seats = 118 WHERE show_id = 6;
UPDATE Shows SET available_seats = 119 WHERE show_id = 7;
UPDATE Shows SET available_seats = 78  WHERE show_id = 3;


-- ============================================================
-- IMPORTANT SQL QUERIES FOR VIVA
-- ============================================================

-- Q1: INNER JOIN – Get all shows with movie and theatre info
SELECT s.show_id, m.title AS movie, t.name AS theatre, sc.screen_type,
       s.show_date, s.show_time, s.base_price, s.available_seats
FROM Shows s
JOIN Movies  m  ON s.movie_id  = m.movie_id
JOIN Screens sc ON s.screen_id = sc.screen_id
JOIN Theatres t ON sc.theatre_id = t.theatre_id
WHERE s.show_date >= CURDATE()
ORDER BY s.show_date, s.show_time;

-- Q2: LEFT JOIN – Get all users and their bookings (including users with no bookings)
SELECT u.user_id, u.full_name, u.email,
       COUNT(b.booking_id) AS total_bookings,
       COALESCE(SUM(b.total_amount), 0) AS total_spent
FROM Users u
LEFT JOIN Bookings b ON u.user_id = b.user_id
WHERE u.role = 'customer'
GROUP BY u.user_id, u.full_name, u.email
ORDER BY total_bookings DESC;

-- Q3: SEAT AVAILABILITY – Check which seats are free for a given show
SELECT se.seat_id, se.seat_number, se.seat_type
FROM Seats se
WHERE se.screen_id = (SELECT screen_id FROM Shows WHERE show_id = 1)
  AND se.seat_id NOT IN (
        SELECT bs.seat_id
        FROM Booking_Seats bs
        WHERE bs.show_id = 1
  )
ORDER BY se.seat_number;

-- Q4: BOOKING LOGIC – Insert a new booking (use transaction)
START TRANSACTION;
  INSERT INTO Bookings (user_id, show_id, total_amount, num_seats, status)
  VALUES (2, 4, 280.00, 1, 'confirmed');
  
  SET @new_booking = LAST_INSERT_ID();
  
  INSERT INTO Booking_Seats (booking_id, seat_id, show_id)
  VALUES (@new_booking, 10, 4);
  
  UPDATE Shows
  SET available_seats = available_seats - 1
  WHERE show_id = 4;
COMMIT;

-- Q5: AGGREGATION – Total revenue per movie
SELECT m.title, COUNT(b.booking_id) AS total_bookings,
       SUM(b.total_amount) AS revenue,
       AVG(b.total_amount) AS avg_ticket_price
FROM Bookings b
JOIN Shows s  ON b.show_id  = s.show_id
JOIN Movies m ON s.movie_id = m.movie_id
WHERE b.status = 'confirmed'
GROUP BY m.movie_id, m.title
ORDER BY revenue DESC;

-- Q6: SUBQUERY – Movies that have shows with more than 100 available seats
SELECT title FROM Movies
WHERE movie_id IN (
    SELECT movie_id FROM Shows WHERE available_seats > 100
);

-- Q7: Booking history for a specific user
SELECT b.booking_id, m.title, t.name AS theatre,
       s.show_date, s.show_time, b.num_seats, b.total_amount, b.status
FROM Bookings b
JOIN Shows   s  ON b.show_id   = s.show_id
JOIN Movies  m  ON s.movie_id  = m.movie_id
JOIN Screens sc ON s.screen_id = sc.screen_id
JOIN Theatres t ON sc.theatre_id = t.theatre_id
WHERE b.user_id = 2
ORDER BY b.booking_time DESC;

-- Q8: CANCEL a booking and restore seat availability
START TRANSACTION;
  UPDATE Bookings SET status = 'cancelled' WHERE booking_id = 1;
  UPDATE Shows
  SET available_seats = available_seats + (SELECT num_seats FROM Bookings WHERE booking_id = 1)
  WHERE show_id = (SELECT show_id FROM Bookings WHERE booking_id = 1);
COMMIT;

-- Q9: Most popular movie by bookings
SELECT m.title, COUNT(b.booking_id) AS bookings_count
FROM Movies m
JOIN Shows s   ON m.movie_id = s.movie_id
JOIN Bookings b ON s.show_id = b.show_id
WHERE b.status = 'confirmed'
GROUP BY m.movie_id, m.title
ORDER BY bookings_count DESC
LIMIT 1;

-- Q10: Shows with occupancy rate
SELECT m.title, sc.screen_type, s.show_date, s.show_time,
       sc.total_seats,
       (sc.total_seats - s.available_seats) AS booked_seats,
       ROUND(((sc.total_seats - s.available_seats) / sc.total_seats) * 100, 2) AS occupancy_pct
FROM Shows s
JOIN Movies  m  ON s.movie_id  = m.movie_id
JOIN Screens sc ON s.screen_id = sc.screen_id
ORDER BY occupancy_pct DESC;
