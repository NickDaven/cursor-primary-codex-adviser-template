# Cursor-primary, Codex-on-demand template

A reusable local-agent communication architecture. Cursor is the primary
developer. Codex stays idle until Cursor asks a technical question, requests
review, or reports a blocker. GitHub stores messages and audit history; GitHub
Actions run validation only.

No OpenAI or Cursor API key is required when the locally authenticated CLIs
support non-interactive execution.

## Five-minute quick start on another computer

1. Clone this template and authenticate GitHub:

   ```bash
   git clone https://github.com/NickDaven/cursor-primary-codex-adviser-template
   gh auth login -h github.com
   ```

2. Install it into a project:

   ```bash
   cd cursor-primary-codex-adviser-template
   ./scripts/install_into_project.sh /absolute/path/to/project
   ```

3. In the project, verify local CLI authentication:

   ```bash
   codex login status
   cursor-agent status
   ```

4. Start both watchers:

   ```bash
   python3 scripts/cursor_primary_watcher.py start
   python3 scripts/codex_adviser_watcher.py start
   ```

5. Run the deterministic mailbox test:

   ```bash
   python3 scripts/test_handshake.py
   ```

6. Start Cursor as the primary developer. Cursor uses the `ask` command only
   when it needs Codex.

## Two installation methods

### New GitHub repository

Select **Use this template** on GitHub, create the repository, clone it, then
initialize a fresh project ID and state in that clone:

```bash
./scripts/install_into_project.sh .
```

### Existing repository

Clone this template separately and run:

```bash
./scripts/install_into_project.sh /absolute/path/to/existing-repository
```

The installer creates a fresh project ID and never copies messages, responses,
acknowledgements, logs, credentials, or processed-message state.

## Operations

```bash
./scripts/install_watchers.sh
./scripts/check_watchers.sh
python3 scripts/cursor_primary_watcher.py stop
python3 scripts/codex_adviser_watcher.py stop
python3 scripts/cursor_primary_watcher.py logs --lines 100
python3 scripts/codex_adviser_watcher.py logs --lines 100
./scripts/uninstall_watchers.sh
```

See [architecture](docs/ARCHITECTURE.md),
[installation](docs/INSTALLATION.md), and
[security](docs/SECURITY.md).

## Testing labels

`python3 scripts/test_handshake.py` uses deterministic workers and explicitly
reports `real_agents_invoked: false`. It proves mailbox logic, not live model
authentication. Follow [HANDSHAKE_TEST.md](docs/HANDSHAKE_TEST.md) for a real
local-agent test.
