# Security

Never commit OpenAI/Cursor API keys, GitHub/OAuth tokens, cookies, passwords,
machine credentials, `.env`, raw logs, or processed-message runtime state.

Use least-privilege local CLI sessions. Codex runs read-only and returns a
schema-constrained answer; trusted watcher code writes only response and state
files. Review `--force` use for Cursor against repository trust. GitHub Actions
must never invoke either model.
