# Handshake tests

## Deterministic mailbox test

Run `python3 scripts/test_handshake.py`. It uses temporary fixture files and
does not invoke Cursor or Codex. The report says `real_agents_invoked: false`.

## Real local-agent test

Authenticate both CLIs, start both watchers, and create a harmless question
with the Cursor watcher `ask` command. Pass only when the remote history shows
three commits: Cursor question, Codex answer, Cursor acknowledgement. Verify
matching IDs and SHA values. Clearly label this as a real local-agent test.
