# Movie Ticket Booking System (MTBS)

A DBMS mini-project built with **Python (Flask)** and **MySQL**.

## Project Structure

```
MTBS/
├── app.py          # Flask routes (all HTTP endpoints)
├── main.py         # Entry point – run this to start the server
├── config.py       # DB credentials and app title
├── init_db.py      # Creates the database and inserts sample data
├── requirements.txt
├── db/
│   └── connection.py   # MySQL helpers: execute_query, execute_transaction
├── utils/
│   ├── auth.py         # Login and registration logic
│   └── booking.py      # All booking-related DB queries
├── templates/          # Jinja2 HTML templates
│   ├── base.html
│   ├── auth.html
│   ├── customer_dashboard.html
│   ├── customer_bookings.html
│   ├── seat_selection.html
│   └── admin_dashboard.html
└── static/
    └── app.css
```

## Setup

1. **Install dependencies**
   ```bash
   pip install -r requirements.txt
   ```

2. **Configure MySQL** — edit `config.py` with your credentials.

3. **Create the database**
   ```bash
   python init_db.py
   ```

4. **Run the app**
   ```bash
   python main.py
   ```
   Open **http://127.0.0.1:5000** in your browser.

## Demo Credentials

| Role     | Email               | Password  |
|----------|---------------------|-----------|
| Admin    | admin@mtbs.com      | admin123  |
| Customer | rahul@gmail.com     | rahul123  |
| Customer | priya@gmail.com     | priya123  |

## DBMS Concepts Demonstrated

| Concept            | Where                                      |
|--------------------|--------------------------------------------|
| Normalization (3NF)| 8 tables: Users, Movies, Theatres, Screens, Seats, Shows, Bookings, Booking_Seats |
| Primary Keys       | Every table has `AUTO_INCREMENT` PK        |
| Foreign Keys       | Shows → Movies, Screens; Bookings → Users, Shows; etc. |
| UNIQUE constraints | `(seat_id, show_id)` in Booking_Seats prevents double-booking |
| Transactions       | `confirm_booking()` uses `FOR UPDATE` + atomic commit/rollback |
| JOINs              | All dashboard queries use multi-table JOINs |
| Aggregation        | Revenue report uses `COUNT`, `SUM`, `GROUP BY` |
| SHA-256 hashing    | Passwords stored as hashes, never plain text |
