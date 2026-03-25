# ============================================================
# utils/auth.py – Authentication helpers
# ============================================================
import hashlib
from db.connection import execute_query


def hash_password(password: str) -> str:
    """Returns SHA-256 hash of the given password."""
    return hashlib.sha256(password.encode()).hexdigest()


def login_user(email: str, password: str):
    """
    Authenticates a user by EMAIL (not username).
    Tries SHA-256 hash first, then plain text (for demo sample data).
    Returns user dict on success, None on failure.
    """
    pwd_hash = hash_password(password)

    # Try hashed password (for newly registered users)
    rows = execute_query(
        "SELECT * FROM Users WHERE email = %s AND password_hash = %s",
        (email, pwd_hash),
        fetch=True
    )
    if rows:
        return rows[0]

    # Fallback: plain text match (for demo/sample data inserted without hashing)
    rows = execute_query(
        "SELECT * FROM Users WHERE email = %s AND password_hash = %s",
        (email, password),
        fetch=True
    )
    return rows[0] if rows else None


def register_user(username: str, password: str, full_name: str, email: str, phone: str):
    """
    Registers a new customer with SHA-256 hashed password.
    Returns the new user_id.
    If username already exists, appends a number to make it unique.
    """
    pwd_hash = hash_password(password)

    # Ensure unique username
    final_username = username
    counter = 1
    while True:
        existing = execute_query(
            "SELECT user_id FROM Users WHERE username = %s",
            (final_username,), fetch=True
        )
        if not existing:
            break
        final_username = f"{username}{counter}"
        counter += 1

    return execute_query(
        """INSERT INTO Users (username, password_hash, full_name, email, phone, role)
           VALUES (%s, %s, %s, %s, %s, 'customer')""",
        (final_username, pwd_hash, full_name, email, phone)
    )
