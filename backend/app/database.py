import json
import sqlite3
from pathlib import Path
from typing import Any

DB_PATH = Path(__file__).resolve().parents[1] / "project_management_mvp.db"


def get_connection() -> sqlite3.Connection:
    connection = sqlite3.connect(DB_PATH)
    connection.row_factory = sqlite3.Row
    return connection


def ensure_db() -> None:
    init_db()


def init_db() -> None:
    with get_connection() as connection:
        connection.executescript(
            """
            CREATE TABLE IF NOT EXISTS users (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                username TEXT NOT NULL UNIQUE,
                password_hash TEXT NOT NULL,
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS boards (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                user_id INTEGER NOT NULL REFERENCES users(id),
                name TEXT NOT NULL DEFAULT 'Main Board',
                created_at TEXT NOT NULL
            );

            CREATE TABLE IF NOT EXISTS columns (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                board_id INTEGER NOT NULL REFERENCES boards(id),
                external_id TEXT NOT NULL,
                title TEXT NOT NULL,
                position INTEGER NOT NULL
            );

            CREATE TABLE IF NOT EXISTS cards (
                id INTEGER PRIMARY KEY AUTOINCREMENT,
                board_id INTEGER NOT NULL REFERENCES boards(id),
                external_id TEXT NOT NULL,
                title TEXT NOT NULL,
                details TEXT NOT NULL,
                position INTEGER NOT NULL,
                column_id INTEGER NOT NULL REFERENCES columns(id)
            );

            CREATE TABLE IF NOT EXISTS sessions (
                token TEXT PRIMARY KEY,
                username TEXT NOT NULL,
                created_at TEXT NOT NULL
            );
            """
        )

        connection.execute(
            """
            INSERT INTO users (username, password_hash, created_at) VALUES (?, ?, ?)
            ON CONFLICT(username) DO UPDATE SET password_hash = excluded.password_hash
            """,
            ("user", "password", "2026-01-01T00:00:00Z"),
        )

        board_row = connection.execute(
            "SELECT id FROM boards WHERE user_id = (SELECT id FROM users WHERE username = ?)",
            ("user",),
        ).fetchone()

        if board_row is None:
            cursor = connection.execute(
                "INSERT INTO boards (user_id, name, created_at) VALUES (?, ?, ?)",
                (1, "Main Board", "2026-01-01T00:00:00Z"),
            )
            board_id = cursor.lastrowid
        else:
            board_id = board_row["id"]

        existing_column_count = connection.execute(
            "SELECT COUNT(*) FROM columns WHERE board_id = ?",
            (board_id,),
        ).fetchone()[0]
        existing_card_count = connection.execute(
            "SELECT COUNT(*) FROM cards WHERE board_id = ?",
            (board_id,),
        ).fetchone()[0]

        if existing_column_count == 0 and existing_card_count == 0:
            connection.executemany(
                "INSERT INTO columns (board_id, external_id, title, position) VALUES (?, ?, ?, ?)",
                [
                    (board_id, "col-backlog", "Backlog", 0),
                    (board_id, "col-discovery", "Discovery", 1),
                    (board_id, "col-progress", "In Progress", 2),
                    (board_id, "col-review", "Review", 3),
                    (board_id, "col-done", "Done", 4),
                ],
            )

            column_id_map = {
                row[0]: row[1]
                for row in connection.execute(
                    "SELECT external_id, id FROM columns WHERE board_id = ? ORDER BY position ASC, id ASC",
                    (board_id,),
                ).fetchall()
            }

            connection.executemany(
                "INSERT INTO cards (board_id, external_id, title, details, position, column_id) VALUES (?, ?, ?, ?, ?, ?)",
                [
                    (board_id, "card-1", "Align roadmap themes", "Draft quarterly themes with impact statements and metrics.", 0, column_id_map["col-backlog"]),
                    (board_id, "card-2", "Gather customer signals", "Review support tags, sales notes, and churn feedback.", 1, column_id_map["col-backlog"]),
                    (board_id, "card-3", "Prototype analytics view", "Sketch initial dashboard layout and key drill-downs.", 0, column_id_map["col-discovery"]),
                    (board_id, "card-4", "Refine status language", "Standardize column labels and tone across the board.", 0, column_id_map["col-progress"]),
                    (board_id, "card-5", "Design card layout", "Add hierarchy and spacing for scanning dense lists.", 1, column_id_map["col-progress"]),
                    (board_id, "card-6", "QA micro-interactions", "Verify hover, focus, and loading states.", 0, column_id_map["col-review"]),
                    (board_id, "card-7", "Ship marketing page", "Final copy approved and asset pack delivered.", 0, column_id_map["col-done"]),
                    (board_id, "card-8", "Close onboarding sprint", "Document release notes and share internally.", 1, column_id_map["col-done"]),
                ],
            )


def seed_default_board() -> None:
    init_db()


def verify_credentials(username: str, password: str) -> bool:
    ensure_db()
    with get_connection() as connection:
        row = connection.execute(
            "SELECT password_hash FROM users WHERE username = ?", (username,)
        ).fetchone()
        return row is not None and row["password_hash"] == password


def load_board(user_id):
    ensure_db()
    with get_connection() as connection:
        user = connection.execute("SELECT id FROM users WHERE username = ?", (str(user_id),)).fetchone()
        if user is None:
            user_id_value = int(user_id)
        else:
            user_id_value = user["id"]

        board = connection.execute(
            "SELECT id FROM boards WHERE user_id = ? ORDER BY id ASC LIMIT 1",
            (user_id_value,),
        ).fetchone()
        if board is None:
            raise ValueError("No board found for this user")

        columns = connection.execute(
            "SELECT id, external_id, title, position FROM columns WHERE board_id = ? ORDER BY position ASC, id ASC",
            (board["id"],),
        ).fetchall()
        cards = connection.execute(
            "SELECT id, external_id, title, details, position, column_id FROM cards WHERE board_id = ? ORDER BY position ASC, id ASC",
            (board["id"],),
        ).fetchall()

        cards_by_id = {
            row["external_id"]: {
                "id": row["external_id"],
                "title": row["title"],
                "details": row["details"],
            }
            for row in cards
        }

        column_payload = []
        for row in columns:
            column_payload.append(
                {
                    "id": row["external_id"],
                    "title": row["title"],
                    "cardIds": [
                        card_row["external_id"]
                        for card_row in cards
                        if card_row["column_id"] == row["id"]
                    ],
                }
            )

        return {"columns": column_payload, "cards": cards_by_id}


def save_board(user_id, payload):
    ensure_db()
    with get_connection() as connection:
        user = connection.execute("SELECT id FROM users WHERE username = ?", (str(user_id),)).fetchone()
        if user is None:
            user_id_value = int(user_id)
        else:
            user_id_value = user["id"]

        board = connection.execute(
            "SELECT id FROM boards WHERE user_id = ? ORDER BY id ASC LIMIT 1",
            (user_id_value,),
        ).fetchone()
        if board is None:
            raise ValueError("No board found for this user")

        board_id = board["id"]
        connection.execute("DELETE FROM cards WHERE board_id = ?", (board_id,))
        connection.execute("DELETE FROM columns WHERE board_id = ?", (board_id,))

        for index, column in enumerate(payload.get("columns", [])):
            column_cursor = connection.execute(
                "INSERT INTO columns (board_id, external_id, title, position) VALUES (?, ?, ?, ?)",
                (board_id, column["id"], column["title"], index),
            )
            column_id = column_cursor.lastrowid
            for card_index, card_id in enumerate(column.get("cardIds", [])):
                card_data = payload["cards"][card_id]
                connection.execute(
                    "INSERT INTO cards (board_id, external_id, title, details, position, column_id) VALUES (?, ?, ?, ?, ?, ?)",
                    (
                        board_id,
                        card_id,
                        card_data["title"],
                        card_data.get("details", ""),
                        card_index,
                        column_id,
                    ),
                )

        connection.commit()

        columns = connection.execute(
            "SELECT id, external_id, title, position FROM columns WHERE board_id = ? ORDER BY position ASC, id ASC",
            (board_id,),
        ).fetchall()
        cards = connection.execute(
            "SELECT id, external_id, title, details, position, column_id FROM cards WHERE board_id = ? ORDER BY position ASC, id ASC",
            (board_id,),
        ).fetchall()

        cards_by_id = {
            row["external_id"]: {
                "id": row["external_id"],
                "title": row["title"],
                "details": row["details"],
            }
            for row in cards
        }

        column_payload = []
        for row in columns:
            column_payload.append(
                {
                    "id": row["external_id"],
                    "title": row["title"],
                    "cardIds": [
                        card_row["external_id"]
                        for card_row in cards
                        if card_row["column_id"] == row["id"]
                    ],
                }
            )

        return {"columns": column_payload, "cards": cards_by_id}
