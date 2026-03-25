import os
import sys
import mysql.connector

sys.path.insert(0, os.path.dirname(os.path.abspath(__file__)))
from config import DB_CONFIG

with open(os.path.join("db", "schema.sql"), "r", encoding="utf-8") as f:
    sql_content = f.read()

schema_part = sql_content.split("-- ============================================================\n-- SAMPLE DATA INSERTS")[0]

test_config = DB_CONFIG.copy()
if "database" in test_config:
    del test_config["database"]

conn = mysql.connector.connect(**test_config)
cursor = conn.cursor()

cursor.execute("DROP DATABASE IF EXISTS mtbs")
cursor.execute("CREATE DATABASE mtbs")
cursor.execute("USE mtbs")

for stmt in schema_part.split(';'):
    if stmt.strip():
        cursor.execute(stmt)

# 2. Insert Users
cursor.execute("""
INSERT INTO Users (username, password_hash, full_name, email, phone, role) VALUES
('admin',      'admin123',   'Admin User',          'admin@mtbs.com',       '9000000000', 'admin'),
('rahul_mk',   'rahul123',   'Rahul Mehta',         'rahul@gmail.com',      '9876543210', 'customer'),
('priya_shah', 'priya123',   'Priya Shah',          'priya@gmail.com',      '9765432109', 'customer'),
('arjun_s',    'arjun123',   'Arjun Singh',         'arjun@gmail.com',      '9654321098', 'customer');
""")

# 3. Correct requested Movies!
cursor.execute("""
INSERT INTO Movies (title, genre, language, duration_min, rating, release_date, description) VALUES
('Avengers: Endgame (2026 Re-release)', 'Action/Sci-Fi', 'English', 181, 'UA', '2026-03-01', 'The epic conclusion to the Infinity Saga returns to the big screen.'),
('Dhurandhar 1',                        'Action/Drama',  'Hindi',   145, 'UA', '2026-03-05', 'The highly-awaited first chapter of the explosive Dhurandhar saga.'),
('Dhurandhar 2',                        'Action/Drama',  'Hindi',   152, 'A',  '2026-03-20', 'The saga concludes in this action-packed finale releasing back-to-back.'),
('Spider-Man: Brand New Day',           'Superhero',     'English', 142, 'UA', '2026-03-15', 'Peter Parker swings into a fresh start after the events of No Way Home.'),
('Project Hail Mary',                   'Sci-Fi/Drama',  'English', 135, 'U',  '2026-03-20', 'Ryan Gosling stars as Ryland Grace, humanitys last hope in this Andy Weir adaptation.'),
('The Mandalorian & Grogu',             'Sci-Fi/Action', 'English', 125, 'U',  '2026-03-25', 'Mando and Grogu make their leap to cinemas in this Star Wars epic.'),
('Supergirl: Woman of Tomorrow',        'Superhero',     'English', 130, 'UA', '2026-03-12', 'Milly Alcock stars in the newest DC Universe blockbuster.'),
('Dune: Part Three (Messiah)',          'Sci-Fi/Drama',  'English', 165, 'A',  '2026-03-28', 'Paul Atreides rules the empire in Denis Villeneuves spectacular finale.');
""")

# 4. Insert Theatres
cursor.execute("""
INSERT INTO Theatres (name, location, city, total_screens) VALUES
('PVR Cinemas - Phoenix Mall',  'Phoenix Mall', 'Mumbai', 3),
('INOX Multiplex - Forum Mall', 'Forum Mall',   'Bengaluru', 2),
('Cinepolis - DLF Promenade',   'DLF Promenade','New Delhi', 2),
('PVR IMAX - Orion Mall',       'Orion Mall',   'Bengaluru', 1);
""")

# 5. Insert Screens (Total 8 screens across theatres)
cursor.execute("""
INSERT INTO Screens (theatre_id, screen_number, total_seats, screen_type) VALUES
(1, 1, 150, '2D'), (1, 2, 100, '3D'), (1, 3, 80,  'IMAX'),
(2, 1, 120, '2D'), (2, 2, 90,  '3D'),
(3, 1, 200, 'IMAX'), (3, 2, 150, '4DX'),
(4, 1, 120, 'IMAX');
""")

# 6. Generate EXACT physical seats for ALL screens
# Screen capacity matching: 1:150, 2:100, 3:80, 4:120, 5:90, 6:200, 7:150, 8:120
screen_capacities = {1:150, 2:100, 3:80, 4:120, 5:90, 6:200, 7:150, 8:120}
seat_inserts = []
row_letters = 'ABCDEFGHIJKLMNOPQRSTUVWXYZ'

for screen_id, total in screen_capacities.items():
    cols_per_row = 10
    rows = total // cols_per_row 
    for r_idx in range(rows):
        row_char = row_letters[r_idx]
        for col_idx in range(1, cols_per_row + 1):
            stype = 'Recliner' if r_idx < 2 else 'Premium' if r_idx < 5 else 'Regular'
            seat_inserts.append((screen_id, f"{row_char}{col_idx}", stype))

cursor.executemany(
    "INSERT INTO Seats (screen_id, seat_number, seat_type) VALUES (%s, %s, %s)",
    seat_inserts
)

# 7. Insert Shows mapping new movies (Future dates for March 2026)
cursor.execute("""
INSERT INTO Shows (movie_id, screen_id, show_date, show_time, base_price, available_seats) VALUES
(1, 1, '2026-03-26', '10:00:00', 350.00, 150),
(1, 4, '2026-03-26', '14:30:00', 350.00, 120),
(2, 2, '2026-03-26', '11:00:00', 250.00, 100),
(3, 2, '2026-03-26', '15:00:00', 250.00, 100),
(4, 3, '2026-03-27', '18:00:00', 450.00,  80),
(5, 6, '2026-03-27', '20:30:00', 500.00, 200),
(6, 7, '2026-03-28', '19:00:00', 450.00, 150),
(7, 8, '2026-03-28', '16:00:00', 400.00, 120),
(8, 6, '2026-03-29', '21:00:00', 550.00, 200),
(1, 3, '2026-03-29', '11:00:00', 450.00, 80),
(5, 5, '2026-03-30', '13:00:00', 250.00, 90);
""")

# 8. Add some dummy bookings just for the demo
cursor.execute("""
INSERT INTO Bookings (user_id, show_id, total_amount, num_seats, status) VALUES
(2, 1, 700.00, 2, 'confirmed'),
(3, 5, 900.00, 2, 'confirmed');
""")

# 9. Link Bookings with specific seats
cursor.execute("""
INSERT INTO Booking_Seats (booking_id, seat_id, show_id) VALUES
(1, 1, 1),
(1, 2, 1),
(2, 251, 5),
(2, 252, 5);
""")

# 10. Adjust available seats tally for those two shows
cursor.execute("""
UPDATE Shows SET available_seats = CASE show_id
    WHEN 1 THEN 148
    WHEN 5 THEN 78
    ELSE available_seats
END;
""")

conn.commit()
cursor.close()
conn.close()
print("SUCCESS: Database fully created and seeded!")
