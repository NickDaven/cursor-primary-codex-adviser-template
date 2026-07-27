#!/usr/bin/env python3
"""Local Cursor-primary question/answer watcher."""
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
from mailbox_common import (digest, git, is_terminal, new_message_id,
                            question_text, read_json, sync, validate_response,
                            write_json)
import watcher_runtime as daemon

QUESTIONS = ROOT / ".agents/questions"
RESPONSES = ROOT / ".agents/responses"
ACKS = ROOT / ".agents/acknowledgements"
STATE = ROOT / ".agents/STATE.json"
ROLE = "cursor"


def local_state(runtime: Path) -> dict:
    path = runtime / "processed.json"
    return read_json(path) if path.exists() else {
        "created_question_ids": [], "processed_answer_ids": [],
        "pending_question_id": None, "last_processed_commit": None,
    }


def save(runtime: Path, data: dict) -> None:
    write_json(runtime / "processed.json", data)


def unresolved() -> list[Path]:
    return sorted(p for p in QUESTIONS.glob("Q-*.md") if not (RESPONSES / p.name).exists())


def create_question(args) -> str:
    remote = sync(ROOT)
    runtime = daemon.runtime_dir(ROOT, ROLE)
    runtime.mkdir(parents=True, exist_ok=True)
    data = local_state(runtime)
    if unresolved() or data["pending_question_id"]:
        raise RuntimeError("an unresolved question already exists")
    mid = args.message_id or new_message_id()
    path = QUESTIONS / f"{mid}.md"
    if path.exists() or (RESPONSES / path.name).exists():
        raise RuntimeError("duplicate message ID")
    path.write_text(question_text(mid, args.task, args.question, args.context,
                                  args.alternatives, args.requested))
    state = read_json(STATE)
    state.update({
        "version": state["version"] + 1, "handoff_id": mid,
        "assigned_to": "codex", "status": "WAITING_FOR_CODEX",
        "pending_question_id": mid,
    })
    write_json(STATE, state)
    write_json(runtime / "resume.json", {
        "message_id": mid, "task": args.task, "resume": args.resume,
    })
    data["pending_question_id"] = mid
    data["created_question_ids"] = sorted(set(data["created_question_ids"] + [mid]))
    data["last_processed_commit"] = remote
    save(runtime, data)
    git(ROOT, "add", str(path.relative_to(ROOT)), str(STATE.relative_to(ROOT)))
    git(ROOT, "commit", "-m", f"cursor-question: {mid}")
    git(ROOT, "push", "origin", "HEAD:agent-loop", retries=4)
    return mid


def cursor_command() -> tuple[str, str]:
    binary = os.environ.get("CURSOR_COMMAND") or shutil.which("cursor-agent") or ""
    if not binary:
        return "", "missing"
    result = subprocess.run([binary, "status"], text=True, stdout=subprocess.PIPE,
                            stderr=subprocess.STDOUT, stdin=subprocess.DEVNULL)
    text = result.stdout.strip()
    ok = result.returncode == 0 and "not logged in" not in text.lower() and "authentication required" not in text.lower()
    return binary, "authenticated" if ok else text or "not authenticated"


def consume(runtime: Path, question: Path, launch: bool = True) -> bool:
    response = RESPONSES / question.name
    human = validate_response(question, response)
    data = local_state(runtime)
    if question.stem in data["processed_answer_ids"] or (ACKS / question.name).exists():
        return False
    ack = ACKS / question.name
    ack.write_text(f"""# Cursor acknowledgement

Message ID: `{question.stem}`
Acknowledged by: Cursor watcher
Question SHA-256: `{digest(question)}`
Response SHA-256: `{hashlib.sha256(response.read_bytes()).hexdigest()}`
Status: CONSUMED
""")
    state = read_json(STATE)
    state.update({
        "version": state["version"] + 1,
        "assigned_to": "none" if human else "cursor",
        "status": "WAITING_FOR_HUMAN" if human else "CURSOR_ACTIVE",
        "pending_question_id": question.stem if human else None,
        "last_answer_id": question.stem,
    })
    write_json(STATE, state)
    git(ROOT, "add", str(ack.relative_to(ROOT)), str(STATE.relative_to(ROOT)))
    git(ROOT, "commit", "-m", f"cursor-ack: {question.stem}")
    git(ROOT, "push", "origin", "HEAD:agent-loop", retries=4)
    data["processed_answer_ids"] = sorted(set(data["processed_answer_ids"] + [question.stem]))
    data["pending_question_id"] = question.stem if human else None
    data["last_processed_commit"] = git(ROOT, "rev-parse", "HEAD")
    save(runtime, data)
    if launch and not human:
        binary, auth = cursor_command()
        if auth != "authenticated":
            raise RuntimeError(f"Cursor unavailable: {auth}")
        resume = read_json(runtime / "resume.json")
        prompt = (
            f"Read .agents/responses/{question.name}. Resume task {resume['task']}: "
            f"{resume['resume']}. Verify Codex advice independently. Do not ask "
            "the user to relay messages."
        )
        with (runtime / "watcher.log").open("a") as output:
            subprocess.run(
                [binary, "--print", "--output-format", "text", "--force",
                 "--trust", "--workspace", str(ROOT), prompt],
                cwd=ROOT, stdin=subprocess.DEVNULL, stdout=output,
                stderr=subprocess.STDOUT, text=True, check=True,
            )
    return True


def poll(runtime: Path) -> None:
    try:
        commit = sync(ROOT)
    except RuntimeError as exc:
        if "dirty" in str(exc):
            return
        raise
    data = local_state(runtime)
    data["last_processed_commit"] = commit
    if is_terminal(read_json(STATE)):
        save(runtime, data)
        return
    pending = data.get("pending_question_id")
    if pending and (RESPONSES / f"{pending}.md").exists():
        consume(runtime, QUESTIONS / f"{pending}.md")
    else:
        save(runtime, data)


def main() -> None:
    p = argparse.ArgumentParser()
    sub = p.add_subparsers(dest="command", required=True)
    for name in ("start", "run"):
        child = sub.add_parser(name); child.add_argument("--interval", type=int, default=20)
    sub.add_parser("stop"); sub.add_parser("status"); sub.add_parser("restart")
    child = sub.add_parser("logs"); child.add_argument("--lines", type=int, default=100)
    ask = sub.add_parser("ask")
    for flag in ("task", "question", "context", "alternatives", "requested", "resume"):
        ask.add_argument(f"--{flag}", required=True)
    ask.add_argument("--message-id")
    args = p.parse_args()
    if args.command == "start": daemon.start(Path(__file__), ROLE, args.interval)
    elif args.command == "run": raise SystemExit(daemon.run_locked(ROOT, ROLE, args.interval, poll))
    elif args.command == "stop": daemon.stop(ROOT, ROLE)
    elif args.command == "status":
        binary, auth = cursor_command()
        daemon.status(ROOT, ROLE, {"command": binary, "authentication": auth,
                                  "unresolved": [p.stem for p in unresolved()]})
    elif args.command == "restart":
        daemon.stop(ROOT, ROLE); time.sleep(1); daemon.start(Path(__file__), ROLE, 20)
    elif args.command == "logs": daemon.logs(ROOT, ROLE, args.lines)
    else: print(create_question(args))


if __name__ == "__main__":
    main()
