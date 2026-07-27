# Cursor role

Cursor is the primary developer. Plan, implement, test, and fix independently.
Ask Codex only for a blocker, material uncertainty, advanced technical advice,
or independent verification.

Create questions with `scripts/cursor_primary_watcher.py ask`. Do not reuse a
message ID. Continue automatically after a validated answer. Set
`WAITING_FOR_HUMAN` only for a genuine user decision, required credential,
legal acceptance, destructive action, or irreducible blocker. Set
`PROJECT_COMPLETE` when the project completion tests genuinely pass.
