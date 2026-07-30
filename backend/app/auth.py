import secrets
from datetime import datetime, timezone

from fastapi import HTTPException, Request, Response

from backend.app.database import ensure_db, get_connection

SESSION_COOKIE = "pm_session"


def create_session(username: str, response: Response) -> None:
    ensure_db()
    token = secrets.token_urlsafe(32)
    with get_connection() as connection:
        connection.execute(
            "INSERT INTO sessions (token, username, created_at) VALUES (?, ?, ?)",
            (token, username, datetime.now(timezone.utc).isoformat()),
        )
    response.set_cookie(
        key=SESSION_COOKIE,
        value=token,
        httponly=True,
        samesite="lax",
        secure=False,
        max_age=60 * 60 * 8,
    )


def clear_session(request: Request, response: Response) -> None:
    ensure_db()
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        with get_connection() as connection:
            connection.execute("DELETE FROM sessions WHERE token = ?", (token,))
    response.delete_cookie(SESSION_COOKIE)


def require_user(request: Request) -> str:
    ensure_db()
    token = request.cookies.get(SESSION_COOKIE, "")
    with get_connection() as connection:
        row = connection.execute(
            "SELECT username FROM sessions WHERE token = ?", (token,)
        ).fetchone()
    if row is None:
        raise HTTPException(status_code=401, detail="Authentication required")
    return row["username"]
