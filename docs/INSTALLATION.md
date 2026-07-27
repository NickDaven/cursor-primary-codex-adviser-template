# Installation

Requirements: macOS, Git, GitHub CLI, Python 3, locally authenticated Codex CLI,
and locally authenticated Cursor Agent CLI.

Install into a project with `./scripts/install_into_project.sh /path`. Commit
the installed files on `agent-loop`. Start watchers manually or use
`./scripts/install_watchers.sh` to generate path-correct LaunchAgent plists.

Use `check_watchers.sh`, per-watcher `status`, and per-watcher `logs` to inspect
operation. No machine path is embedded in the template.
