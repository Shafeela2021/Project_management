from typing import Annotated

from fastapi import APIRouter, Depends, HTTPException
from fastapi.responses import JSONResponse

from backend.app.ai import validate_board
from backend.app.auth import require_user
from backend.app.database import load_board, save_board

router = APIRouter(prefix="/api/board", tags=["board"])


@router.get("")
def get_board(username: Annotated[str, Depends(require_user)]) -> JSONResponse:
    try:
        return JSONResponse(load_board(username))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@router.put("")
def update_board(username: Annotated[str, Depends(require_user)], payload: dict) -> JSONResponse:
    try:
        return JSONResponse(save_board(username, validate_board(payload)))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc
