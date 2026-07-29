# Database approach

The MVP will use SQLite for local persistence. The schema is intentionally simple so it can support the current Kanban board and future multi-user expansion.

## Summary
- Each user has one or more boards.
- Each board has multiple columns.
- Each card belongs to one column and has an ordering position.
- The board state can be reconstructed from the database by reading the columns and cards for the active board.

## Why this fits the MVP
- SQLite requires no separate server and works well for a local Docker deployment.
- The schema matches the current board structure closely.
- It can be expanded later to support multiple boards, richer card metadata, and real user accounts.
