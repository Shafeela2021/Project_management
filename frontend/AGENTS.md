# Frontend agent guide

## Purpose
This frontend is the current demo experience for the Project Management MVP. It is a Next.js app with a React-based Kanban board and a small test suite. The code here is still a frontend-only prototype and is not yet wired to the backend or authentication flow.

## Current structure
- app/: Next.js app router entry points.
  - app/page.tsx renders the main page.
  - app/layout.tsx provides the root layout and global styles.
- components/: UI building blocks for the Kanban experience.
  - KanbanBoard.tsx owns board state, drag-and-drop behavior, and board-level actions.
  - KanbanColumn.tsx renders each column and hosts add-card and rename interactions.
  - KanbanCard.tsx renders an individual card in the board.
  - KanbanCardPreview.tsx renders the drag overlay preview.
  - NewCardForm.tsx handles the inline form for creating a card.
- lib/: shared board logic and data.
  - kanban.ts contains the initial board structure, drag logic, and ID helpers.
- test/: shared test setup and typings.
- tests/: browser-level Playwright tests.

## Current behavior
The current demo already supports:
- Rendering a five-column Kanban board.
- Renaming columns.
- Adding and deleting cards.
- Dragging cards between columns and within a column.

## Data flow
- The board state lives in KanbanBoard.tsx.
- Board data and movement rules are defined in lib/kanban.ts.
- Child components receive props from the board component and trigger actions such as rename, add, delete, and drag.

## Testing
The frontend uses:
- Vitest for unit tests.
- React Testing Library for component behavior tests.
- Playwright for browser-level tests.

Useful commands:
- npm test
- npm run test:unit
- npm run test:e2e

## Working guidelines
- Keep changes simple and aligned with the MVP scope.
- Preserve the existing demo behavior unless a later phase explicitly changes it.
- Prefer small, focused changes over broad rewrites.
- When adding new behavior, add or update tests alongside the implementation.
- Avoid introducing backend or authentication concerns in this frontend phase unless the plan specifically calls for them.
