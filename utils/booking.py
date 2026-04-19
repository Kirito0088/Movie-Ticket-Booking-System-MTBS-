# ============================================================
# utils/booking.py — All booking-related DB queries
# ============================================================
# DEMO NOTE: show_date >= '2026-03-26' is intentionally fixed
# so shows always appear during the viva demo regardless of the
# real current date.
# ============================================================
from mysql.connector import Error
from db.connection import execute_query, execute_transaction, get_connection

DEMO_DATE = "2026-03-26"   # treat this as "today" for the demo


def get_movies():
    """Return all active movies ordered by title."""
    return execute_query(
        "SELECT * FROM Movies WHERE is_active = 1 ORDER BY title",
        fetch=True,
    )


def get_shows_for_movie(movie_id: int):
    """Return upcoming shows for a given movie (pinned to DEMO_DATE)."""
    return execute_query(
        f"""SELECT s.show_id, s.show_date, s.show_time, s.base_price, s.available_seats,
                  sc.screen_type, sc.total_seats, t.name AS theatre, t.city
           FROM Shows s
           JOIN Screens sc ON s.screen_id = sc.screen_id
           JOIN Theatres t  ON sc.theatre_id = t.theatre_id
           WHERE s.movie_id = %s AND s.show_date >= '{DEMO_DATE}'
           ORDER BY s.show_date, s.show_time""",
        (movie_id,),
        fetch=True,
    )


def get_available_seats(show_id: int):
    """Return seats that are not yet booked (confirmed/pending) for a show."""
    return execute_query(
        """SELECT se.seat_id, se.seat_number, se.seat_type
           FROM Seats se
           JOIN Shows sh ON se.screen_id = sh.screen_id
           LEFT JOIN Booking_Seats bs
                  ON bs.seat_id = se.seat_id AND bs.show_id = sh.show_id
           LEFT JOIN Bookings b
                  ON b.booking_id = bs.booking_id
                 AND b.status IN ('confirmed', 'pending')
           WHERE sh.show_id = %s
             AND b.booking_id IS NULL
           ORDER BY se.seat_number""",
        (show_id,),
        fetch=True,
    )


def confirm_booking(user_id: int, show_id: int, seat_ids: list, price_per_seat: float):
    """
    Book seats for a show inside a transaction (prevents double-booking).
    Returns the new booking_id.
    """
    seat_ids = [int(sid) for sid in seat_ids]
    if not seat_ids:
        raise ValueError("At least one seat must be selected.")
    if len(seat_ids) != len(set(seat_ids)):
        raise ValueError("Duplicate seats selected.")

    num_seats    = len(seat_ids)
    total_amount = num_seats * price_per_seat
    conn = cursor = None

    try:
        conn = get_connection()
        conn.autocommit = False
        cursor = conn.cursor(dictionary=True)

        # Lock the show row to prevent race conditions
        cursor.execute(
            "SELECT available_seats FROM Shows WHERE show_id = %s FOR UPDATE",
            (show_id,),
        )
        show_row = cursor.fetchone()
        if not show_row:
            raise ValueError("Show not found.")
        if show_row["available_seats"] < num_seats:
            raise ValueError("Not enough seats available.")

        # Verify each selected seat is still free
        placeholders = ", ".join(["%s"] * num_seats)
        cursor.execute(
            f"""SELECT se.seat_id
                FROM Seats se
                JOIN Shows sh ON sh.screen_id = se.screen_id
                LEFT JOIN Booking_Seats bs
                       ON bs.seat_id = se.seat_id AND bs.show_id = sh.show_id
                LEFT JOIN Bookings b
                       ON b.booking_id = bs.booking_id
                      AND b.status IN ('confirmed', 'pending')
                WHERE sh.show_id = %s AND se.seat_id IN ({placeholders})
                  AND b.booking_id IS NULL
                FOR UPDATE""",
            (show_id, *seat_ids),
        )
        available_ids = {r["seat_id"] for r in cursor.fetchall()}
        taken = [sid for sid in seat_ids if sid not in available_ids]
        if taken:
            raise ValueError("One or more selected seats are no longer available.")

        # Insert booking
        cursor.execute(
            """INSERT INTO Bookings (user_id, show_id, total_amount, num_seats, status)
               VALUES (%s, %s, %s, %s, 'confirmed')""",
            (user_id, show_id, total_amount, num_seats),
        )
        booking_id = cursor.lastrowid

        # Insert booking-seat links
        cursor.executemany(
            "INSERT INTO Booking_Seats (booking_id, seat_id, show_id) VALUES (%s, %s, %s)",
            [(booking_id, sid, show_id) for sid in seat_ids],
        )

        # Decrement available seats
        cursor.execute(
            "UPDATE Shows SET available_seats = available_seats - %s WHERE show_id = %s",
            (num_seats, show_id),
        )

        conn.commit()
        return booking_id

    except Error as e:
        if conn:
            conn.rollback()
        raise RuntimeError(f"Booking failed: {e}")
    except Exception:
        if conn:
            conn.rollback()
        raise
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


def cancel_booking(booking_id: int):
    """Cancel a booking and restore the seat count."""
    rows = execute_query(
        "SELECT show_id, num_seats, status FROM Bookings WHERE booking_id = %s",
        (booking_id,),
        fetch=True,
    )
    if not rows:
        raise ValueError("Booking not found.")
    if rows[0]["status"] == "cancelled":
        raise ValueError("Booking is already cancelled.")

    show_id   = rows[0]["show_id"]
    num_seats = rows[0]["num_seats"]

    execute_transaction([
        ("DELETE FROM Booking_Seats WHERE booking_id = %s", (booking_id,)),
        ("UPDATE Bookings SET status = 'cancelled' WHERE booking_id = %s", (booking_id,)),
        ("UPDATE Shows SET available_seats = available_seats + %s WHERE show_id = %s",
         (num_seats, show_id)),
    ])


def get_user_bookings(user_id: int):
    """Return all bookings for a customer (newest first)."""
    return execute_query(
        """SELECT b.booking_id, m.title, t.name AS theatre, sc.screen_type,
                  s.show_date, s.show_time, b.num_seats, b.total_amount, b.status
           FROM Bookings b
           JOIN Shows    s  ON b.show_id    = s.show_id
           JOIN Movies   m  ON s.movie_id   = m.movie_id
           JOIN Screens  sc ON s.screen_id  = sc.screen_id
           JOIN Theatres t  ON sc.theatre_id = t.theatre_id
           WHERE b.user_id = %s
           ORDER BY b.booking_time DESC""",
        (user_id,),
        fetch=True,
    )


def get_all_bookings():
    """Return every booking (admin view, newest first)."""
    return execute_query(
        """SELECT b.booking_id, u.username, u.full_name, m.title,
                  t.name AS theatre, s.show_date, s.show_time,
                  b.num_seats, b.total_amount, b.status, b.booking_time
           FROM Bookings  b
           JOIN Users    u  ON b.user_id    = u.user_id
           JOIN Shows    s  ON b.show_id    = s.show_id
           JOIN Movies   m  ON s.movie_id   = m.movie_id
           JOIN Screens  sc ON s.screen_id  = sc.screen_id
           JOIN Theatres t  ON sc.theatre_id = t.theatre_id
           ORDER BY b.booking_time DESC""",
        fetch=True,
    )


def get_revenue_report():
    """Revenue grouped by movie (confirmed bookings only)."""
    return execute_query(
        """SELECT m.title,
                  COUNT(b.booking_id) AS total_bookings,
                  SUM(b.num_seats)    AS tickets_sold,
                  SUM(b.total_amount) AS revenue
           FROM Bookings b
           JOIN Shows  s ON b.show_id  = s.show_id
           JOIN Movies m ON s.movie_id = m.movie_id
           WHERE b.status = 'confirmed'
           GROUP BY m.movie_id, m.title
           ORDER BY revenue DESC""",
        fetch=True,
    )
