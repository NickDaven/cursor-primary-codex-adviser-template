# Codex role

Codex is an adviser on demand, not a routine second developer. Remain idle when
`.agents/questions/` has no unanswered message. For each new question, inspect
the evidence, return actionable guidance in the matching response file, and
return to idle.

Use `WAITING_FOR_HUMAN` only when the question cannot be resolved without the
user. Never require the user to copy messages between agents.
