# CLAUDE.md

This file provides guidance to Claude Code (claude.ai/code) when working with code in this repository.

## Project

A Project Management MVP: a Kanban board app with hardcoded single-user sign-in (`user`/`password`) and an AI chat sidebar that can create/edit/move cards. NextJS frontend, FastAPI backend, SQLite storage, packaged as one Docker container. See `AGENTS.md` for full business requirements and `docs/architecture.md` for the authoritative architecture writeup (keep both in sync with reality — they may drift from the code).

## Commands

### Backend (run from repo root, not `backend/`)
```bash
source .venv/bin/activate
pytest backend/tests/                 # all backend tests
pytest backend/tests/test_app.py -v   # single file
pytest backend/tests/test_app.py::test_name  # single test
uvicorn backend.app.main:app --reload --port 8000  # run backend directly (no Docker)
```
Backend code imports as `backend.app.*`, and tests do too — this only works when the working directory (or `PYTHONPATH`) is the repo root. There is no pytest.ini/pyproject.toml; pytest is invoked from root as shown above.

### Frontend (run from `frontend/`)
```bash
npm run dev          # dev server on :3000
npm run build         # static export to frontend/out (output: "export")
npm run lint
npm run test:unit     # Vitest + React Testing Library
npm run test:e2e      # Playwright (auto-starts dev server on :3000)
npm test              # alias for test:unit
```
Run a single Vitest test with `npx vitest run path/to/file.test.tsx`. If the frontend runs standalone against a separately-running backend, set `NEXT_PUBLIC_API_BASE_URL` (see `frontend/src/lib/api.ts`).

### Full stack (Docker)
```bash
scripts/start.sh   # (start.ps1 on Windows) docker compose up --build, serves everything on :8000
scripts/stop.sh
```
The Dockerfile builds the frontend static export first, then copies it into the Python image alongside `backend/`; Uvicorn serves both the API and the static files from one process on port 8000.

## Architecture

Single FastAPI process serves the built Next.js static export **and** the JSON API from the same port (8000). There is no separate frontend server in production — `routers/frontend.py`'s catch-all route (`GET /{full_path:path}`) serves files from `frontend/out/`, falling back to `index.html` for client-side routes (SPA-style fallback). In dev, frontend (`:3000`) and backend (`:8000`) run separately, hence the CORS allowlist in `main.py` and `NEXT_PUBLIC_API_BASE_URL`.

Backend modules (`backend/app/`):
- `main.py` — thin composition root: creates the `FastAPI` app, adds CORS middleware, registers the startup hook (`ensure_db()`), defines `/api/health`, and includes the routers below. `routers/frontend.py` is included last since it owns the catch-all routes.
- `routers/auth.py`, `routers/board.py`, `routers/chat.py` — one `APIRouter` per domain (`/api/auth/*`, `/api/board`, `/api/chat`); each wires request/response handling to the modules below, with no business logic of its own.
- `routers/frontend.py` — static file serving, the SPA `index.html` fallback, and a `/api/{full_path}` catch-all that returns a proper 404 JSON for unmatched API paths (registered before the SPA fallback so real 404s don't get swallowed by the HTML shell).
- `schemas.py` — shared Pydantic request models (`LoginRequest`, `ChatRequest`) used by the routers.
- `auth.py` — session logic (distinct from `routers/auth.py`, which only defines the HTTP endpoints). Sessions are persisted in the `sessions` table in SQLite (not in-memory), keyed by an opaque token in the HTTP-only `pm_session` cookie, so they survive a backend restart.
- `database.py` — raw `sqlite3` (no ORM). `ensure_db()`/`init_db()` create schema and seed a default user/board/columns/cards on first run if missing (upserting the seeded credential so a stale local db self-heals). `load_board`/`save_board` convert between the relational schema and the frontend's board JSON shape. `verify_credentials()` checks a login against the `users.password_hash` column — this is the single source of truth for the hardcoded MVP login, not a literal comparison in a route handler.
- `ai.py` — calls the OpenAI chat completions API directly via `httpx` (model `gpt-5.6-terra`, set in `MODEL`). Requests JSON-mode output with exactly `{response, board}`; `validate_board()` enforces structural invariants (every card belongs to exactly one column, no duplicates) before the board is ever persisted — invalid AI output is rejected outright, never partially applied.

**Board persistence is full-replace, not incremental.** `save_board()` deletes all of a board's columns/cards and reinserts them from the submitted payload every time (`PUT /api/board`, and after every AI chat turn). Any change here — frontend or AI — must submit the complete, valid board document, matching the shape:
```json
{"columns": [{"id": "col-x", "title": "...", "cardIds": ["card-1"]}], "cards": {"card-1": {"id": "card-1", "title": "...", "details": "..."}}}
```
This exact shape is shared verbatim between `frontend/src/lib/kanban.ts` (`BoardData` type) and the backend — changing one side requires changing the other, plus `validate_board()` in `ai.py`.

Frontend (`frontend/src/`):
- `app/page.tsx` renders `AuthGate`, which gates everything behind the hardcoded login and holds the session state.
- `components/KanbanBoard.tsx` owns board state; loads via `GET /api/board`, saves via `PUT /api/board` on every rename/add/delete/drag — optimistic updates first, then persist. Rename persistence is debounced (400ms after the last keystroke) rather than firing on every keystroke; a failed save surfaces a visible banner instead of failing silently.
- `components/AiSidebar.tsx` posts to `POST /api/chat` and replaces board state with whatever the backend returns (the persisted, validated result) — it does not trust/apply anything client-side.
- `lib/kanban.ts` is the single source of truth for the `BoardData` shape, initial/fallback data, and drag-and-move logic; `@dnd-kit` drives the drag-and-drop interactions.
- If the initial `GET /api/board` fails, the UI falls back to the built-in `initialData` in `kanban.ts` rather than erroring.

## Coding standards (from AGENTS.md)

- Keep it simple — never over-engineer, no unnecessary defensive programming, no extra features beyond MVP scope.
- Use idiomatic, current-version approaches for whatever library is in play.
- No emojis, anywhere.
- When debugging, find root cause before attempting a fix — don't guess-and-check.
- MVP scope constraints to respect unless a task explicitly changes them: one hardcoded user/board, local-only Docker deployment, single-turn AI chat.
