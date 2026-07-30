from fastapi.testclient import TestClient

from backend.app.main import app


client = TestClient(app)


def test_board_requires_authentication() -> None:
    anonymous_client = TestClient(app)
    assert anonymous_client.get("/api/board").status_code == 401


def test_login_and_logout_flow() -> None:
    assert client.post("/api/auth/login", json={"username": "user", "password": "wrong"}).status_code == 401

    response = client.post("/api/auth/login", json={"username": "user", "password": "password"})
    assert response.status_code == 200
    assert client.get("/api/auth/me").json() == {"username": "user"}

    assert client.post("/api/auth/logout").status_code == 204
    assert client.get("/api/auth/me").status_code == 401


def test_chat_persists_valid_ai_board(monkeypatch) -> None:
    client.post("/api/auth/login", json={"username": "user", "password": "password"})

    async def fake_ai(message, board):
        board["cards"]["card-1"]["title"] = "AI updated"
        return {"response": "Updated the card.", "board": board}

    monkeypatch.setattr("backend.app.routers.chat.apply_ai_request", fake_ai)
    response = client.post("/api/chat", json={"message": "Rename the first card"})

    assert response.status_code == 200
    assert response.json()["response"] == "Updated the card."
    assert client.get("/api/board").json()["cards"]["card-1"]["title"] == "AI updated"
