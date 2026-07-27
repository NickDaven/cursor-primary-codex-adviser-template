# Architecture

Cursor owns normal development. Its watcher publishes questions only when
needed and resumes work after verified answers. Codex's watcher polls while
idle, invokes local Codex for one unresolved question, commits the response,
and returns to idle.

GitHub stores `.agents` state and messages. Runtime locks, PIDs, processed IDs,
resume context, and logs stay in macOS Application Support. Actions validate
only. This is not an alternating supervisor and neither model controls the
other directly.
