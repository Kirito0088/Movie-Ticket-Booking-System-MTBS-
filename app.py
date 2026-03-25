import os
import re
from collections import OrderedDict
from datetime import timedelta
from decimal import Decimal
from functools import wraps

from flask import Flask, flash, redirect, render_template, request, session, url_for

from config import APP_TITLE
from db.connection import execute_query
from utils.auth import login_user, register_user
from utils.booking import (
    cancel_booking,
    confirm_booking,
    get_all_bookings,
    get_available_seats,
    get_movies,
    get_revenue_report,
    get_shows_for_movie,
    get_user_bookings,
)


app = Flask(__name__)
app.secret_key = os.environ.get("MTBS_SECRET_KEY", "mtbs-dev-secret-key")


def current_user():
    user_id = session.get("user_id")
    if not user_id:
        return None
    rows = execute_query("SELECT * FROM Users WHERE user_id = %s", (user_id,), fetch=True)
    return rows[0] if rows else None


def role_required(role):
    def decorator(view):
        @wraps(view)
        def wrapped_view(*args, **kwargs):
            user = current_user()
            if not user:
                flash("Please log in to continue.", "error")
                return redirect(url_for("auth_page"))
            if user["role"] != role:
                flash("You do not have access to that page.", "error")
                return redirect(url_for("index"))
            return view(*args, **kwargs)

        return wrapped_view

    return decorator


def format_date(value):
    return value.strftime("%d %b %Y") if hasattr(value, "strftime") else str(value)


def format_time(value):
    if isinstance(value, timedelta):
        total_seconds = int(value.total_seconds())
        hours = total_seconds // 3600
        minutes = (total_seconds % 3600) // 60
        return f"{hours:02d}:{minutes:02d}"
    text = str(value)
    return text[:5] if len(text) >= 5 else text


def format_money(value):
    if value is None:
        return "0.00"
    if isinstance(value, Decimal):
        return f"{value:.2f}"
    return f"{float(value):.2f}"


def group_seats(seats):
    grouped = OrderedDict()
    for seat in seats:
        row_label = seat["seat_number"][0]
        grouped.setdefault(row_label, []).append(seat)
    for row_label in grouped:
        grouped[row_label].sort(key=lambda item: int(item["seat_number"][1:]))
    return grouped


def get_show_detail(show_id):
    rows = execute_query(
        """SELECT s.show_id, s.show_date, s.show_time, s.base_price, s.available_seats,
                  m.movie_id, m.title, m.genre, m.language, m.duration_min, m.rating,
                  sc.screen_type, t.name AS theatre, t.city
           FROM Shows s
           JOIN Movies m ON s.movie_id = m.movie_id
           JOIN Screens sc ON s.screen_id = sc.screen_id
           JOIN Theatres t ON sc.theatre_id = t.theatre_id
           WHERE s.show_id = %s""",
        (show_id,),
        fetch=True,
    )
    return rows[0] if rows else None


def get_admin_users():
    return execute_query(
        """SELECT user_id, username, full_name, email, phone, role, DATE(created_at) AS joined
           FROM Users
           ORDER BY user_id""",
        fetch=True,
    )


def get_admin_movies():
    return execute_query(
        """SELECT movie_id, title, genre, language, duration_min, rating, release_date, is_active
           FROM Movies
           ORDER BY release_date DESC, title""",
        fetch=True,
    )


@app.context_processor
def inject_globals():
    return {
        "APP_TITLE": APP_TITLE,
        "current_user": current_user(),
        "format_date": format_date,
        "format_time": format_time,
        "format_money": format_money,
    }


@app.get("/")
def index():
    user = current_user()
    if not user:
        return redirect(url_for("auth_page"))
    if user["role"] == "admin":
        return redirect(url_for("admin_dashboard"))
    return redirect(url_for("customer_dashboard"))


@app.get("/auth")
def auth_page():
    if current_user():
        return redirect(url_for("index"))
    return render_template("auth.html")


@app.post("/login")
def login():
    email = request.form.get("email", "").strip()
    password = request.form.get("password", "").strip()
    if not email or not password:
        flash("Email and password are required.", "error")
        return redirect(url_for("auth_page"))

    user = login_user(email, password)
    if not user:
        flash("Invalid email or password.", "error")
        return redirect(url_for("auth_page"))

    session.clear()
    session["user_id"] = user["user_id"]
    flash(f"Welcome back, {user['full_name']}.", "success")
    return redirect(url_for("index"))


@app.post("/register")
def register():
    full_name = request.form.get("full_name", "").strip()
    email = request.form.get("email", "").strip()
    phone = request.form.get("phone", "").strip()
    password = request.form.get("password", "").strip()
    confirm = request.form.get("confirm_password", "").strip()

    if not all([full_name, email, password, confirm]):
        flash("Full name, email, password and confirm password are required.", "error")
        return redirect(url_for("auth_page"))
    if password != confirm:
        flash("Password and confirm password do not match.", "error")
        return redirect(url_for("auth_page"))
    if len(password) < 6:
        flash("Password must be at least 6 characters long.", "error")
        return redirect(url_for("auth_page"))
    if "@" not in email or "." not in email.split("@")[-1]:
        flash("Please enter a valid email address.", "error")
        return redirect(url_for("auth_page"))
    if phone and not re.fullmatch(r"[0-9]{10}", phone):
        flash("Phone number must be exactly 10 digits.", "error")
        return redirect(url_for("auth_page"))

    base_username = re.sub(r"[^a-z0-9_]", "", email.split("@")[0].lower())
    if not base_username:
        base_username = re.sub(r"\s+", "_", full_name.lower())

    try:
        register_user(base_username, password, full_name, email, phone or None)
        flash("Account created successfully. You can log in now.", "success")
    except Exception as ex:
        message = str(ex)
        if "Duplicate entry" in message and "email" in message.lower():
            flash("This email is already registered.", "error")
        else:
            flash(message, "error")
    return redirect(url_for("auth_page"))


@app.post("/logout")
def logout():
    session.clear()
    flash("You have been logged out.", "success")
    return redirect(url_for("auth_page"))


@app.get("/dashboard")
@role_required("customer")
def customer_dashboard():
    movies = get_movies()
    selected_movie = None
    shows = []

    selected_movie_id = request.args.get("movie_id", type=int)
    if movies:
        if not selected_movie_id:
            selected_movie_id = movies[0]["movie_id"]
        selected_movie = next((movie for movie in movies if movie["movie_id"] == selected_movie_id), movies[0])
        shows = get_shows_for_movie(selected_movie["movie_id"])

    return render_template(
        "customer_dashboard.html",
        movies=movies,
        selected_movie=selected_movie,
        shows=shows,
    )


@app.get("/my-bookings")
@role_required("customer")
def customer_bookings():
    bookings = get_user_bookings(current_user()["user_id"])
    return render_template("customer_bookings.html", bookings=bookings)


@app.get("/shows/<int:show_id>/seats")
@role_required("customer")
def seat_selection(show_id):
    show = get_show_detail(show_id)
    if not show:
        flash("Show not found.", "error")
        return redirect(url_for("customer_dashboard"))

    seats = get_available_seats(show_id)
    grouped_seats = group_seats(seats)
    return render_template(
        "seat_selection.html",
        show=show,
        grouped_seats=grouped_seats,
        seat_count=len(seats),
    )


@app.post("/shows/<int:show_id>/book")
@role_required("customer")
def book_show(show_id):
    show = get_show_detail(show_id)
    if not show:
        flash("Show not found.", "error")
        return redirect(url_for("customer_dashboard"))

    seat_ids = request.form.getlist("seat_ids")
    try:
        booking_id = confirm_booking(current_user()["user_id"], show_id, seat_ids, float(show["base_price"]))
        flash(f"Booking confirmed. Your booking ID is #{booking_id}.", "success")
        return redirect(url_for("customer_dashboard", movie_id=show["movie_id"]))
    except Exception as ex:
        flash(str(ex), "error")
        return redirect(url_for("seat_selection", show_id=show_id))


@app.post("/bookings/<int:booking_id>/cancel")
@role_required("customer")
def cancel_user_booking(booking_id):
    booking_rows = execute_query(
        "SELECT booking_id FROM Bookings WHERE booking_id = %s AND user_id = %s",
        (booking_id, current_user()["user_id"]),
        fetch=True,
    )
    if not booking_rows:
        flash("Booking not found.", "error")
        return redirect(url_for("customer_bookings"))

    try:
        cancel_booking(booking_id)
        flash(f"Booking #{booking_id} cancelled.", "success")
    except Exception as ex:
        flash(str(ex), "error")
    return redirect(url_for("customer_bookings"))


@app.get("/admin")
@role_required("admin")
def admin_dashboard():
    revenue_rows = get_revenue_report()
    grand_total = sum(float(row["revenue"] or 0) for row in revenue_rows)
    return render_template(
        "admin_dashboard.html",
        movies=get_admin_movies(),
        bookings=get_all_bookings(),
        users=get_admin_users(),
        revenue_rows=revenue_rows,
        grand_total=grand_total,
    )


@app.post("/admin/movies")
@role_required("admin")
def add_movie():
    title = request.form.get("title", "").strip()
    genre = request.form.get("genre", "").strip()
    language = request.form.get("language", "").strip()
    duration = request.form.get("duration_min", type=int)
    rating = request.form.get("rating", "").strip()
    release_date = request.form.get("release_date", "").strip()
    description = request.form.get("description", "").strip()

    if not all([title, genre, language, duration, rating, release_date]):
        flash("All movie fields except description are required.", "error")
        return redirect(url_for("admin_dashboard"))

    try:
        execute_query(
            """INSERT INTO Movies (title, genre, language, duration_min, rating, release_date, description)
               VALUES (%s, %s, %s, %s, %s, %s, %s)""",
            (title, genre, language, duration, rating, release_date, description or None),
        )
        flash(f"Movie '{title}' added.", "success")
    except Exception as ex:
        flash(str(ex), "error")
    return redirect(url_for("admin_dashboard"))


@app.post("/admin/movies/<int:movie_id>/toggle")
@role_required("admin")
def toggle_movie(movie_id):
    rows = execute_query("SELECT is_active FROM Movies WHERE movie_id = %s", (movie_id,), fetch=True)
    if not rows:
        flash("Movie not found.", "error")
        return redirect(url_for("admin_dashboard"))

    new_value = 0 if rows[0]["is_active"] else 1
    execute_query("UPDATE Movies SET is_active = %s WHERE movie_id = %s", (new_value, movie_id))
    flash("Movie visibility updated.", "success")
    return redirect(url_for("admin_dashboard"))


if __name__ == "__main__":
    app.run(debug=True, port=5000)
