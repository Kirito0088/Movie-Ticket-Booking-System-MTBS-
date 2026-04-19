# ============================================================
# utils/auth.py — User authentication
# ============================================================
import hashlib
from db.connection import execute_query


def hash_password(plain: str) -> str:
    """Returns the SHA-256 hex digest of a plaintext password."""
    return hashlib.sha256(plain.encode()).hexdigest()


def login_user(email: str, password: str):
    """
    Look up a user by email + SHA-256 password hash.
    Returns the user row (dict) on success, or None on failure.
    """
    rows = execute_query(
        "SELECT * FROM Users WHERE email = %s AND password_hash = %s",
        (email, hash_password(password)),
        fetch=True,
    )
    return rows[0] if rows else None


def register_user(username: str, password: str, full_name: str, email: str, phone: str):
    """
    Insert a new customer account.
    Appends a counter to the username if it already exists.
    """
    pwd_hash = hash_password(password)

    # Make username unique
    final = username
    n = 1
    while execute_query("SELECT 1 FROM Users WHERE username = %s", (final,), fetch=True):
        final = f"{username}{n}"
        n += 1

    execute_query(
        """INSERT INTO Users (username, password_hash, full_name, email, phone, role)
           VALUES (%s, %s, %s, %s, %s, 'customer')""",
        (final, pwd_hash, full_name, email, phone),
    )
