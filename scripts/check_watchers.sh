#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
cd "$root"
python3 scripts/cursor_primary_watcher.py status
python3 scripts/codex_adviser_watcher.py status
