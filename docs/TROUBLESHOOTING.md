# Troubleshooting

- **Not authenticated:** run `codex login` or `cursor-agent login`; do not add an
  API key as a silent substitute.
- **Dirty worktree:** commit or preserve local work before watcher sync.
- **No response:** inspect Codex watcher status/logs and Git connectivity.
- **Digest mismatch:** restore the immutable question; never edit it after push.
- **Duplicate suppressed:** inspect local processed state and matching
  acknowledgement before taking action.
- **After sleep:** confirm network, then restart and check both watchers.
