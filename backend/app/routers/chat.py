from typing import Annotated

from fastapi import APIRouter, Depends
from fastapi.responses import JSONResponse

from backend.app.ai import apply_ai_request
from backend.app.auth import require_user
from backend.app.database import load_board, save_board
from backend.app.schemas import ChatRequest

router = APIRouter(prefix="/api/chat", tags=["chat"])


@router.post("")
async def chat(request: ChatRequest, username: Annotated[str, Depends(require_user)]) -> JSONResponse:
    board = load_board(username)
    result = await apply_ai_request(request.message, board)
    return JSONResponse({"response": result["response"], "board": save_board(username, result["board"])})
