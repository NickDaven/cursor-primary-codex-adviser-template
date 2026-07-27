#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
project_id="$(cd "$root" && python3 -c 'import json; print(json.load(open(".agents/STATE.json"))["project_id"])')"
safe_id="$(printf '%s' "$project_id" | tr -cs 'A-Za-z0-9_-' '-')"
for role in cursor codex; do
  plist="$HOME/Library/LaunchAgents/com.local.cursor-codex.${safe_id}.${role}.plist"
  launchctl bootout "gui/$(id -u)" "$plist" 2>/dev/null || true
  if [[ -f "$plist" ]]; then mv "$plist" "$HOME/.Trash/" 2>/dev/null || rm "$plist"; fi
done
python3 "$root/scripts/cursor_primary_watcher.py" stop
python3 "$root/scripts/codex_adviser_watcher.py" stop
echo "Watcher LaunchAgents removed."
