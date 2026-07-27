#!/usr/bin/env python3
"""Local daemon helpers for watcher CLIs."""
from __future__ import annotations

from pathlib import Path
import fcntl
import json
import os
import signal
import subprocess
import sys
import time


def runtime_dir(root: Path, role: str) -> Path:
    project_id = json.loads((root / ".agents/STATE.json").read_text())["project_id"]
    safe = "".join(c if c.isalnum() or c in "-_" else "-" for c in project_id)
    return Path.home() / "Library/Application Support/cursor-codex-watchers" / safe / role


def alive(pid: int) -> bool:
    try:
        os.kill(pid, 0)
        return True
    except (ProcessLookupError, PermissionError):
        return False


def pid_at(runtime: Path) -> int | None:
    try:
        pid = int((runtime / "watcher.pid").read_text())
    except (FileNotFoundError, ValueError):
        return None
    return pid if alive(pid) else None


def start(script: Path, role: str, interval: int) -> None:
    root = script.resolve().parents[1]
    runtime = runtime_dir(root, role)
    runtime.mkdir(parents=True, exist_ok=True)
    if pid_at(runtime):
        print(f"already running (pid {pid_at(runtime)})")
        return
    log = runtime / "watcher.log"
    with log.open("a") as output:
        process = subprocess.Popen(
            [sys.executable, str(script), "run", "--interval", str(interval)],
            cwd=root, stdin=subprocess.DEVNULL, stdout=output,
            stderr=subprocess.STDOUT, start_new_session=True,
        )
    time.sleep(0.4)
    print(f"started (pid {process.pid})")


def stop(root: Path, role: str) -> None:
    runtime = runtime_dir(root, role)
    pid = pid_at(runtime)
    if not pid:
        (runtime / "watcher.pid").unlink(missing_ok=True)
        print("not running")
        return
    os.kill(pid, signal.SIGTERM)
    print(f"stop requested (pid {pid})")


def status(root: Path, role: str, extra: dict) -> None:
    runtime = runtime_dir(root, role)
    print(json.dumps({
        "running": bool(pid_at(runtime)), "pid": pid_at(runtime),
        "runtime": str(runtime), **extra,
    }, indent=2))


def logs(root: Path, role: str, lines: int) -> None:
    path = runtime_dir(root, role) / "watcher.log"
    print("\n".join(path.read_text(errors="replace").splitlines()[-lines:]) if path.exists() else "no logs yet")


def run_locked(root: Path, role: str, interval: int, poll) -> int:
    runtime = runtime_dir(root, role)
    runtime.mkdir(parents=True, exist_ok=True)
    lock = (runtime / "watcher.lock").open("w")
    try:
        fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    except BlockingIOError:
        print("another watcher owns the lock")
        return 2
    (runtime / "watcher.pid").write_text(str(os.getpid()))
    stopping = False

    def request_stop(_signum, _frame):
        nonlocal stopping
        stopping = True

    signal.signal(signal.SIGTERM, request_stop)
    signal.signal(signal.SIGINT, request_stop)
    try:
        while not stopping:
            poll(runtime)
            time.sleep(interval)
        return 0
    finally:
        (runtime / "watcher.pid").unlink(missing_ok=True)
        fcntl.flock(lock, fcntl.LOCK_UN)
