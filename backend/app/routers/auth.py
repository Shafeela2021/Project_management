from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException, Request, Response

from backend.app.auth import clear_session, create_session, require_user
from backend.app.database import verify_credentials
from backend.app.schemas import LoginRequest

router = APIRouter(prefix="/api/auth", tags=["auth"])


@router.post("/login")
def login(credentials: LoginRequest, response: Response) -> dict[str, str]:
    if not verify_credentials(credentials.username, credentials.password):
        raise HTTPException(status_code=401, detail="Invalid username or password")
    create_session(credentials.username, response)
    return {"username": credentials.username}


@router.post("/logout")
def logout(request: Request, response: Response) -> Response:
    clear_session(request, response)
    response.status_code = 204
    return response


@router.get("/me")
def current_user(username: Annotated[str, Depends(require_user)]) -> dict[str, str]:
    return {"username": username}
