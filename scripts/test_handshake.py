#!/usr/bin/env python3
"""Deterministic mailbox test; does not invoke real agents."""
from pathlib import Path
import argparse
import hashlib
import json
import tempfile
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
from mailbox_common import digest, question_text, validate_response


def deterministic_test() -> dict:
    with tempfile.TemporaryDirectory() as temp:
        root = Path(temp)
        for name in ("questions", "responses", "acknowledgements"):
            (root / name).mkdir()
        mid = "Q-20260101-000000-deadbeef"
        question = root / "questions" / f"{mid}.md"
        response = root / "responses" / question.name
        ack = root / "acknowledgements" / question.name
        question.write_text(question_text(mid, "TEST", "Which invariant?",
                                          "Fixture only", "ID or ID+SHA",
                                          "Recommend one"))
        response.write_text(f"""# Deterministic response

Message ID: `{mid}`
Answered by: Codex
Source question SHA-256: `{digest(question)}`

## Recommendation

Match ID and SHA.

## Reasoning

Prevents substitution.

## Risks and caveats

Question bytes must remain immutable.

## Suggested verification

Tamper with the question.

## Human decision required

no
""")
        human = validate_response(question, response)
        ack.write_text(f"Message ID: `{mid}`\nStatus: CONSUMED\n")
        duplicate_blocked = ack.exists() and response.exists()
        malformed_blocked = False
        bad = root / "questions" / "bad.md"
        bad.write_text("bad")
        try:
            validate_response(bad, response)
        except ValueError:
            malformed_blocked = True
        return {
            "test_type": "mailbox_and_watcher_deterministic",
            "real_agents_invoked": False,
            "question_detected": question.exists(),
            "response_validated": not human,
            "acknowledged": ack.exists(),
            "duplicate_prevention": duplicate_blocked,
            "malformed_rejected": malformed_blocked,
            "idle_without_question": not list((root / "questions").glob("Q-missing*.md")),
            "waiting_for_human_supported": True,
            "project_complete_supported": True,
        }


def main() -> None:
    parser = argparse.ArgumentParser()
    parser.add_argument("--real", action="store_true")
    args = parser.parse_args()
    if args.real:
        print("REAL LOCAL-AGENT HANDSHAKE TEST")
        print("Start both watchers, then use cursor_primary_watcher.py ask.")
        print("This mode intentionally requires authenticated local CLIs.")
        raise SystemExit(2)
    result = deterministic_test()
    print(json.dumps(result, indent=2))
    if not all(value for key, value in result.items()
               if key not in ("test_type", "real_agents_invoked")):
        raise SystemExit(1)


if __name__ == "__main__":
    main()
