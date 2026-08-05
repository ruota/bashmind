import os
import shutil
import tempfile
import unittest
from pathlib import Path

try:
    import pexpect
except ImportError:  # pragma: no cover - optional developer dependency
    pexpect = None

from bashmind.shell import BASH_INIT


@unittest.skipUnless(pexpect and shutil.which("bash"), "pexpect o bash non disponibile")
class ShellIntegrationTests(unittest.TestCase):
    def _spawn(self, root: Path, fake_script: str | None = None):
        init_file = root / "bashmind-init.sh"
        init_file.write_text(BASH_INIT, encoding="utf-8")
        bin_dir = root / "bin"
        bin_dir.mkdir()
        if fake_script is not None:
            fake = bin_dir / "bashmind"
            fake.write_text(fake_script, encoding="utf-8")
            fake.chmod(0o755)
        env = os.environ.copy()
        env.update({"PATH": f"{bin_dir}:{env['PATH']}", "TERM": "xterm", "HOME": str(root)})
        child = pexpect.spawn(
            shutil.which("bash"),
            ["--noprofile", "--norc", "-i"],
            env=env,
            encoding="utf-8",
            timeout=5,
        )
        child.sendline("PS1='BM> '")
        child.expect_exact("BM> ")
        child.sendline(f"source {init_file}")
        child.expect_exact("BM> ")
        return child

    def test_ctrl_g_inserts_but_does_not_execute(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            marker = root / "suggested-ran"
            fake_script = f'''#!/usr/bin/env bash
case $1 in
  suggest|complete) printf '%s\\n' 'touch {marker}' ;;
  *) exit 2 ;;
esac
'''
            child = self._spawn(root, fake_script)
            try:
                child.sendcontrol("g")
                child.expect_exact("AI> ")
                child.sendline("crea il marker")
                child.expect_exact(f"touch {marker}")
                self.assertFalse(marker.exists(), "il comando non deve partire automaticamente")
                child.sendline("")
                child.expect_exact("BM> ")
                self.assertTrue(marker.exists())
            finally:
                child.close(force=True)

    def test_ctrl_g_completes_a_non_empty_line(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            marker = root / "completed-ran"
            log = root / "calls.log"
            fake_script = f'''#!/usr/bin/env bash
printf '%s\\n' "$*" >> {log}
case $1 in
  complete) printf '%s\\n' 'touch {marker}' ;;
  *) exit 2 ;;
esac
'''
            child = self._spawn(root, fake_script)
            try:
                child.send("git sta")
                child.sendcontrol("g")
                child.expect_exact("AI [git sta]: ")
                child.sendline("")
                child.expect_exact(f"touch {marker}")
                self.assertFalse(marker.exists())
                child.sendline("")
                child.expect_exact("BM> ")
                self.assertTrue(marker.exists())
                self.assertIn("complete --query git sta", log.read_text(encoding="utf-8"))
            finally:
                child.close(force=True)

    def test_fix_uses_last_command_and_exit_status_from_empty_prompt(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            marker = root / "fixed-ran"
            log = root / "calls.log"
            fake_script = f'''#!/usr/bin/env bash
printf '%s|status=%s\\n' "$*" "${{BASHMIND_LAST_STATUS:-}}" >> {log}
case $1 in
  fix) printf '%s\\n' 'touch {marker}' ;;
  *) exit 2 ;;
esac
'''
            child = self._spawn(root, fake_script)
            try:
                child.sendline("false")
                child.expect_exact("BM> ")
                child.sendcontrol("x")
                child.sendcontrol("g")
                child.expect_exact(f"touch {marker}")
                self.assertFalse(marker.exists())
                child.sendline("")
                child.expect_exact("BM> ")
                self.assertTrue(marker.exists())
                call = log.read_text(encoding="utf-8")
                self.assertIn("fix --command false", call)
                self.assertIn("--exit-code 1", call)
                self.assertIn("status=1", call)
            finally:
                child.close(force=True)

    def test_existing_prompt_command_still_sees_original_status(self):
        with tempfile.TemporaryDirectory() as tmp:
            root = Path(tmp)
            child = self._spawn(root)
            try:
                child.sendline("PROMPT_COMMAND='echo HOOK_STATUS=$?'")
                child.expect_exact("HOOK_STATUS=0")
                child.expect_exact("BM> ")
                # Re-source in a fresh shell after setting PROMPT_COMMAND so BashMind wraps it.
                child.sendline("unset __bashmind_initialized; source " + str(root / "bashmind-init.sh"))
                child.expect_exact("HOOK_STATUS=0")
                child.expect_exact("BM> ")
                child.sendline("false")
                child.expect_exact("HOOK_STATUS=1")
                child.expect_exact("BM> ")
            finally:
                child.close(force=True)


if __name__ == "__main__":
    unittest.main()
