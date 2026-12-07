"""SQLite database initialization, connection scope, and parameterized queries."""

from __future__ import annotations

import sqlite3
from collections.abc import Iterator
from contextlib import contextmanager
from pathlib import Path

SEED_USERS: tuple[tuple[int, str, str], ...] = (
    (1, "Olena Koval", "Employee"),
    (2, "Maksym Bondar", "Employee"),
    (3, "Ihor Melnyk", "IT Specialist"),
    (4, "Anna Savchenko", "IT Specialist"),
)

SCHEMA_SQL = """
CREATE TABLE IF NOT EXISTS users (
    id INTEGER PRIMARY KEY,
    name TEXT NOT NULL,
    role TEXT NOT NULL CHECK (role IN ('Employee', 'IT Specialist'))
);

CREATE TABLE IF NOT EXISTS tickets (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    subject TEXT NOT NULL,
    description TEXT NOT NULL,
    category TEXT NOT NULL CHECK (category IN ('Hardware', 'Software', 'Access')),
    status TEXT NOT NULL CHECK (status IN ('Open', 'In Progress', 'Resolved', 'Closed')),
    priority TEXT NOT NULL CHECK (priority IN ('Not Set', 'Low', 'Medium', 'High', 'Critical')),
    author_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    assignee_id INTEGER NULL REFERENCES users(id) ON DELETE RESTRICT,
    created_at TEXT NOT NULL
);

CREATE TABLE IF NOT EXISTS comments (
    id INTEGER PRIMARY KEY AUTOINCREMENT,
    ticket_id INTEGER NOT NULL REFERENCES tickets(id) ON DELETE RESTRICT,
    author_id INTEGER NOT NULL REFERENCES users(id) ON DELETE RESTRICT,
    text TEXT NOT NULL,
    created_at TEXT NOT NULL
);
"""


@contextmanager
def connection_scope(
    db_path: str | Path, *, immediate: bool = False
) -> Iterator[sqlite3.Connection]:
    """Open a SQLite connection with FK checks, manage transaction, and always close."""
    conn = sqlite3.connect(str(db_path), check_same_thread=False)
    conn.row_factory = sqlite3.Row
    try:
        conn.execute("PRAGMA foreign_keys = ON;")
        if immediate:
            conn.execute("BEGIN IMMEDIATE;")
        yield conn
        if conn.in_transaction:
            conn.commit()
    except Exception:
        if conn.in_transaction:
            conn.rollback()
        raise
    finally:
        conn.close()


def init_db(db_path: str | Path) -> None:
    """Create schema tables if missing and insert seed users idempotently."""
    path = Path(db_path)
    path.parent.mkdir(parents=True, exist_ok=True)
    with connection_scope(path) as conn:
        conn.executescript(SCHEMA_SQL)
        conn.executemany(
            "INSERT OR IGNORE INTO users (id, name, role) VALUES (?, ?, ?);",
            SEED_USERS,
        )


def fetch_users(db_path: Path, role: str | None = None) -> list[dict]:
    """Fetch users ordered by id ASC, optionally filtered by role."""
    with connection_scope(db_path) as conn:
        if role is not None:
            rows = conn.execute(
                "SELECT id, name, role FROM users WHERE role = ? ORDER BY id ASC;",
                (role,),
            ).fetchall()
        else:
            rows = conn.execute(
                "SELECT id, name, role FROM users ORDER BY id ASC;"
            ).fetchall()
        return [dict(row) for row in rows]


def fetch_user_by_id_conn(conn: sqlite3.Connection, user_id: int) -> dict | None:
    """Fetch a single user by id using an active connection."""
    row = conn.execute(
        "SELECT id, name, role FROM users WHERE id = ?;",
        (user_id,),
    ).fetchone()
    return dict(row) if row is not None else None


def fetch_user_by_id(db_path: Path, user_id: int) -> dict | None:
    """Fetch a single user by id."""
    with connection_scope(db_path) as conn:
        return fetch_user_by_id_conn(conn, user_id)


def insert_ticket(
    db_path: Path,
    *,
    subject: str,
    description: str,
    category: str,
    author_id: int,
    created_at: str,
) -> dict:
    """Insert a new ticket with server-assigned defaults and return it."""
    with connection_scope(db_path, immediate=True) as conn:
        cursor = conn.execute(
            """
            INSERT INTO tickets (
                subject, description, category, status, priority,
                author_id, assignee_id, created_at
            )
            VALUES (?, ?, ?, 'Open', 'Not Set', ?, NULL, ?);
            """,
            (subject, description, category, author_id, created_at),
        )
        row = conn.execute(
            "SELECT * FROM tickets WHERE id = ?;",
            (cursor.lastrowid,),
        ).fetchone()
        return dict(row)


def fetch_all_tickets(db_path: Path) -> list[dict]:
    """Fetch all tickets ordered by created_at ASC, id ASC."""
    with connection_scope(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM tickets ORDER BY created_at ASC, id ASC;"
        ).fetchall()
        return [dict(row) for row in rows]


def fetch_ticket_by_id_conn(conn: sqlite3.Connection, ticket_id: int) -> dict | None:
    """Fetch a single ticket by id using an active connection."""
    row = conn.execute(
        "SELECT * FROM tickets WHERE id = ?;",
        (ticket_id,),
    ).fetchone()
    return dict(row) if row is not None else None


def fetch_ticket_by_id(db_path: Path, ticket_id: int) -> dict | None:
    """Fetch a single ticket by id."""
    with connection_scope(db_path) as conn:
        return fetch_ticket_by_id_conn(conn, ticket_id)


def update_ticket_fields_conn(
    conn: sqlite3.Connection,
    ticket_id: int,
    *,
    category: str,
    priority: str,
    assignee_id: int | None,
) -> dict:
    """Update editable ticket fields via static parameterized SQL within active tx."""
    conn.execute(
        """
        UPDATE tickets
        SET category = ?, priority = ?, assignee_id = ?
        WHERE id = ?;
        """,
        (category, priority, assignee_id, ticket_id),
    )
    row = conn.execute(
        "SELECT * FROM tickets WHERE id = ?;",
        (ticket_id,),
    ).fetchone()
    return dict(row)


def update_ticket_status_conn(
    conn: sqlite3.Connection, ticket_id: int, new_status: str
) -> dict:
    """Update ticket status via static parameterized SQL within active tx."""
    conn.execute(
        "UPDATE tickets SET status = ? WHERE id = ?;",
        (new_status, ticket_id),
    )
    row = conn.execute(
        "SELECT * FROM tickets WHERE id = ?;",
        (ticket_id,),
    ).fetchone()
    return dict(row)


def insert_comment(
    db_path: Path,
    *,
    ticket_id: int,
    author_id: int,
    text: str,
    created_at: str,
) -> dict:
    """Insert a comment and return it."""
    with connection_scope(db_path, immediate=True) as conn:
        cursor = conn.execute(
            """
            INSERT INTO comments (ticket_id, author_id, text, created_at)
            VALUES (?, ?, ?, ?);
            """,
            (ticket_id, author_id, text, created_at),
        )
        row = conn.execute(
            "SELECT * FROM comments WHERE id = ?;",
            (cursor.lastrowid,),
        ).fetchone()
        return dict(row)


def fetch_comments_by_ticket(db_path: Path, ticket_id: int) -> list[dict]:
    """Fetch comments for a ticket ordered by created_at ASC, id ASC."""
    with connection_scope(db_path) as conn:
        rows = conn.execute(
            "SELECT * FROM comments WHERE ticket_id = ? ORDER BY created_at ASC, id ASC;",
            (ticket_id,),
        ).fetchall()
        return [dict(row) for row in rows]
