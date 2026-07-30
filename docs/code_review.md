# Code Review — Project Management MVP

Reviewed: full repository (`backend/`, `frontend/src/`, `frontend/tests/`, Docker/scripts, `docs/`). Every finding below was verified by reading the actual source and, where noted, by running the test suites — nothing here is copied from assumption.

## Executive summary

The app is a working MVP that matches its stated scope in `AGENTS.md`: one hardcoded user, one board, local Docker deployment, single-turn AI chat. All 21 automated tests pass (9 backend, 9 frontend unit, 3 e2e). The two things most worth fixing before this goes anywhere beyond a local demo are **the SQLite database file being committed to git** and **sessions/passwords having no real security behind them**. Everything else is minor or an accepted MVP trade-off already documented in `docs/architecture.md`.

**Update**: findings #1–#6 (all Critical and Medium items) have been fixed and re-verified against the full test suite. See the "Fixed" notes inline below. #7 turned out not to require a change — see its note. Findings #8–#11 (Low/informational) are unchanged and left as-is by design.

---

## Critical

### 1. The SQLite database file is committed to git
**File**: `backend/project_management_mvp.db` (tracked — confirmed via `git ls-files`)

- `.gitignore` ignores Django's default `db.sqlite3` but not this project's actual filename, so the binary db file was committed.
- There's no `.dockerignore`, so `COPY backend/ ./backend/` in the `Dockerfile` (line 20) bakes whatever database state exists in the build context directly into the image — not `ensure_db()`'s intended "seed on first empty run" behavior.
- This is not theoretical: running the backend test suite during this review changed the file, and `git status` immediately showed `modified: backend/project_management_mvp.db`. Every local test run or app usage now produces a diff on a binary file.

**Fix**: add `backend/project_management_mvp.db` (or `*.db`) to `.gitignore`, `git rm --cached` it, and add a `.dockerignore` excluding it so the image always starts from `ensure_db()`'s seed logic rather than a stale snapshot.

**Fixed**: `*.db` added to `.gitignore`, the tracked db file was untracked with `git rm --cached` (kept locally), and a `.dockerignore` was added (also excludes `.git`, `.venv`, `node_modules`, `.next`, `out`, `.env`, etc. so the Docker build context matches what's actually needed).

### 2. Login is a hardcoded literal check; the `users` table's `password_hash` is dead data
**Files**: `backend/app/main.py:79-80`, `backend/app/database.py:57-60`

```python
# main.py
if credentials.username != "user" or credentials.password != "password":
```
```python
# database.py — seeds a users row, but nothing ever reads password_hash back
("user", "demo-password", "2026-01-01T00:00:00Z"),
```
`password_hash` is written once at seed time and never queried anywhere in the codebase (verified with `grep -rn password backend/app/`). The `users` table exists but plays no role in authentication — the login check is two string literals in `main.py`. Acceptable for the MVP's explicitly hardcoded-credentials scope, but the table gives a false impression that credentials are data-driven. If this is ever extended to a second user, this is the first thing that will silently not work.

**Fix**: either verify against `password_hash` (even unhashed, for MVP parity) or remove the unused column/comment that it's a placeholder for future multi-user work.

**Fixed**: added `verify_credentials()` in `database.py`, which looks up the `users` row and compares `password_hash`. `main.py`'s login handler now calls it instead of comparing literals. The seed value was changed from `"demo-password"` to `"password"` so the accepted credential is unchanged (`user`/`password`), and the seed insert now upserts (`ON CONFLICT(username) DO UPDATE`) so it self-heals against any pre-existing local db with the old placeholder value.

### 3. Sessions are in-memory and wiped on every restart
**File**: `backend/app/auth.py:6`

```python
_sessions: dict[str, str] = {}
```
Combined with `docker-compose.yml`'s `restart: unless-stopped`, any crash or restart silently logs out every signed-in user with no persisted state. Fine for a local demo session, worth knowing before this runs unattended for any length of time.

**Fix**: persist sessions in the existing SQLite db (a `sessions` table) or accept this as an explicit MVP limitation in `docs/architecture.md` (it's already called out there, so this may be intentional — flagging in case it isn't).

**Fixed**: added a `sessions` table (`token`, `username`, `created_at`) to the schema. `auth.py`'s `create_session`/`clear_session`/`require_user` now read and write that table instead of an in-process dict, so sessions survive a backend restart.

---

## Medium

### 4. Column rename fires a full board rewrite on every keystroke, with no request ordering
**Files**: `frontend/src/components/KanbanColumn.tsx:42-44`, `frontend/src/components/KanbanBoard.tsx:89-100`

```tsx
<input
  value={column.title}
  onChange={(event) => onRename(column.id, event.target.value)}
```
Every character typed while renaming a column calls `handleRenameColumn` → `persistBoard`, which sends a full `PUT /api/board` (the entire board is replaced server-side per `database.py:save_board`, deleting and reinserting all columns/cards). Typing a 15-character title fires 15 full-board PUTs, with no debounce and no request cancellation/sequencing. Because `save_board` does a full delete-then-insert per request, if two of those requests resolve out of order, the one that finishes last wins in full — a keystroke could be silently reverted by a slightly-earlier request that happened to respond later.

**Fix**: debounce the rename persist call (e.g., 300-500ms after the user stops typing), or persist rename on blur instead of on every change.

**Fixed**: `KanbanBoard.tsx` now debounces the rename persist call (400ms after the last keystroke, via a `setTimeout` ref that's cleared on each new keystroke and on unmount). Local input state still updates immediately on every keystroke — only the network write is debounced. Add/delete/drag actions are unaffected (they were already discrete, one-shot writes).

### 5. Failed board saves are silently swallowed
**File**: `frontend/src/components/KanbanBoard.tsx:54-65`

```tsx
} catch {
  // Ignore persistence errors in the MVP flow.
}
```
If `PUT /api/board` fails (network blip, backend down, 422 validation error), the UI shows no indication — the user believes their edit is saved when it may be lost on refresh. This is a known, documented trade-off (`docs/architecture.md` calls it out explicitly), so it's not a surprise, just flagging it as the most user-visible gap if this MVP is demoed live.

**Fix (if in scope)**: a lightweight toast/banner on save failure would close this without much added complexity.

**Fixed**: `persistBoard` now checks `response.ok` and sets a `saveError` state on failure, which renders a dismissible-by-next-success red banner ("Some changes could not be saved...") above the board header. No retry logic was added — that would be over-engineering for the MVP's stated scope.

### 6. No `/api/*` 404 — unmatched API paths silently return the frontend's HTML shell
**File**: `backend/app/main.py:120-125`

```python
@app.get("/{full_path:path}")
def serve_frontend(full_path: str):
    ...
    return HTMLResponse(_load_frontend_index())
```
This catch-all is what makes client-side routing work for the static export, which is correct. But it also means a typo'd or removed API path (e.g. `/api/boad`) returns `200 OK` with an HTML body instead of a `404`. Any frontend code calling `response.json()` on that would throw a `SyntaxError` that gets caught by the same blanket `catch` blocks noted in #5, turning a clear bug into a vague "couldn't reach the assistant" message.

**Fix**: add an explicit `@app.api_route("/api/{full_path:path}")` 404 handler before the catch-all, so backend/frontend contract mismatches fail loudly instead of silently.

**Fixed**: added `api_not_found` — an `@app.api_route("/api/{full_path:path}", methods=[...])` handler registered before the static-file catch-all — returning a proper `404 {"detail": "Not Found"}` JSON response for any unmatched `/api/*` path. Manually verified: `GET /api/does-not-exist` now returns 404 JSON, and non-API routes still correctly fall through to the SPA HTML shell.

### 7. `apply_ai_request` mutates the caller's board dict in place
**File**: `backend/app/ai.py` (`validate_board` returns the same object it was given; `main.py:114-117` passes `load_board(username)`'s return value straight through)

Not a live bug today since nothing else holds a reference to that dict afterward, but it's a sharp edge: `chat()` loads a board, hands it to `apply_ai_request`, and the AI-modified version is the same object — there's no defensive copy anywhere in the chain. If any future code caches or reuses `load_board()`'s result, an AI response could retroactively "change" data the caller thought was untouched.

**Fix**: low priority given current call sites, but worth a `copy.deepcopy` at the `validate_board` boundary if this function gets more callers.

**Re-checked, no change made**: traced the actual call graph — `apply_ai_request`'s returned board comes from `json.loads(content)` (the OpenAI response body), a completely separate object from the `board` argument passed in for context. `validate_board` doesn't mutate its input either, only reads it. There is no live mutation path today, so a defensive copy here would be guarding against a scenario that can't currently happen. Left as a note for if this function gains more callers, not as a code change.

---

## Low / informational

### 8. `next.config.ts` deprecation risk aside, dead SSR fallback in `lib/api.ts`
**File**: `frontend/src/lib/api.ts:1-3`
```ts
const API_BASE_URL =
  process.env.NEXT_PUBLIC_API_BASE_URL ??
  (typeof window !== "undefined" ? "" : "http://localhost:8000");
```
The `window === undefined` branch only matters for server-side data fetching. This app has none — every component that calls `apiUrl()` is a `"use client"` component fetching inside `useEffect`, which never executes during the static export (`output: "export"` in `next.config.ts`) or on a server. This branch is effectively unreachable dead code, not a bug — worth knowing so it isn't "fixed" by someone assuming it's broken in Docker (it isn't: in the browser, `window` is always defined, so `API_BASE_URL` correctly resolves to `""`, i.e. same-origin, which is exactly right for the single-process Docker deployment).

### 9. `@app.on_event("startup")` is deprecated
**File**: `backend/app/main.py:42-44`

Confirmed via the pytest run — FastAPI/Starlette emit a `DeprecationWarning` recommending lifespan handlers. Purely cosmetic today; will eventually be removed upstream.

### 10. `docker-compose.yml` has no volume for the database
**File**: `docker-compose.yml`

There's no bind mount or named volume for `backend/project_management_mvp.db`, so a container rebuild (`docker compose up --build`) resets the database to whatever was baked into the image at build time (see finding #1). If persistence across rebuilds is desired, this needs a volume; if not, it should at least be a deliberate, documented choice rather than an accident of the current Dockerfile.

### 11. Fixed CORS allowlist is broader than the deployed topology needs
**File**: `backend/app/main.py:15-26`

The allowlist includes both `:3000` and `:8000` origins permanently, even though in the actual Docker deployment the frontend is served from the same origin as the API (no cross-origin requests occur there at all — CORS only matters for local dev where frontend runs on `:3000` against backend on `:8000`). Harmless as-is (it's a small fixed list, not a wildcard), just wider than strictly needed for production.

---

## Things that are fine (and worth not "fixing")

- **Dockerfile layer ordering is already correct**: `requirements.txt` is copied and installed before the rest of `backend/` is copied (`Dockerfile:17-20`), so dependency installs are properly cached across rebuilds.
- **CORS is a fixed allowlist, not a wildcard** — `allow_credentials=True` is paired with explicit origins, not `["*"]`, so this isn't the credential/wildcard misconfiguration that pattern usually implies.
- **Session persistence across page refresh already works**: `AuthGate.tsx:14-18` checks `GET /api/auth/me` on mount and shows a loading state before deciding whether to show the login form or the board — a refresh doesn't bounce a signed-in user back to the login screen.
- **AI board updates are validated before persisting, not trusted blindly**: `ai.py:validate_board` enforces that every card appears in exactly one column and rejects malformed output with a 502 before anything touches the database.
- **Board schema is a single source of truth in intent**: `frontend/src/lib/kanban.ts`'s `BoardData` shape, `backend/app/ai.py`'s `validate_board`, and `docs/database-schema.json` all agree on `{columns: [{id, title, cardIds}], cards: {id: {id, title, details}}}`.

---

## Test coverage

All suites pass, both before and after the fixes described above (re-run in full after every change).

| Suite | Count | Result |
|---|---|---|
| Backend (`pytest backend/tests/`) | 9 | pass |
| Frontend unit (`npm run test:unit`) | 9 | pass |
| Frontend e2e (`npm run test:e2e`) | 3 | pass |

Gaps (unchanged by the fixes above — none of them added new test coverage, only fixed the underlying issues):
- No test exercises the real OpenAI call path (`ai.py:apply_ai_request` is monkeypatched in `test_auth_and_chat.py`) — there's no test for a malformed/invalid AI JSON response being rejected, only the happy path.
- No test covers concurrent `PUT /api/board` requests.
- No automated test covers the new `/api/*` 404 handler (it was manually verified with a `TestClient` request during this fix; not added to `backend/tests/`).

## Status

Findings #1–#6 (Critical + Medium) are fixed and verified against the full test suite. #7 required no change (see its note above). #8–#11 (Low/informational) are intentionally left as-is.
