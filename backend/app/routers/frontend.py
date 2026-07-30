from pathlib import Path

from fastapi import APIRouter
from fastapi.responses import FileResponse, HTMLResponse, JSONResponse

REPO_ROOT = Path(__file__).resolve().parents[3]
FRONTEND_BUILD_DIR = REPO_ROOT / "frontend" / "out"

router = APIRouter()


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


@router.get("/", response_class=HTMLResponse)
def read_root() -> str:
    return _load_frontend_index()


@router.api_route("/api/{full_path:path}", methods=["GET", "POST", "PUT", "DELETE", "PATCH"])
def api_not_found(full_path: str) -> JSONResponse:
    return JSONResponse({"detail": "Not Found"}, status_code=404)


@router.get("/{full_path:path}")
def serve_frontend(full_path: str):
    candidate_path = FRONTEND_BUILD_DIR / full_path
    if candidate_path.is_file():
        return FileResponse(candidate_path)
    return HTMLResponse(_load_frontend_index())
