"""Database management for JSON storage (CLI) and SQLite storage (Web)."""

import json
import os
import sqlite3
from contextlib import contextmanager
from datetime import datetime

from werkzeug.security import generate_password_hash

from config import (
    DATA_DIR,
    DATABASE_PATH,
    DEFAULT_ADMIN_EMAIL,
    DEFAULT_ADMIN_PASSWORD,
    DEFAULT_STUDENT_EMAIL,
    DEFAULT_STUDENT_PASSWORD,
    SCHOLARSHIP_FILE,
)


# ---------------------------------------------------------------------------
# JSON Storage Helpers (used for scholarship seeds & CLI records)
# ---------------------------------------------------------------------------

def load_data(filename):
    """Load JSON data from a file inside the data directory."""
    filepath = os.path.join(DATA_DIR, filename)
    try:
        with open(filepath, "r", encoding="utf-8") as file:
            return json.load(file)
    except FileNotFoundError:
        return []
    except json.JSONDecodeError:
        print(f"Warning: '{filename}' contains invalid JSON. Starting with an empty list.")
        return []


def save_data(filename, data):
    """Persist Python data structures as formatted JSON inside the data directory."""
    os.makedirs(DATA_DIR, exist_ok=True)
    filepath = os.path.join(DATA_DIR, filename)
    with open(filepath, "w", encoding="utf-8") as file:
        json.dump(data, file, indent=4, ensure_ascii=False)


def get_scholarships():
    """Return all scholarship schemes from data/scholarships.json."""
    return load_data("scholarships.json")


def get_students():
    """Return saved CLI student entries from data/students.json."""
    return load_data("students.json")


def get_results():
    """Return saved CLI eligibility results from data/results.json."""
    return load_data("results.json")


# ---------------------------------------------------------------------------
# SQLite Storage Helpers (used by the Flask web interface)
# ---------------------------------------------------------------------------

@contextmanager
def get_connection():
    """Yield a SQLite connection with Row access and automatic commit/close."""
    os.makedirs(os.path.dirname(DATABASE_PATH), exist_ok=True)
    connection = sqlite3.connect(DATABASE_PATH)
    connection.row_factory = sqlite3.Row
    connection.execute("PRAGMA foreign_keys = ON")
    try:
        yield connection
        connection.commit()
    except Exception:
        connection.rollback()
        raise
    finally:
        connection.close()


def _ensure_column(cursor, table_name, column_name, column_definition):
    """Safely add a column to an existing SQLite table if missing."""
    cursor.execute(f"PRAGMA table_info({table_name})")
    existing_columns = {row["name"] for row in cursor.fetchall()}
    if column_name not in existing_columns:
        cursor.execute(
            f"ALTER TABLE {table_name} ADD COLUMN {column_name} {column_definition}"
        )


def create_tables():
    """Initialize SQLite tables for users, scholarships, checks, and bookmarks."""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                full_name TEXT NOT NULL,
                email TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                role TEXT NOT NULL DEFAULT 'student',
                created_at TEXT NOT NULL
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS scholarships (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                name TEXT NOT NULL,
                provider TEXT NOT NULL DEFAULT '',
                description TEXT NOT NULL DEFAULT '',
                min_marks REAL NOT NULL,
                max_income REAL NOT NULL,
                categories TEXT NOT NULL,
                states TEXT NOT NULL,
                amount REAL NOT NULL,
                deadline TEXT NOT NULL,
                is_active INTEGER NOT NULL DEFAULT 1,
                created_at TEXT NOT NULL,
                updated_at TEXT NOT NULL
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS students (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER,
                name TEXT NOT NULL,
                marks REAL NOT NULL,
                income REAL NOT NULL,
                category TEXT NOT NULL,
                state TEXT NOT NULL,
                created_at TEXT NOT NULL,
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE SET NULL
            )
            """
        )
        _ensure_column(cursor, "students", "user_id", "INTEGER")

        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS results (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                student_id INTEGER NOT NULL,
                scholarship_name TEXT,
                amount REAL,
                deadline TEXT,
                checked_at TEXT NOT NULL,
                FOREIGN KEY (student_id) REFERENCES students (id) ON DELETE CASCADE
            )
            """
        )
        cursor.execute(
            """
            CREATE TABLE IF NOT EXISTS bookmarks (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL,
                scholarship_id INTEGER NOT NULL,
                status TEXT NOT NULL DEFAULT 'Saved',
                updated_at TEXT NOT NULL,
                UNIQUE (user_id, scholarship_id),
                FOREIGN KEY (user_id) REFERENCES users (id) ON DELETE CASCADE,
                FOREIGN KEY (scholarship_id) REFERENCES scholarships (id) ON DELETE CASCADE
            )
            """
        )


def seed_defaults(scholarship_file=None):
    """Seed initial scholarships from JSON and default demo accounts if empty."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    seed_path = scholarship_file or SCHOLARSHIP_FILE

    with get_connection() as connection:
        cursor = connection.cursor()

        cursor.execute("SELECT COUNT(*) AS cnt FROM scholarships")
        if cursor.fetchone()["cnt"] == 0 and os.path.exists(seed_path):
            with open(seed_path, "r", encoding="utf-8") as file:
                items = json.load(file)
            for item in items:
                cursor.execute(
                    """
                    INSERT INTO scholarships (
                        name, provider, description, min_marks, max_income,
                        categories, states, amount, deadline, is_active, created_at, updated_at
                    )
                    VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
                    """,
                    (
                        item["name"],
                        item.get("provider", ""),
                        item.get("description", ""),
                        item["min_marks"],
                        item["max_income"],
                        json.dumps(item["categories"]),
                        json.dumps(item["states"]),
                        item["amount"],
                        item["deadline"],
                        1 if item.get("is_active", True) else 0,
                        now,
                        now,
                    ),
                )

        cursor.execute("SELECT COUNT(*) AS cnt FROM users WHERE role = 'admin'")
        if cursor.fetchone()["cnt"] == 0:
            cursor.execute(
                """
                INSERT INTO users (full_name, email, password_hash, role, created_at)
                VALUES (?, ?, ?, 'admin', ?)
                """,
                (
                    "System Administrator",
                    DEFAULT_ADMIN_EMAIL.lower(),
                    generate_password_hash(DEFAULT_ADMIN_PASSWORD),
                    now,
                ),
            )

        cursor.execute("SELECT COUNT(*) AS cnt FROM users WHERE role = 'student'")
        if cursor.fetchone()["cnt"] == 0:
            cursor.execute(
                """
                INSERT INTO users (full_name, email, password_hash, role, created_at)
                VALUES (?, ?, ?, 'student', ?)
                """,
                (
                    "Vinay Kumar",
                    DEFAULT_STUDENT_EMAIL.lower(),
                    generate_password_hash(DEFAULT_STUDENT_PASSWORD),
                    now,
                ),
            )


# ---------------------------------------------------------------------------
# User Account CRUD
# ---------------------------------------------------------------------------

def create_user(full_name, email, password_hash, role="student"):
    """Register a new user account and return its user dictionary."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            """
            INSERT INTO users (full_name, email, password_hash, role, created_at)
            VALUES (?, ?, ?, ?, ?)
            """,
            (full_name.strip(), email.strip().lower(), password_hash, role, now),
        )
        user_id = cursor.lastrowid
    return get_user_by_id(user_id)


def get_user_by_email(email):
    """Fetch a user row by normalized email address."""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT * FROM users WHERE LOWER(email) = LOWER(?)",
            (email.strip(),),
        )
        row = cursor.fetchone()
        return dict(row) if row else None


def get_user_by_id(user_id):
    """Fetch a user row by primary key."""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("SELECT * FROM users WHERE id = ?", (user_id,))
        row = cursor.fetchone()
        return dict(row) if row else None


# ---------------------------------------------------------------------------
# Scholarship CRUD (SQLite)
# ---------------------------------------------------------------------------

def _deserialize_scholarship(row):
    """Convert a SQLite scholarship Row into a normalized Python dictionary."""
    data = dict(row)
    data["categories"] = json.loads(data["categories"])
    data["states"] = json.loads(data["states"])
    data["is_active"] = bool(data["is_active"])
    return data


def get_db_scholarships(active_only=True):
    """Return scholarships stored in SQLite."""
    query = "SELECT * FROM scholarships"
    if active_only:
        query += " WHERE is_active = 1"
    query += " ORDER BY amount DESC, deadline ASC"

    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(query)
        return [_deserialize_scholarship(row) for row in cursor.fetchall()]


def get_db_scholarship_by_id(scholarship_id):
    """Return one scholarship by ID from SQLite, or None."""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("SELECT * FROM scholarships WHERE id = ?", (scholarship_id,))
        row = cursor.fetchone()
        return _deserialize_scholarship(row) if row else None


def create_db_scholarship(payload):
    """Insert a new scholarship scheme into SQLite and return its ID."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            """
            INSERT INTO scholarships (
                name, provider, description, min_marks, max_income,
                categories, states, amount, deadline, is_active, created_at, updated_at
            )
            VALUES (?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?, ?)
            """,
            (
                payload["name"],
                payload.get("provider", ""),
                payload.get("description", ""),
                payload["min_marks"],
                payload["max_income"],
                json.dumps(payload["categories"]),
                json.dumps(payload["states"]),
                payload["amount"],
                payload["deadline"],
                1 if payload.get("is_active", True) else 0,
                now,
                now,
            ),
        )
        return cursor.lastrowid


def update_db_scholarship(scholarship_id, payload):
    """Update an existing scholarship scheme in SQLite."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            """
            UPDATE scholarships
            SET name = ?, provider = ?, description = ?, min_marks = ?,
                max_income = ?, categories = ?, states = ?, amount = ?,
                deadline = ?, is_active = ?, updated_at = ?
            WHERE id = ?
            """,
            (
                payload["name"],
                payload.get("provider", ""),
                payload.get("description", ""),
                payload["min_marks"],
                payload["max_income"],
                json.dumps(payload["categories"]),
                json.dumps(payload["states"]),
                payload["amount"],
                payload["deadline"],
                1 if payload.get("is_active", True) else 0,
                now,
                scholarship_id,
            ),
        )
        return cursor.rowcount > 0


def delete_db_scholarship(scholarship_id):
    """Delete a scholarship scheme by ID from SQLite."""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("DELETE FROM scholarships WHERE id = ?", (scholarship_id,))
        return cursor.rowcount > 0


# ---------------------------------------------------------------------------
# Eligibility Checks, History & Analytics
# ---------------------------------------------------------------------------

def save_student(student, user_id=None):
    """Insert a student check profile into SQLite and return the generated ID."""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            """
            INSERT INTO students (user_id, name, marks, income, category, state, created_at)
            VALUES (?, ?, ?, ?, ?, ?, ?)
            """,
            (
                user_id,
                student["name"],
                student["marks"],
                student["income"],
                student["category"],
                student["state"],
                student.get("checked_at", ""),
            ),
        )
        return cursor.lastrowid


def save_results(student_id, scholarships, checked_at):
    """Save matched scholarships (or a no-match log entry) for a student check."""
    with get_connection() as connection:
        cursor = connection.cursor()
        if not scholarships:
            cursor.execute(
                """
                INSERT INTO results (student_id, scholarship_name, amount, deadline, checked_at)
                VALUES (?, NULL, NULL, NULL, ?)
                """,
                (student_id, checked_at),
            )
        else:
            rows = [
                (
                    student_id,
                    scholarship["name"],
                    scholarship["amount"],
                    scholarship["deadline"],
                    checked_at,
                )
                for scholarship in scholarships
            ]
            cursor.executemany(
                """
                INSERT INTO results (student_id, scholarship_name, amount, deadline, checked_at)
                VALUES (?, ?, ?, ?, ?)
                """,
                rows,
            )


def get_history(user_id=None, guest_only=False):
    """Fetch eligibility check rows, optionally scoped to one user or guest checks."""
    query = """
        SELECT
            s.id AS student_id,
            s.user_id,
            s.name,
            s.marks,
            s.income,
            s.category,
            s.state,
            r.scholarship_name,
            r.amount,
            r.deadline,
            r.checked_at
        FROM students s
        LEFT JOIN results r ON s.id = r.student_id
    """
    params = ()
    if user_id is not None:
        query += " WHERE s.user_id = ?"
        params = (user_id,)
    elif guest_only:
        query += " WHERE s.user_id IS NULL"
    query += " ORDER BY r.checked_at DESC, s.id DESC, r.amount DESC"

    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(query, params)
        return [dict(row) for row in cursor.fetchall()]


def get_check_report(student_id):
    """Fetch one student check profile and its matched result rows for reporting."""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("SELECT * FROM students WHERE id = ?", (student_id,))
        student_row = cursor.fetchone()
        if not student_row:
            return None
        cursor.execute(
            """
            SELECT scholarship_name, amount, deadline, checked_at
            FROM results
            WHERE student_id = ? AND scholarship_name IS NOT NULL
            ORDER BY amount DESC
            """,
            (student_id,),
        )
        matched = [dict(row) for row in cursor.fetchall()]
        return {
            "student": dict(student_row),
            "matched": matched,
        }


def clear_history(user_id=None, guest_only=False):
    """Clear eligibility history globally, for a specific user, or for guests."""
    with get_connection() as connection:
        cursor = connection.cursor()
        if user_id is not None:
            cursor.execute("DELETE FROM students WHERE user_id = ?", (user_id,))
        elif guest_only:
            cursor.execute("DELETE FROM students WHERE user_id IS NULL")
        else:
            cursor.execute("DELETE FROM results")
            cursor.execute("DELETE FROM students")


def get_admin_stats():
    """Return summary metrics for the admin dashboard."""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute("SELECT COUNT(*) AS cnt FROM scholarships")
        total_schemes = cursor.fetchone()["cnt"]

        cursor.execute("SELECT COUNT(*) AS cnt FROM scholarships WHERE is_active = 1")
        active_schemes = cursor.fetchone()["cnt"]

        cursor.execute("SELECT COUNT(*) AS cnt FROM users WHERE role = 'student'")
        registered_students = cursor.fetchone()["cnt"]

        cursor.execute("SELECT COUNT(*) AS cnt FROM students")
        total_checks = cursor.fetchone()["cnt"]

        cursor.execute(
            """
            SELECT scholarship_name, COUNT(*) AS match_count
            FROM results
            WHERE scholarship_name IS NOT NULL
            GROUP BY scholarship_name
            ORDER BY match_count DESC
            LIMIT 1
            """
        )
        top_row = cursor.fetchone()

        return {
            "total_schemes": total_schemes,
            "active_schemes": active_schemes,
            "registered_students": registered_students,
            "total_checks": total_checks,
            "top_scheme": top_row["scholarship_name"] if top_row else "No checks yet",
            "top_scheme_count": top_row["match_count"] if top_row else 0,
        }


# ---------------------------------------------------------------------------
# Student Bookmarks / Application Tracker
# ---------------------------------------------------------------------------

def upsert_bookmark(user_id, scholarship_id, status="Saved"):
    """Save or update a student's bookmarked scholarship and application status."""
    now = datetime.now().strftime("%Y-%m-%d %H:%M:%S")
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            """
            INSERT INTO bookmarks (user_id, scholarship_id, status, updated_at)
            VALUES (?, ?, ?, ?)
            ON CONFLICT(user_id, scholarship_id)
            DO UPDATE SET status = excluded.status, updated_at = excluded.updated_at
            """,
            (user_id, scholarship_id, status, now),
        )


def remove_bookmark(user_id, scholarship_id):
    """Remove a bookmark for a student."""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "DELETE FROM bookmarks WHERE user_id = ? AND scholarship_id = ?",
            (user_id, scholarship_id),
        )


def get_user_bookmarks(user_id):
    """Return a user's saved/tracked scholarships joined with scheme details."""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            """
            SELECT
                b.scholarship_id,
                b.status,
                b.updated_at,
                s.name,
                s.provider,
                s.amount,
                s.deadline,
                s.min_marks,
                s.max_income,
                s.is_active
            FROM bookmarks b
            JOIN scholarships s ON b.scholarship_id = s.id
            WHERE b.user_id = ?
            ORDER BY s.deadline ASC
            """,
            (user_id,),
        )
        return [dict(row) for row in cursor.fetchall()]


def get_user_bookmark_ids(user_id):
    """Return a dict mapping scholarship_id -> status for a user."""
    with get_connection() as connection:
        cursor = connection.cursor()
        cursor.execute(
            "SELECT scholarship_id, status FROM bookmarks WHERE user_id = ?",
            (user_id,),
        )
        return {row["scholarship_id"]: row["status"] for row in cursor.fetchall()}
