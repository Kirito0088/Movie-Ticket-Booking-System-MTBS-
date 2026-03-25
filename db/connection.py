# ============================================================
# db/connection.py – MySQL Connection Helper
# ============================================================

import mysql.connector
from mysql.connector import Error
import sys, os
sys.path.insert(0, os.path.dirname(os.path.dirname(__file__)))
from config import DB_CONFIG


def get_connection():
    """Returns a live MySQL connection using config.py settings."""
    try:
        conn = mysql.connector.connect(**DB_CONFIG)
        return conn
    except Error as e:
        raise ConnectionError(f"MySQL connection failed: {e}")


def execute_query(query: str, params=None, fetch: bool = False):
    """
    General-purpose query runner.
    - fetch=True  → returns list of rows (SELECT)
    - fetch=False → executes INSERT/UPDATE/DELETE, returns lastrowid
    """
    conn   = None
    cursor = None
    try:
        conn   = get_connection()
        cursor = conn.cursor(dictionary=True)
        cursor.execute(query, params or ())

        if fetch:
            return cursor.fetchall()
        else:
            conn.commit()
            return cursor.lastrowid
    except Error as e:
        if conn:
            conn.rollback()
        raise RuntimeError(f"Query error: {e}\nQuery: {query}")
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()


def execute_transaction(queries_params: list):
    """
    Executes multiple (query, params) tuples in a single transaction.
    Rolls back all if any fails.
    """
    conn   = None
    cursor = None
    try:
        conn   = get_connection()
        cursor = conn.cursor(dictionary=True)
        conn.autocommit = False
        results = []
        for query, params in queries_params:
            cursor.execute(query, params or ())
            results.append(cursor.lastrowid)
        conn.commit()
        return results
    except Error as e:
        if conn:
            conn.rollback()
        raise RuntimeError(f"Transaction failed: {e}")
    finally:
        if cursor:
            cursor.close()
        if conn and conn.is_connected():
            conn.close()
