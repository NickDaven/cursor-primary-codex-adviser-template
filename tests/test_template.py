import importlib.util
import json
from pathlib import Path
import subprocess
import tempfile
import unittest
from unittest.mock import patch
import sys

ROOT = Path(__file__).resolve().parents[1]
sys.path.insert(0, str(ROOT / "scripts"))
import mailbox_common


def load(name, path):
    spec = importlib.util.spec_from_file_location(name, path)
    module = importlib.util.module_from_spec(spec)
    spec.loader.exec_module(module)
    return module


installer = load("installer", ROOT / "scripts/install_into_project.py")
handshake = load("handshake", ROOT / "scripts/test_handshake.py")


class TemplateTests(unittest.TestCase):
    def test_deterministic_handshake(self):
        result = handshake.deterministic_test()
        self.assertFalse(result["real_agents_invoked"])
        for key, value in result.items():
            if key not in ("test_type", "real_agents_invoked"):
                self.assertTrue(value, key)

    def test_clean_install(self):
        with tempfile.TemporaryDirectory() as temp:
            target = Path(temp) / "new-project"
            project_id = installer.install(target)
            state = json.loads((target / ".agents/STATE.json").read_text())
            self.assertEqual(state["project_id"], project_id)
            self.assertEqual(state["status"], "CURSOR_ACTIVE")
            self.assertFalse(list((target / ".agents/questions").glob("Q-*.md")))
            self.assertFalse(list((target / ".agents/responses").glob("Q-*.md")))
            self.assertFalse(list((target / ".agents/acknowledgements").glob("Q-*.md")))
            self.assertFalse((target / ".env").exists())

    def test_each_install_gets_unique_project_id(self):
        with tempfile.TemporaryDirectory() as temp:
            one = installer.install(Path(temp) / "one")
            two = installer.install(Path(temp) / "two")
            self.assertNotEqual(one, two)

    def test_template_contains_no_old_messages(self):
        for folder in ("questions", "responses", "acknowledgements"):
            self.assertFalse(list((ROOT / ".agents" / folder).glob("Q-*.md")))

    def test_terminal_states_are_documented(self):
        text = (ROOT / ".agents/README.md").read_text()
        self.assertIn("WAITING_FOR_HUMAN", text)
        self.assertIn("PROJECT_COMPLETE", text)

    def test_terminal_states_stop_processing(self):
        self.assertTrue(mailbox_common.is_terminal({"status": "WAITING_FOR_HUMAN"}))
        self.assertTrue(mailbox_common.is_terminal({"status": "PROJECT_COMPLETE"}))
        self.assertFalse(mailbox_common.is_terminal({"status": "CURSOR_ACTIVE"}))

    def test_repository_synchronization(self):
        with tempfile.TemporaryDirectory() as temp:
            base = Path(temp)
            remote = base / "remote.git"
            first = base / "first"
            second = base / "second"
            subprocess.run(["git", "init", "--bare", str(remote)], check=True,
                           stdout=subprocess.DEVNULL)
            subprocess.run(["git", "clone", str(remote), str(first)], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["git", "-C", str(first), "config", "user.email", "test@example.com"], check=True)
            subprocess.run(["git", "-C", str(first), "config", "user.name", "Test"], check=True)
            (first / "one.txt").write_text("one")
            subprocess.run(["git", "-C", str(first), "add", "."], check=True)
            subprocess.run(["git", "-C", str(first), "commit", "-m", "one"], check=True,
                           stdout=subprocess.DEVNULL)
            subprocess.run(["git", "-C", str(first), "branch", "-M", "agent-loop"], check=True)
            subprocess.run(["git", "-C", str(first), "push", "-u", "origin", "agent-loop"], check=True,
                           stdout=subprocess.DEVNULL)
            subprocess.run(["git", "clone", "-b", "agent-loop", str(remote), str(second)], check=True,
                           stdout=subprocess.DEVNULL, stderr=subprocess.DEVNULL)
            subprocess.run(["git", "-C", str(second), "config", "user.email", "test@example.com"], check=True)
            subprocess.run(["git", "-C", str(second), "config", "user.name", "Test"], check=True)
            (second / "two.txt").write_text("two")
            subprocess.run(["git", "-C", str(second), "add", "."], check=True)
            subprocess.run(["git", "-C", str(second), "commit", "-m", "two"], check=True,
                           stdout=subprocess.DEVNULL)
            subprocess.run(["git", "-C", str(second), "push"], check=True,
                           stdout=subprocess.DEVNULL)
            mailbox_common.sync(first)
            self.assertEqual((first / "two.txt").read_text(), "two")

    def test_github_workflows_do_not_execute_agents(self):
        workflow_dir = ROOT / ".github/workflows"
        if workflow_dir.exists():
            text = "\n".join(p.read_text() for p in workflow_dir.glob("*.yml"))
            self.assertNotIn("codex exec", text)
            self.assertNotIn("cursor-agent --print", text)


if __name__ == "__main__":
    unittest.main()
