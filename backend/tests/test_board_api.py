import sqlite3

from fastapi.testclient import TestClient

from backend.app import database
from backend.app.database import init_db
from backend.app.main import app


client = TestClient(app)


def login() -> None:
    response = client.post("/api/auth/login", json={"username": "user", "password": "password"})
    assert response.status_code == 200


def test_get_board_returns_default_board_payload() -> None:
    login()
    response = client.get("/api/board")

    assert response.status_code == 200
    assert response.json()["columns"][0]["title"] == "Backlog"
    assert "card-1" in response.json()["cards"]


def test_put_board_persists_changes() -> None:
    login()
    payload = {
        "columns": [
            {"id": "col-backlog", "title": "Backlog", "cardIds": ["card-1"]},
            {"id": "col-discovery", "title": "Discovery", "cardIds": []},
        ],
        "cards": {
            "card-1": {"id": "card-1", "title": "Updated card", "details": "Updated details"}
        },
    }

    response = client.put("/api/board", json=payload)
    assert response.status_code == 200

    read_back = client.get("/api/board")
    assert read_back.status_code == 200
    assert read_back.json()["cards"]["card-1"]["title"] == "Updated card"


def test_init_db_seeds_empty_board_only() -> None:
    init_db()

    with sqlite3.connect(database.DB_PATH) as connection:
        board_id = connection.execute(
            "SELECT id FROM boards WHERE user_id = (SELECT id FROM users WHERE username = ?)",
            ("user",),
        ).fetchone()[0]
        connection.execute("DELETE FROM cards WHERE board_id = ?", (board_id,))
        connection.execute("DELETE FROM columns WHERE board_id = ?", (board_id,))
        connection.commit()

    init_db()

    with sqlite3.connect(database.DB_PATH) as connection:
        columns = connection.execute(
            "SELECT external_id FROM columns WHERE board_id = ? ORDER BY position",
            (board_id,),
        ).fetchall()
        cards = connection.execute(
            "SELECT external_id FROM cards WHERE board_id = ? ORDER BY position",
            (board_id,),
        ).fetchall()

    assert [column[0] for column in columns] == [
        "col-backlog",
        "col-discovery",
        "col-progress",
        "col-review",
        "col-done",
    ]
    assert len(cards) == 8


def test_init_db_preserves_existing_board_state() -> None:
    login()
    init_db()

    payload = {
        "columns": [
            {"id": "col-backlog", "title": "Backlog", "cardIds": ["card-1"]},
            {"id": "col-discovery", "title": "Discovery", "cardIds": []},
        ],
        "cards": {
            "card-1": {"id": "card-1", "title": "Custom card", "details": "Saved state"},
        },
    }
    response = client.put("/api/board", json=payload)
    assert response.status_code == 200

    init_db()

    read_back = client.get("/api/board")
    assert read_back.status_code == 200
    assert read_back.json()["cards"]["card-1"]["title"] == "Custom card"
