#!/usr/bin/env python3
"""Install a fresh communication architecture into an existing project."""
from pathlib import Path
import argparse
import json
import shutil
import uuid

SOURCE = Path(__file__).resolve().parents[1]


def copy_file(relative: str, target: Path) -> None:
    destination = target / relative
    destination.parent.mkdir(parents=True, exist_ok=True)
    source = SOURCE / relative
    if source.resolve() != destination.resolve():
        shutil.copy2(source, destination)


def install(target: Path) -> str:
    target = target.expanduser().resolve()
    target.mkdir(parents=True, exist_ok=True)
    project_id = f"{target.name}-{uuid.uuid4().hex[:12]}"
    files = [
        "AGENTS.md", "CURSOR.md", "CODEX.md",
        "scripts/mailbox_common.py", "scripts/watcher_runtime.py",
        "scripts/cursor_primary_watcher.py", "scripts/codex_adviser_watcher.py",
        "scripts/validate_agent_mailbox.py", "scripts/test_handshake.py",
        "scripts/install_watchers.sh", "scripts/uninstall_watchers.sh",
        "scripts/check_watchers.sh",
        "skills/cursor-primary-codex-adviser/SKILL.md",
        "skills/cursor-primary-codex-adviser/agents/openai.yaml",
        ".agents/README.md", ".agents/questions/README.md",
        ".agents/responses/README.md", ".agents/acknowledgements/README.md",
        ".agents/preparation_reports/README.md", ".agents/state/README.md",
        ".agents/logs/README.md",
    ]
    for relative in files:
        copy_file(relative, target)
    state = {
        "project_id": project_id, "version": 1, "iteration": 0,
        "status": "CURSOR_ACTIVE", "assigned_to": "cursor",
        "handoff_id": "initial", "pending_question_id": None,
        "last_answer_id": None,
    }
    (target / ".agents/STATE.json").write_text(
        json.dumps(state, indent=2, sort_keys=True) + "\n"
    )
    gitignore = target / ".gitignore"
    existing = gitignore.read_text() if gitignore.exists() else ""
    entries = [
        ".env", "*.log", "__pycache__/", "*.py[cod]",
        ".agents/logs/*", "!.agents/logs/README.md",
        ".agents/state/*", "!.agents/state/README.md",
    ]
    additions = [item for item in entries if item not in existing.splitlines()]
    if additions:
        gitignore.write_text(existing.rstrip() + ("\n" if existing else "") +
                             "\n".join(additions) + "\n")
    for script in (target / "scripts").glob("*"):
        if script.suffix in (".py", ".sh"):
            script.chmod(script.stat().st_mode | 0o111)
    return project_id


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("project")
    args = parser.parse_args()
    project_id = install(Path(args.project))
    print(f"Installed fresh Cursor-primary/Codex-adviser mailbox: {project_id}")


if __name__ == "__main__":
    main()
