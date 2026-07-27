---
name: cursor-primary-codex-adviser
description: Install, operate, validate, or troubleshoot a local Cursor-primary and Codex-on-demand communication architecture using a GitHub mailbox. Use when Cursor should develop continuously while Codex stays idle until asked a technical question, review, or blocker; when setting up watchers in a new or existing repository; or when testing question, response, acknowledgement, WAITING_FOR_HUMAN, and PROJECT_COMPLETE flows without cloud model execution.
---

# Cursor-primary, Codex-on-demand

Use local authenticated Cursor and Codex CLIs. Treat GitHub as mailbox, state
store, and audit history only. Do not build a symmetric alternating loop and do
not run either model in GitHub Actions.

## Discover the project

Read, in order:

1. `AGENTS.md`
2. `CURSOR.md`
3. `CODEX.md`
4. `.agents/README.md`
5. `.agents/STATE.json`

## Roles

- Cursor plans, implements, tests, and fixes independently.
- Codex remains idle unless Cursor requests technical advice, review,
  independent verification, or blocker analysis.
- Ask the user only for a genuine decision, credential, legal acceptance,
  destructive action, or irreducible blocker.

## Cursor question flow

Use `scripts/cursor_primary_watcher.py ask` with task, question, evidence,
alternatives, requested answer, and resume instruction. The command:

1. Rejects an existing unresolved question.
2. Creates a unique immutable `Q-*.md` in `.agents/questions/`.
3. Sets `WAITING_FOR_CODEX` and `assigned_to=codex`.
4. Commits and pushes the question.
5. Stores resume context locally.

Do not edit a question after pushing it. The response binds to the exact bytes.

## Codex answer flow

Run `scripts/codex_adviser_watcher.py`. It:

1. Fetches `agent-loop`.
2. Selects the oldest unanswered valid question.
3. Runs locally authenticated Codex in read-only, schema-constrained mode.
4. Verifies message ID and question SHA-256.
5. Writes the matching response, updates state, commits, and pushes.
6. Returns to idle.

Set `WAITING_FOR_HUMAN` only when evidence and project goals cannot resolve the
question without the user.

## Cursor acknowledgement and continuation

The Cursor watcher validates the response message ID and question SHA-256,
writes a same-name acknowledgement, records the processed ID locally, commits,
and pushes. It then resumes the saved local Cursor task. An acknowledgement and
processed-ID set prevent replay.

## Completion

Cursor sets `PROJECT_COMPLETE`, `assigned_to=none`, only after project
completion tests pass and the result is documented. Watchers remain idle in
terminal states.

## Duplicate and newest-message rules

- Message IDs are unique and filenames match across all three mailboxes.
- A response file resolves its same-name question.
- An acknowledgement marks its same-name response consumed.
- Local watcher state records processed IDs and last commit.
- Watchers sort filenames and process only the oldest unprocessed valid item.
- Process locks prevent concurrent watcher instances.

## Operate watchers

```bash
python3 scripts/cursor_primary_watcher.py start
python3 scripts/codex_adviser_watcher.py start
./scripts/check_watchers.sh
python3 scripts/cursor_primary_watcher.py logs --lines 100
python3 scripts/codex_adviser_watcher.py logs --lines 100
```

For optional login autostart, run `./scripts/install_watchers.sh`. Remove it
with `./scripts/uninstall_watchers.sh`.

## Install into another project

From the template repository:

```bash
./scripts/install_into_project.sh /absolute/path/to/project
```

Verify:

```bash
python3 scripts/validate_agent_mailbox.py
python3 scripts/test_handshake.py
```

The default handshake is deterministic and does not invoke real agents. A real
local-agent handshake requires authenticated CLIs and must be labeled as real.

## Safety

Never commit API keys, tokens, cookies, passwords, OAuth material, machine
credentials, watcher runtime state, or raw local logs. Do not silently replace
local account authentication with paid API execution.
