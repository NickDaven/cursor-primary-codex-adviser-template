#!/usr/bin/env python3
"""Shared deterministic mailbox helpers."""
from __future__ import annotations

import hashlib
import json
from pathlib import Path
import re
import subprocess
import time
import uuid

MESSAGE_RE = re.compile(r"^Q-\d{8}-\d{6}-[a-z0-9]{8}$")
TERMINAL_STATUSES = {"WAITING_FOR_HUMAN", "PROJECT_COMPLETE"}


def is_terminal(state: dict) -> bool:
    return state.get("status") in TERMINAL_STATUSES


def read_json(path: Path) -> dict:
    return json.loads(path.read_text())


def write_json(path: Path, value: dict) -> None:
    path.write_text(json.dumps(value, indent=2, sort_keys=True) + "\n")


def digest(path: Path) -> str:
    return hashlib.sha256(path.read_bytes()).hexdigest()


def field(text: str, name: str) -> str | None:
    match = re.search(rf"(?mi)^(?:[-*]\s*)?{re.escape(name)}:\s*`?([^`\n]+)`?\s*$", text)
    return match.group(1).strip() if match else None


def heading_value(text: str, heading: str) -> str | None:
    match = re.search(rf"(?ms)^## {re.escape(heading)}\s*\n+\s*([^\n]+)", text)
    return match.group(1).strip() if match else None


def new_message_id() -> str:
    return f"Q-{time.strftime('%Y%m%d-%H%M%S')}-{uuid.uuid4().hex[:8]}"


def question_text(message_id: str, task: str, question: str, context: str,
                  alternatives: str, requested: str) -> str:
    if not MESSAGE_RE.match(message_id):
        raise ValueError("invalid message ID")
    return f"""# Cursor technical question

Message ID: `{message_id}`
Created by: Cursor
Status: OPEN

## Related task

{task}

## Question

{question}

## Context and evidence

{context}

## Alternatives considered

{alternatives}

## Requested answer

{requested}

## Human decision required

no
"""


def validate_question(path: Path) -> str:
    text = path.read_text()
    if not MESSAGE_RE.match(path.stem):
        raise ValueError("malformed question filename")
    for key, value in {"Message ID": path.stem, "Created by": "Cursor", "Status": "OPEN"}.items():
        if field(text, key) != value:
            raise ValueError(f"invalid {key}")
    return path.stem


def validate_response(question: Path, response: Path) -> bool:
    validate_question(question)
    text = response.read_text()
    if field(text, "Message ID") != question.stem:
        raise ValueError("response message ID mismatch")
    if field(text, "Answered by") != "Codex":
        raise ValueError("response author mismatch")
    if field(text, "Source question SHA-256") != digest(question):
        raise ValueError("response question digest mismatch")
    human = field(text, "Human decision required") or heading_value(text, "Human decision required") or ""
    return human.lower().startswith("yes")


def git(root: Path, *args: str, retries: int = 1) -> str:
    delay = 1
    for attempt in range(retries):
        try:
            result = subprocess.run(
                ["git", *args], cwd=root, text=True, stdin=subprocess.DEVNULL,
                stdout=subprocess.PIPE, stderr=subprocess.STDOUT,
                timeout=120, check=True,
            )
            return result.stdout.strip()
        except (subprocess.CalledProcessError, subprocess.TimeoutExpired):
            if attempt + 1 == retries:
                raise
            time.sleep(delay)
            delay *= 2
    raise AssertionError("unreachable")


def sync(root: Path, branch: str = "agent-loop") -> str:
    if git(root, "status", "--porcelain"):
        raise RuntimeError("repository is dirty")
    git(root, "fetch", "origin", branch, retries=4)
    remote = git(root, "rev-parse", f"origin/{branch}")
    if git(root, "rev-parse", "HEAD") != remote:
        git(root, "merge", "--ff-only", f"origin/{branch}")
    return remote
