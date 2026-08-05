import os
import shutil
import subprocess
import tempfile
import unittest
from pathlib import Path

from bashmind.config import Config
from bashmind.context import collect_context


class ContextTests(unittest.TestCase):
    def test_context_is_bounded_and_redacted(self):
        with tempfile.TemporaryDirectory(prefix="token=super-secret-") as tmp:
            root = Path(tmp)
            (root / "password=hunter2.txt").write_text("not sent", encoding="utf-8")
            (root / "normal.txt").write_text("contents are never read", encoding="utf-8")
            cfg = Config(directory_entries=1, include_git_context=False)
            data = collect_context(
                cfg,
                cwd=tmp,
                current_line="curl --token abcdefghijklmnop",
                history_text="1 export api_key='very secret value'\n2 git status",
            )
        self.assertNotIn("super-secret", data["cwd"])
        self.assertNotIn("abcdefghijklmnop", data["current_line"])
        self.assertEqual(len(data["directory_entries"]), 1)
        self.assertNotIn("very secret value", " ".join(data["recent_history"]))
        self.assertNotIn("not sent", str(data))

    @unittest.skipUnless(shutil.which("git"), "git non disponibile")
    def test_git_context(self):
        with tempfile.TemporaryDirectory() as tmp:
            subprocess.run(["git", "init", "-b", "main", tmp], check=True, stdout=subprocess.DEVNULL)
            Path(tmp, "changed.txt").write_text("x", encoding="utf-8")
            data = collect_context(Config(include_history=False), cwd=tmp)
        self.assertEqual(data["git"]["branch"], "main")
        self.assertTrue(any("changed.txt" in item for item in data["git"]["changed_files"]))


if __name__ == "__main__":
    unittest.main()
