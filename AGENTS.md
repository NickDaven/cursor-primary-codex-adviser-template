# Agent discovery

This project uses a **Cursor-primary, Codex-on-demand** architecture. It is not
a symmetric alternating supervisor loop.

Before communication work, read:

1. `CURSOR.md`
2. `CODEX.md`
3. `.agents/README.md`
4. `skills/cursor-primary-codex-adviser/SKILL.md`

Cursor develops independently. Codex stays idle unless an unresolved Cursor
question, review request, or blocker exists.
