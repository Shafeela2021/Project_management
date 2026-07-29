# Project plan for the Project Management MVP

This document is the working implementation plan for the MVP. It is intentionally detailed so the agent can execute it in a predictable order. The plan should be reviewed and approved by the user before implementation begins.

## Part 1: Plan and approval

### Goals
- Turn this high-level roadmap into an execution-ready plan.
- Create a frontend-specific agent guide that explains the current code layout and testing approach.
- Confirm the plan with the user before any implementation work begins.

### Checklist
- [ ] Review the existing frontend demo structure in frontend/ and confirm the current capabilities.
- [ ] Review the existing test setup in frontend/ and note the current unit and browser test coverage.
- [ ] Expand this document so each later part has a clear checklist, test plan, and success criteria.
- [ ] Create frontend/AGENTS.md with an overview of the current frontend code, component responsibilities, data flow, and test commands.
- [ ] Present the final plan to the user for approval before moving to implementation.

### Tests
- No code changes yet; this stage is documentation and review only.
- Validation is the review of the plan content and the presence of the frontend agent guide.

### Success criteria
- The plan clearly covers Parts 2 through 10.
- The frontend agent guide accurately describes the current codebase and how to work with it.
- The user has a clear approval checkpoint before implementation starts.

## Part 2: Scaffolding

### Goals
- Establish the local development environment for the full-stack MVP.
- Provide a working backend and containerized startup path.

### Checklist
- [ ] Create the Docker setup for the app, including a container build path and a local run path.
- [ ] Create the FastAPI backend structure in backend/ with a simple health endpoint and a basic example endpoint.
- [ ] Add start and stop scripts in scripts/ for macOS, Windows, and Linux.
- [ ] Confirm that the app can serve a simple hello-world page locally and that the backend responds to an API request.
- [ ] Keep the scaffold intentionally minimal and avoid adding extra features at this stage.

### Tests
- [ ] Start the app locally and verify the root page loads.
- [ ] Verify the backend health or hello endpoint responds successfully.
- [ ] Verify the startup and shutdown scripts do not fail in a clean environment.

### Success criteria
- The app can be started locally with one command.
- The app serves a simple response successfully.
- The backend is reachable and responds as expected.

## Part 3: Frontend integration

### Goals
- Serve the existing Kanban demo from the app root.
- Make the frontend build and run correctly within the full-stack setup.

### Checklist
- [ ] Ensure the Next.js frontend can be built for production and served by the backend.
- [ ] Wire the frontend so the Kanban board is displayed at /.
- [ ] Preserve the current demo interactions such as column rename, card add, card delete, and drag-and-drop.
- [ ] Add or update unit tests for the frontend logic and component interactions.
- [ ] Add or update browser-level tests for the main board experience.

### Tests
- [ ] Run frontend unit tests.
- [ ] Run frontend browser tests.
- [ ] Verify the app renders the Kanban board at the intended route.

### Success criteria
- The frontend builds successfully.
- The Kanban demo is visible at the app root.
- Existing board behavior remains intact and is covered by tests.

## Part 4: Fake sign-in experience

### Goals
- Add a minimal authentication experience for the MVP.
- Protect the Kanban board behind a simple login flow.

### Checklist
- [ ] Add a login screen that requires the dummy credentials user and password.
- [ ] Show the Kanban board only after successful authentication.
- [ ] Add a logout flow that returns the user to the login view.
- [ ] Keep the login experience simple and hard-coded for the MVP.
- [ ] Add tests for successful login, failed login, and logout.

### Tests
- [ ] Verify that unauthenticated users cannot see the board.
- [ ] Verify that valid credentials allow access.
- [ ] Verify that invalid credentials show an error state.
- [ ] Verify that logout returns the user to the login screen.

### Success criteria
- The MVP has a simple sign-in gate.
- The board is inaccessible without authentication.
- The experience is covered by automated tests.

## Part 5: Database modeling

### Goals
- Define a simple persistence model for the Kanban board.
- Prepare a schema that can support future multi-user needs.

### Checklist
- [ ] Define a minimal database schema for users, boards, columns, and cards.
- [ ] Save the proposed schema as JSON in docs/.
- [ ] Document the storage approach and explain how it will support the MVP and future growth.
- [ ] Present the schema proposal to the user for approval before implementation.

### Tests
- [ ] Validate that the proposed schema is consistent with the current board model.
- [ ] Verify the schema is easy to implement in SQLite for the MVP.

### Success criteria
- The schema is documented clearly.
- The user has reviewed and approved the storage approach before backend implementation begins.

## Part 6: Backend API implementation

### Goals
- Add backend routes to read and modify Kanban data for a signed-in user.
- Make the database create itself automatically when needed.

### Checklist
- [ ] Implement database initialization and table creation on first run.
- [ ] Add API endpoints to load the current board for a user.
- [ ] Add API endpoints to update the board and persist changes.
- [ ] Keep the endpoints focused on the MVP use case and avoid unnecessary complexity.
- [ ] Add backend unit tests for the core read and write flows.

### Tests
- [ ] Verify the database is created automatically.
- [ ] Verify reading a board returns the expected data.
- [ ] Verify updating a board persists changes.
- [ ] Verify invalid or missing data is handled safely.

### Success criteria
- The backend can create and use a local database without manual setup.
- Board state can be persisted and retrieved.
- Backend tests pass reliably.

## Part 7: Frontend and backend integration

### Goals
- Connect the frontend to the backend so board changes are persistent.

### Checklist
- [ ] Replace or complement the local board state with API-backed data loading.
- [ ] Send board updates to the backend when the user changes the board.
- [ ] Handle loading, error, and save states in the UI without overbuilding them.
- [ ] Preserve the existing UX while making the data persistent.
- [ ] Add tests covering the main persistence flow.

### Tests
- [ ] Verify the board loads from the backend.
- [ ] Verify edits are sent to the backend.
- [ ] Verify the UI responds correctly when the backend returns an error.

### Success criteria
- The frontend uses the real backend for board data.
- Board changes persist across reloads.
- The experience remains stable and testable.

## Part 8: AI connectivity

### Goals
- Add a simple OpenAI API connection for the MVP.

### Checklist
- [ ] Configure the backend to call the OpenAI API with a simple test prompt.
- [ ] Confirm the environment variable and API key setup works locally.
- [ ] Add a simple connectivity test that proves the backend can reach the model.
- [ ] Keep this phase focused on connectivity rather than advanced prompting.

### Tests
- [ ] Verify a basic AI request succeeds.
- [ ] Verify the backend handles an API failure gracefully.

### Success criteria
- The backend can successfully call the AI service for a simple prompt.
- The MVP is ready for the next step of AI-driven board actions.

## Part 9: Structured AI board actions

### Goals
- Let the AI interpret the Kanban board and user intent.
- Return structured output that can optionally update the board.

### Checklist
- [ ] Send the current Kanban JSON plus the user question to the AI.
- [ ] Request structured output containing both a response message and optional board updates.
- [ ] Parse and validate the structured response before applying it.
- [ ] Keep the behavior simple and single-turn for now.
- [ ] Add tests for both successful structured output and invalid output handling.

### Tests
- [ ] Verify the backend sends the expected board context to the AI.
- [ ] Verify valid structured output updates the board safely.
- [ ] Verify invalid or malformed output is rejected gracefully.

### Success criteria
- The AI can respond to a user request and optionally modify the board.
- The backend validates AI output before making changes.

## Part 10: AI sidebar experience

### Goals
- Add a polished sidebar chat experience that uses the AI workflow from Part 9.

### Checklist
- [ ] Add a sidebar UI for chat input and conversation output.
- [ ] Send user prompts to the backend AI flow.
- [ ] Apply board updates returned by the AI and refresh the UI automatically.
- [ ] Keep the interaction clear and usable for the MVP.
- [ ] Add tests for the chat UI and the update-refresh behavior.

### Tests
- [ ] Verify the sidebar renders and accepts input.
- [ ] Verify a board update from the AI is reflected in the UI.
- [ ] Verify the UI remains stable after a failed AI request.

### Success criteria
- The user can chat with the AI from the app UI.
- AI-driven board updates appear in the board without a manual refresh.
