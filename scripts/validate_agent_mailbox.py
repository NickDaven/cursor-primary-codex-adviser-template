#!/usr/bin/env python3
"""Validate reusable mailbox structure and state."""
from pathlib import Path
import json
import sys

ROOT = Path(__file__).resolve().parents[1]
required = [
    ".agents/STATE.json", ".agents/README.md", ".agents/questions/README.md",
    ".agents/responses/README.md", ".agents/acknowledgements/README.md",
    ".agents/preparation_reports/README.md", ".agents/state/README.md",
    ".agents/logs/README.md", "AGENTS.md", "CURSOR.md", "CODEX.md",
    "skills/cursor-primary-codex-adviser/SKILL.md",
]
errors = [f"missing {item}" for item in required if not (ROOT / item).is_file()]
try:
    state = json.loads((ROOT / ".agents/STATE.json").read_text())
    for key in ("project_id", "version", "status", "assigned_to",
                "pending_question_id", "last_answer_id"):
        if key not in state:
            errors.append(f"STATE.json missing {key}")
    if state.get("assigned_to") not in ("cursor", "codex", "none"):
        errors.append("invalid assigned_to")
except Exception as exc:
    errors.append(f"invalid STATE.json: {exc}")
if errors:
    print("\n".join(f"ERROR: {item}" for item in errors))
    sys.exit(1)
print(f"Agent mailbox valid ({len(required)} required files).")
