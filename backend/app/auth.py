import secrets

from fastapi import HTTPException, Request, Response

SESSION_COOKIE = "pm_session"
_sessions: dict[str, str] = {}


def create_session(username: str, response: Response) -> None:
    token = secrets.token_urlsafe(32)
    _sessions[token] = username
    response.set_cookie(
        key=SESSION_COOKIE,
        value=token,
        httponly=True,
        samesite="lax",
        secure=False,
        max_age=60 * 60 * 8,
    )


def clear_session(request: Request, response: Response) -> None:
    token = request.cookies.get(SESSION_COOKIE)
    if token:
        _sessions.pop(token, None)
    response.delete_cookie(SESSION_COOKIE)


def require_user(request: Request) -> str:
    username = _sessions.get(request.cookies.get(SESSION_COOKIE, ""))
    if not username:
        raise HTTPException(status_code=401, detail="Authentication required")
    return username
