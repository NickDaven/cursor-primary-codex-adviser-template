# Operating protocol

Cursor works without routine Codex review. On material uncertainty, create one
question and pause that task. Codex answers the oldest unresolved valid
question. Cursor verifies ID and SHA, acknowledges once, and resumes.

Use `WAITING_FOR_HUMAN` only for a required credential, user choice, legal
acceptance, destructive action, or unresolved blocker. Use `PROJECT_COMPLETE`
only after completion tests and documentation pass.
