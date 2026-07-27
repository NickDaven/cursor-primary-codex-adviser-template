#!/usr/bin/env bash
set -euo pipefail
root="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
project_id="$(python3 -c 'import json; print(json.load(open(".agents/STATE.json"))["project_id"])' 2>/dev/null || true)"
if [[ -z "$project_id" ]]; then
  project_id="$(cd "$root" && python3 -c 'import json; print(json.load(open(".agents/STATE.json"))["project_id"])')"
fi
safe_id="$(printf '%s' "$project_id" | tr -cs 'A-Za-z0-9_-' '-')"
launch_dir="$HOME/Library/LaunchAgents"
mkdir -p "$launch_dir"
for role in cursor codex; do
  if [[ "$role" == "cursor" ]]; then script="cursor_primary_watcher.py"; else script="codex_adviser_watcher.py"; fi
  label="com.local.cursor-codex.${safe_id}.${role}"
  plist="$launch_dir/${label}.plist"
  {
    echo '<?xml version="1.0" encoding="UTF-8"?>'
    echo '<!DOCTYPE plist PUBLIC "-//Apple//DTD PLIST 1.0//EN" "http://www.apple.com/DTDs/PropertyList-1.0.dtd">'
    echo '<plist version="1.0"><dict>'
    echo "<key>Label</key><string>${label}</string>"
    echo '<key>ProgramArguments</key><array>'
    echo "<string>$(command -v python3)</string><string>${root}/scripts/${script}</string><string>run</string>"
    echo '</array>'
    echo "<key>WorkingDirectory</key><string>${root}</string>"
    echo '<key>RunAtLoad</key><true/><key>KeepAlive</key><false/>'
    echo '</dict></plist>'
  } > "$plist"
  launchctl bootout "gui/$(id -u)" "$plist" 2>/dev/null || true
  launchctl bootstrap "gui/$(id -u)" "$plist"
  echo "Installed and started $label"
done
