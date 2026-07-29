from pathlib import Path

from typing import Annotated

from fastapi import Depends, FastAPI, HTTPException, Request, Response
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse
from pydantic import BaseModel, Field

from backend.app.ai import apply_ai_request, validate_board
from backend.app.auth import clear_session, create_session, require_user
from backend.app.database import ensure_db, init_db, load_board, save_board

app = FastAPI(title="Project Management MVP Backend")
app.add_middleware(
    CORSMiddleware,
    allow_origins=[
        "http://localhost:3000",
        "http://127.0.0.1:3000",
        "http://localhost:8000",
        "http://127.0.0.1:8000",
    ],
    allow_credentials=True,
    allow_methods=["*"],
    allow_headers=["*"],
)


class LoginRequest(BaseModel):
    username: str
    password: str


class ChatRequest(BaseModel):
    message: str = Field(min_length=1, max_length=4000)


REPO_ROOT = Path(__file__).resolve().parents[2]
FRONTEND_BUILD_DIR = REPO_ROOT / "frontend" / "out"


@app.on_event("startup")
def startup_event() -> None:
    ensure_db()


def _load_frontend_index() -> str:
    index_path = FRONTEND_BUILD_DIR / "index.html"
    if not index_path.exists():
        return """
        <html>
            <head>
                <title>Project Management MVP</title>
                <style>
                    body { font-family: Arial, sans-serif; margin: 2rem; }
                </style>
            </head>
            <body>
                <h1>Frontend build not ready yet</h1>
                <p>Run the frontend build to generate the static app.</p>
            </body>
        </html>
        """
    return index_path.read_text(encoding="utf-8")


@app.get("/", response_class=HTMLResponse)
def read_root() -> str:
    return _load_frontend_index()


@app.get("/api/health")
def health() -> JSONResponse:
    return JSONResponse({"status": "ok", "service": "project-management-mvp"})


@app.post("/api/auth/login")
def login(credentials: LoginRequest, response: Response) -> dict[str, str]:
    if credentials.username != "user" or credentials.password != "password":
        raise HTTPException(status_code=401, detail="Invalid username or password")
    create_session(credentials.username, response)
    return {"username": credentials.username}


@app.post("/api/auth/logout")
def logout(request: Request, response: Response) -> Response:
    clear_session(request, response)
    response.status_code = 204
    return response


@app.get("/api/auth/me")
def current_user(username: Annotated[str, Depends(require_user)]) -> dict[str, str]:
    return {"username": username}


@app.get("/api/board")
def get_board(username: Annotated[str, Depends(require_user)]) -> JSONResponse:
    try:
        return JSONResponse(load_board(username))
    except ValueError as exc:
        raise HTTPException(status_code=404, detail=str(exc)) from exc


@app.put("/api/board")
def update_board(username: Annotated[str, Depends(require_user)], payload: dict) -> JSONResponse:
    try:
        return JSONResponse(save_board(username, validate_board(payload)))
    except ValueError as exc:
        raise HTTPException(status_code=422, detail=str(exc)) from exc


@app.post("/api/chat")
async def chat(request: ChatRequest, username: Annotated[str, Depends(require_user)]) -> JSONResponse:
    board = load_board(username)
    result = await apply_ai_request(request.message, board)
    return JSONResponse({"response": result["response"], "board": save_board(username, result["board"])})


@app.get("/{full_path:path}")
def serve_frontend(full_path: str):
    candidate_path = FRONTEND_BUILD_DIR / full_path
    if candidate_path.is_file():
        return FileResponse(candidate_path)
    return HTMLResponse(_load_frontend_index())
