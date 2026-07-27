#!/usr/bin/env python3
"""Idle local Codex adviser watcher with trusted scoped commits."""
from pathlib import Path
import argparse
import hashlib
import json
import os
import shutil
import subprocess
import sys
import time

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from mailbox_common import git, is_terminal, read_json, sync, write_json
import watcher_runtime as daemon

QUESTIONS = ROOT / ".agents/questions"
RESPONSES = ROOT / ".agents/responses"
STATE = ROOT / ".agents/STATE.json"
ROLE = "codex"


def unresolved() -> list[Path]:
    return sorted(p for p in QUESTIONS.glob("Q-*.md") if not (RESPONSES / p.name).exists())


def codex_command() -> tuple[str, str]:
    binary = os.environ.get("CODEX_COMMAND") or shutil.which("codex") or ""
    if not binary:
        return "", "missing"
    result = subprocess.run([binary, "login", "status"], text=True,
                            stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                            stdin=subprocess.DEVNULL)
    text = result.stdout.strip()
    return binary, "authenticated" if result.returncode == 0 and "logged in" in text.lower() else text


def schema() -> dict:
    fields = {
        "message_id": {"type": "string"},
        "source_question_sha256": {"type": "string"},
        "recommendation": {"type": "string"},
        "reasoning": {"type": "string"},
        "risks_and_caveats": {"type": "string"},
        "suggested_verification": {"type": "string"},
        "human_decision_required": {"type": "boolean"},
    }
    return {"type": "object", "additionalProperties": False,
            "required": list(fields), "properties": fields}


def render(data: dict) -> str:
    return f"""# Codex technical response

Message ID: `{data["message_id"]}`
Answered by: Codex
Source question SHA-256: `{data["source_question_sha256"]}`

## Recommendation

{data["recommendation"]}

## Reasoning

{data["reasoning"]}

## Risks and caveats

{data["risks_and_caveats"]}

## Suggested verification

{data["suggested_verification"]}

## Human decision required

{"yes" if data["human_decision_required"] else "no"}
"""


def answer(runtime: Path, question: Path) -> None:
    binary, auth = codex_command()
    if auth != "authenticated":
        raise RuntimeError(f"Codex unavailable: {auth}")
    qhash = hashlib.sha256(question.read_bytes()).hexdigest()
    schema_path = runtime / f"{question.stem}-schema.json"
    output_path = runtime / f"{question.stem}-answer.json"
    schema_path.write_text(json.dumps(schema(), indent=2))
    output_path.unlink(missing_ok=True)
    prompt = (
        f"Act only as a technical adviser. Read {question.relative_to(ROOT)} "
        f"and relevant repository evidence. Do not write files or run Git. "
        f"Return schema-constrained advice with message_id={question.stem} and "
        f"source_question_sha256={qhash}. Set human_decision_required only "
        "when evidence and project goals cannot resolve the issue."
    )
    with (runtime / "watcher.log").open("a") as output:
        result = subprocess.run(
            [binary, "-a", "never", "-s", "read-only", "-C", str(ROOT),
             "exec", "--ephemeral", "--output-schema", str(schema_path),
             "--output-last-message", str(output_path), prompt],
            cwd=ROOT, stdin=subprocess.DEVNULL, stdout=output,
            stderr=subprocess.STDOUT, text=True,
        )
    if result.returncode or not output_path.exists():
        raise RuntimeError("Codex did not produce a structured answer")
    data = json.loads(output_path.read_text())
    if data["message_id"] != question.stem or data["source_question_sha256"] != qhash:
        raise RuntimeError("structured answer integrity mismatch")
    response = RESPONSES / question.name
    if response.exists():
        raise RuntimeError("duplicate response")
    response.write_text(render(data))
    state = read_json(STATE)
    state.update({
        "version": state["version"] + 1,
        "assigned_to": "none" if data["human_decision_required"] else "cursor",
        "status": "WAITING_FOR_HUMAN" if data["human_decision_required"] else "ANSWER_READY",
        "pending_question_id": question.stem, "last_answer_id": question.stem,
    })
    write_json(STATE, state)
    subprocess.run([sys.executable, "scripts/validate_agent_mailbox.py"],
                   cwd=ROOT, check=True)
    git(ROOT, "add", str(response.relative_to(ROOT)), str(STATE.relative_to(ROOT)))
    git(ROOT, "commit", "-m", f"codex-answer: {question.stem}")
    git(ROOT, "push", "origin", "HEAD:agent-loop", retries=4)
    processed = runtime / "processed.json"
    data_state = read_json(processed) if processed.exists() else {"answered_ids": []}
    data_state["answered_ids"] = sorted(set(data_state["answered_ids"] + [question.stem]))
    data_state["last_processed_commit"] = git(ROOT, "rev-parse", "HEAD")
    write_json(processed, data_state)


def poll(runtime: Path) -> None:
    try:
        sync(ROOT)
    except RuntimeError as exc:
        if "dirty" in str(exc): return
        raise
    if is_terminal(read_json(STATE)):
        return
    pending = unresolved()
    if pending:
        answer(runtime, pending[0])


def main() -> None:
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="command", required=True)
    for name in ("start", "run"):
        child = sub.add_parser(name); child.add_argument("--interval", type=int, default=20)
    sub.add_parser("stop"); sub.add_parser("status"); sub.add_parser("restart")
    child = sub.add_parser("logs"); child.add_argument("--lines", type=int, default=100)
    args = p.parse_args()
    if args.command == "start": daemon.start(Path(__file__), ROLE, args.interval)
    elif args.command == "run": raise SystemExit(daemon.run_locked(ROOT, ROLE, args.interval, poll))
    elif args.command == "stop": daemon.stop(ROOT, ROLE)
    elif args.command == "status":
        binary, auth = codex_command()
        daemon.status(ROOT, ROLE, {"command": binary, "authentication": auth,
                                  "unresolved": [p.stem for p in unresolved()]})
    elif args.command == "restart":
        daemon.stop(ROOT, ROLE); time.sleep(1); daemon.start(Path(__file__), ROLE, 20)
    else: daemon.logs(ROOT, ROLE, args.lines)


if __name__ == "__main__":
    main()
