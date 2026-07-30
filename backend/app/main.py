from fastapi import FastAPI
from fastapi.middleware.cors import CORSMiddleware
from fastapi.responses import JSONResponse

from backend.app.database import ensure_db
from backend.app.routers import auth, board, chat, frontend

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


@app.on_event("startup")
def startup_event() -> None:
    ensure_db()


@app.get("/api/health")
def health() -> JSONResponse:
    return JSONResponse({"status": "ok", "service": "project-management-mvp"})


app.include_router(auth.router)
app.include_router(board.router)
app.include_router(chat.router)
# frontend.router owns the catch-all routes and must be included last so it
# doesn't shadow the more specific routes registered above.
app.include_router(frontend.router)
