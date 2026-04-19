# ============================================================
# db/connection.py — MySQL connection helpers
# ============================================================
import mysql.connector
from mysql.connector import Error
from config import DB_CONFIG


def get_connection():
    """Opens and returns a live MySQL connection."""
    try:
        return mysql.connector.connect(**DB_CONFIG)
    except Error as e:
        raise ConnectionError(f"MySQL connection failed: {e}")


def execute_query(query: str, params=None, fetch: bool = False):
    """
    Run a single SQL statement.
      fetch=True  → returns list[dict] (for SELECT)
      fetch=False → commits and returns lastrowid (for INSERT/UPDATE/DELETE)
    """
    conn = cursor = None
    try:
        conn = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(query, params or ())
        if fetch:
            return cursor.fetchall()
        conn.commit()
        return cursor.lastrowid
    except Error as e:
        if conn:
            conn.rollback()
        raise RuntimeError(f"Query failed: {e}")
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


def execute_transaction(statements: list):
    """
    Run multiple (query, params) pairs as a single atomic transaction.
    Rolls back everything if any statement fails.
    """
    conn = cursor = None
    try:
        conn = get_connection()
        conn.autocommit = False
        cursor = conn.cursor(dictionary=True)
        for query, params in statements:
            cursor.execute(query, params or ())
        conn.commit()
    except Error as e:
        if conn:
            conn.rollback()
        raise RuntimeError(f"Transaction failed: {e}")
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()
