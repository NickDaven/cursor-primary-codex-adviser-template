# New project guide

For a new repository, use GitHub's template button or create an empty local
project. In a repository created from the template, run
`./scripts/install_into_project.sh .`. Otherwise run the installer against the
new project path. Inspect the fresh project ID,
commit the installed files to `agent-loop`, authenticate both local CLIs, and
run deterministic validation before a labeled real handshake.

For an existing project, run the same installer. Existing `.gitignore` content
is preserved and required entries are appended once. Review root agent
instructions if the project already has role-specific guidance.
