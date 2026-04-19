# ============================================================
# init_db.py — Create the 'mtbs' database and seed sample data
#
# Run once before starting the app:
#   python init_db.py
# ============================================================
import hashlib
import mysql.connector
from config import DB_CONFIG


def hash_password(plain: str) -> str:
    return hashlib.sha256(plain.encode()).hexdigest()


def seed():
    # Connect without selecting a database so we can CREATE DATABASE
    cfg = {k: v for k, v in DB_CONFIG.items() if k != "database"}
    conn = mysql.connector.connect(**cfg)
    cursor = conn.cursor()

    print("Dropping and recreating database 'mtbs'...")
    cursor.execute("DROP DATABASE IF EXISTS mtbs")
    cursor.execute("CREATE DATABASE mtbs CHARACTER SET utf8mb4 COLLATE utf8mb4_unicode_ci")
    cursor.execute("USE mtbs")

    # ----------------------------------------------------------
    # TABLES
    # ----------------------------------------------------------
    cursor.execute("""
        CREATE TABLE Users (
            user_id       INT AUTO_INCREMENT PRIMARY KEY,
            username      VARCHAR(50)  NOT NULL UNIQUE,
            password_hash VARCHAR(64)  NOT NULL,
            full_name     VARCHAR(100) NOT NULL,
            email         VARCHAR(100) NOT NULL UNIQUE,
            phone         VARCHAR(10),
            role          ENUM('admin','customer') NOT NULL DEFAULT 'customer',
            created_at    DATETIME DEFAULT CURRENT_TIMESTAMP
        )
    """)

    cursor.execute("""
        CREATE TABLE Movies (
            movie_id     INT AUTO_INCREMENT PRIMARY KEY,
            title        VARCHAR(150) NOT NULL,
            genre        VARCHAR(80)  NOT NULL,
            language     ENUM('English','Hindi','Telugu','Tamil','Other') NOT NULL DEFAULT 'English',
            duration_min INT          NOT NULL,
            rating       ENUM('U','UA','A','S') NOT NULL DEFAULT 'UA',
            release_date DATE         NOT NULL,
            description  TEXT,
            is_active    TINYINT(1)   NOT NULL DEFAULT 1
        )
    """)

    cursor.execute("""
        CREATE TABLE Theatres (
            theatre_id    INT AUTO_INCREMENT PRIMARY KEY,
            name          VARCHAR(100) NOT NULL,
            location      VARCHAR(200) NOT NULL,
            city          VARCHAR(60)  NOT NULL,
            total_screens INT          NOT NULL DEFAULT 1
        )
    """)

    cursor.execute("""
        CREATE TABLE Screens (
            screen_id     INT AUTO_INCREMENT PRIMARY KEY,
            theatre_id    INT NOT NULL,
            screen_number INT NOT NULL,
            total_seats   INT NOT NULL,
            screen_type   ENUM('2D','3D','IMAX','4DX') NOT NULL DEFAULT '2D',
            FOREIGN KEY (theatre_id) REFERENCES Theatres(theatre_id) ON DELETE CASCADE,
            UNIQUE (theatre_id, screen_number)
        )
    """)

    cursor.execute("""
        CREATE TABLE Seats (
            seat_id     INT AUTO_INCREMENT PRIMARY KEY,
            screen_id   INT         NOT NULL,
            seat_number VARCHAR(10) NOT NULL,
            seat_type   ENUM('Regular','Premium','Recliner') NOT NULL DEFAULT 'Regular',
            FOREIGN KEY (screen_id) REFERENCES Screens(screen_id) ON DELETE CASCADE,
            UNIQUE (screen_id, seat_number)
        )
    """)

    cursor.execute("""
        CREATE TABLE Shows (
            show_id         INT AUTO_INCREMENT PRIMARY KEY,
            movie_id        INT          NOT NULL,
            screen_id       INT          NOT NULL,
            show_date       DATE         NOT NULL,
            show_time       TIME         NOT NULL,
            base_price      DECIMAL(7,2) NOT NULL,
            available_seats INT          NOT NULL,
            FOREIGN KEY (movie_id)  REFERENCES Movies(movie_id)  ON DELETE CASCADE,
            FOREIGN KEY (screen_id) REFERENCES Screens(screen_id) ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE Bookings (
            booking_id   INT AUTO_INCREMENT PRIMARY KEY,
            user_id      INT          NOT NULL,
            show_id      INT          NOT NULL,
            booking_time DATETIME     DEFAULT CURRENT_TIMESTAMP,
            total_amount DECIMAL(8,2) NOT NULL,
            num_seats    INT          NOT NULL,
            status       ENUM('confirmed','cancelled','pending') NOT NULL DEFAULT 'confirmed',
            FOREIGN KEY (user_id) REFERENCES Users(user_id) ON DELETE CASCADE,
            FOREIGN KEY (show_id) REFERENCES Shows(show_id) ON DELETE CASCADE
        )
    """)

    cursor.execute("""
        CREATE TABLE Booking_Seats (
            id         INT AUTO_INCREMENT PRIMARY KEY,
            booking_id INT NOT NULL,
            seat_id    INT NOT NULL,
            show_id    INT NOT NULL,
            FOREIGN KEY (booking_id) REFERENCES Bookings(booking_id) ON DELETE CASCADE,
            FOREIGN KEY (seat_id)    REFERENCES Seats(seat_id)       ON DELETE CASCADE,
            FOREIGN KEY (show_id)    REFERENCES Shows(show_id)       ON DELETE CASCADE,
            UNIQUE (seat_id, show_id)   -- one seat per show
        )
    """)

    # ----------------------------------------------------------
    # USERS  (passwords are SHA-256 hashed)
    # ----------------------------------------------------------
    users = [
        ("admin",      hash_password("admin123"),  "Admin User",    "admin@mtbs.com",   "9000000000", "admin"),
        ("rahul_mk",   hash_password("rahul123"),   "Rahul Mehta",   "rahul@gmail.com",  "9876543210", "customer"),
        ("priya_shah", hash_password("priya123"),   "Priya Shah",    "priya@gmail.com",  "9765432109", "customer"),
        ("arjun_s",    hash_password("arjun123"),   "Arjun Singh",   "arjun@gmail.com",  "9654321098", "customer"),
    ]
    cursor.executemany(
        "INSERT INTO Users (username, password_hash, full_name, email, phone, role) VALUES (%s,%s,%s,%s,%s,%s)",
        users,
    )

    # ----------------------------------------------------------
    # MOVIES  (8 current Gen-Z favourites, March 2026)
    # ----------------------------------------------------------
    movies = [
        ("Avengers: Endgame (Re-release)", "Action/Sci-Fi",     "English", 181, "UA", "2026-03-01", "The epic conclusion to the Infinity Saga, back on the big screen."),
        ("Dhurandhar",                     "Action/Drama",       "Hindi",   145, "UA", "2026-03-05", "An explosive action thriller topping the Bollywood charts."),
        ("Dhurandhar 2",                   "Action/Drama",       "Hindi",   152, "UA", "2026-03-20", "The saga concludes – back-to-back action and drama."),
        ("Spider-Man: Brand New Day",      "Superhero",          "English", 142, "UA", "2026-03-15", "Peter Parker's fresh start after the events of No Way Home."),
        ("Project Hail Mary",              "Sci-Fi/Drama",       "English", 135, "UA", "2026-03-20", "Ryan Gosling as humanity's last hope – an Andy Weir adaptation."),
        ("The Mandalorian & Grogu",        "Sci-Fi/Action",      "English", 125, "UA", "2026-03-25", "Mando and Grogu make their big-screen debut in this Star Wars epic."),
        ("Supergirl: Woman of Tomorrow",   "Superhero",          "English", 130, "UA", "2026-03-12", "Milly Alcock leads the newest DC Universe blockbuster."),
        ("Dune: Messiah",                  "Sci-Fi/Drama",       "English", 165, "UA", "2026-03-28", "Paul Atreides rules the empire in Denis Villeneuve's finale."),
    ]
    cursor.executemany(
        """INSERT INTO Movies (title, genre, language, duration_min, rating, release_date, description)
           VALUES (%s,%s,%s,%s,%s,%s,%s)""",
        movies,
    )

    # ----------------------------------------------------------
    # THEATRES + SCREENS
    # ----------------------------------------------------------
    theatres = [
        ("PVR Cinemas – Phoenix Mall",  "Phoenix Mall, Kurla",    "Mumbai",    3),
        ("INOX – Forum Mall",           "Forum Mall, Koramangala","Bengaluru",  2),
        ("Cinepolis – DLF Promenade",   "DLF Promenade, Vasant Kunj", "New Delhi", 2),
        ("PVR IMAX – Orion Mall",       "Orion Mall, Rajajinagar","Bengaluru",  1),
    ]
    cursor.executemany(
        "INSERT INTO Theatres (name, location, city, total_screens) VALUES (%s,%s,%s,%s)",
        theatres,
    )

    screens = [
        # (theatre_id, screen_number, total_seats, screen_type)
        (1, 1, 150, "2D"),
        (1, 2, 100, "3D"),
        (1, 3,  80, "IMAX"),
        (2, 1, 120, "2D"),
        (2, 2,  90, "3D"),
        (3, 1, 200, "IMAX"),
        (3, 2, 150, "4DX"),
        (4, 1, 120, "IMAX"),
    ]
    cursor.executemany(
        "INSERT INTO Screens (theatre_id, screen_number, total_seats, screen_type) VALUES (%s,%s,%s,%s)",
        screens,
    )

    # ----------------------------------------------------------
    # SEATS  (auto-generated for every screen)
    # screen_id: total_seats mapping
    # ----------------------------------------------------------
    screen_sizes = {1: 150, 2: 100, 3: 80, 4: 120, 5: 90, 6: 200, 7: 150, 8: 120}
    COLS = 10
    ROWS = "ABCDEFGHIJKLMNOPQRSTUVWXYZ"
    seats = []
    for screen_id, total in screen_sizes.items():
        num_rows = total // COLS
        for r in range(num_rows):
            row_letter = ROWS[r]
            stype = "Recliner" if r < 2 else "Premium" if r < 5 else "Regular"
            for col in range(1, COLS + 1):
                seats.append((screen_id, f"{row_letter}{col}", stype))
    cursor.executemany(
        "INSERT INTO Seats (screen_id, seat_number, seat_type) VALUES (%s,%s,%s)",
        seats,
    )

    # ----------------------------------------------------------
    # SHOWS  (3 demo dates: 26, 27, 28 March 2026)
    # ----------------------------------------------------------
    shows = [
        # (movie_id, screen_id, show_date, show_time, base_price, available_seats)
        (1, 1, "2026-03-26", "10:00:00", 350.00, 150),
        (1, 4, "2026-03-26", "14:30:00", 350.00, 120),
        (2, 2, "2026-03-26", "11:00:00", 250.00, 100),
        (3, 2, "2026-03-26", "15:00:00", 250.00, 100),
        (4, 3, "2026-03-27", "18:00:00", 450.00,  80),
        (5, 6, "2026-03-27", "20:30:00", 500.00, 200),
        (6, 7, "2026-03-28", "19:00:00", 450.00, 150),
        (7, 8, "2026-03-28", "16:00:00", 400.00, 120),
        (8, 6, "2026-03-28", "21:00:00", 550.00, 200),
        (5, 5, "2026-03-27", "13:00:00", 250.00,  90),
    ]
    cursor.executemany(
        """INSERT INTO Shows (movie_id, screen_id, show_date, show_time, base_price, available_seats)
           VALUES (%s,%s,%s,%s,%s,%s)""",
        shows,
    )

    # ----------------------------------------------------------
    # SAMPLE BOOKINGS  (so the admin dashboard isn't empty)
    # ----------------------------------------------------------
    cursor.execute(
        """INSERT INTO Bookings (user_id, show_id, total_amount, num_seats, status)
           VALUES (2, 1, 700.00, 2, 'confirmed'),
                  (3, 5, 900.00, 2, 'confirmed')"""
    )
    cursor.execute(
        """INSERT INTO Booking_Seats (booking_id, seat_id, show_id)
           VALUES (1, 1, 1), (1, 2, 1),
                  (2, 251, 5), (2, 252, 5)"""
    )
    cursor.execute(
        """UPDATE Shows SET available_seats = available_seats - 2
           WHERE show_id IN (1, 5)"""
    )

    conn.commit()
    cursor.close()
    conn.close()
    print("Done! Database 'mtbs' is ready.")
    print("\nDemo login credentials:")
    print("  Admin   : admin@mtbs.com  / admin123")
    print("  Customer: rahul@gmail.com / rahul123")


if __name__ == "__main__":
    seed()
