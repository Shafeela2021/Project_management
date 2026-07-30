# Project architecture

## Overview

The Project Management MVP is a local, single-container web application. A static Next.js frontend provides sign-in, Kanban, and AI-chat interfaces. A FastAPI backend serves that frontend, owns session authentication and board APIs, calls the OpenAI API, and persists board state in SQLite.

```text
Browser
  |
  | GET / and /_next/*
  v
FastAPI (port 8000)
  |                         \
  | auth, board, and chat APIs \ serves frontend/out
  v                            v
SQLite database       OpenAI API       Static Next.js export
```

## Runtime components

| Component | Responsibility | Main location |
| --- | --- | --- |
| Next.js / React frontend | Sign-in UI, board display, card and column interactions, drag and drop | `frontend/src/` |
| FastAPI application | Serves the static frontend, manages sessions, initializes storage, and exposes JSON APIs | `backend/app/main.py` (composition root) + `backend/app/routers/` (auth, board, chat, frontend) |
| AI service | Sends board-aware structured requests to the OpenAI API | `backend/app/ai.py` |
| SQLite data layer | Creates schema, seeds the default board, loads and replaces board state | `backend/app/database.py` |
| Docker service | Builds and runs the backend on port 8000 | `Dockerfile`, `docker-compose.yml` |

## Frontend

The app-router entry point (`frontend/src/app/page.tsx`) renders `AuthGate`.

- `AuthGate` submits the MVP-only credentials `user` / `password` to the backend. The backend returns an HTTP-only session cookie.
- After sign-in, `KanbanBoard` loads the board from `GET /api/board`.
- Board interactions are optimistic: rename, add, delete, and drag operations update React state immediately, then save the whole board with `PUT /api/board/1`.
- If the initial board request fails, the frontend uses the built-in `initialData` as a fallback. Save failures are currently ignored.
- `@dnd-kit` implements drag-and-drop. `frontend/src/lib/kanban.ts` contains the board types, initial data, IDs, and card-move logic.
- `AiSidebar` sends a prompt to `POST /api/chat`, then replaces board state with the validated, persisted result returned by the API.

The Next.js configuration uses `output: "export"`, producing a static build in `frontend/out/`. FastAPI serves the generated files and falls back to `index.html` for client-side routes.

## Backend and API

FastAPI starts by calling `ensure_db()`, which creates the SQLite schema and default data if needed.

| Method | Route | Purpose |
| --- | --- | --- |
| `GET` | `/` | Return the static frontend entry page, or a build-not-ready page when no export exists |
| `GET` | `/api/health` | Return backend health status |
| `POST` | `/api/auth/login` | Validate the MVP credentials and create an HTTP-only session cookie |
| `POST` | `/api/auth/logout` | Clear the current session |
| `GET` | `/api/auth/me` | Return the signed-in user |
| `GET` | `/api/board` | Return the signed-in user's board |
| `PUT` | `/api/board` | Replace the signed-in user's columns and cards with the submitted board model |
| `POST` | `/api/chat` | Ask OpenAI to respond and optionally update the signed-in user's board |
| `GET` | `/{full_path}` | Serve a static frontend asset, otherwise return the frontend entry page |

All board and chat routes require a session cookie. Sessions are held in the backend process, which is appropriate for the local, single-container MVP but should be replaced by durable session storage for multi-instance deployment.

## Persistence model

The database file is `backend/project_management_mvp.db`. The schema is initialized automatically and consists of:

```text
users 1 --- * boards 1 --- * columns 1 --- * cards
                      \-------------------* cards (board_id)
```

- `users`: future multi-user support; the default `user` record is seeded.
- `boards`: one board is used per user in the MVP.
- `columns`: external frontend ID, title, and display position.
- `cards`: external frontend ID, title, details, position, and owning column.

The API representation deliberately matches `BoardData` in the frontend:

```json
{
  "columns": [{ "id": "col-backlog", "title": "Backlog", "cardIds": ["card-1"] }],
  "cards": { "card-1": { "id": "card-1", "title": "Example", "details": "..." } }
}
```

On every save, the backend deletes the board's cards and columns and recreates them from this payload. This is intentionally simple for the MVP, but means the endpoint expects a complete, valid board document rather than a partial update.

## Build and deployment

`docker-compose.yml` starts one service named `app`, loads environment variables from `.env`, and publishes container port 8000 as host port 8000. The Dockerfile first builds the static Next.js export, then installs backend dependencies with `uv`, copies the backend and generated frontend into the final image, and starts Uvicorn.

For local use, `scripts/start.sh` / `scripts/stop.sh` run Docker Compose on macOS and Linux; `scripts/start.ps1` / `scripts/stop.ps1` do the same on Windows.

## Testing

- Backend: pytest-style tests under `backend/tests/` cover health, static root behavior, database initialization, board reads, and board persistence.
- Frontend unit tests: Vitest and React Testing Library cover board logic and components.
- Frontend browser tests: Playwright starts Next.js on port 3000 and tests the standalone frontend experience.

## AI integration

The backend uses `OPENAI_API_KEY` from `.env` and sends requests to the OpenAI API using `gpt-5.6-terra`. It asks for a JSON response containing a user-facing message and the complete updated board. The returned board is validated before it is saved; invalid AI responses are rejected without changing stored board data.
