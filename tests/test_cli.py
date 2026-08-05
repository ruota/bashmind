import contextlib
import io
import json
import os
import socket
import tempfile
import threading
import unittest
from pathlib import Path
from unittest import mock

from bashmind import cli


class CliTests(unittest.TestCase):
    def test_install_and_uninstall_are_idempotent(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(
            os.environ, {"HOME": tmp}, clear=True
        ):
            bashrc = Path(tmp) / ".bashrc"
            bashrc.write_text("# existing\n", encoding="utf-8")
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(cli.main(["install", "--bashrc", str(bashrc)]), 0)
                self.assertEqual(cli.main(["install", "--bashrc", str(bashrc)]), 0)
            text = bashrc.read_text(encoding="utf-8")
            self.assertEqual(text.count("# >>> bashmind >>>"), 1)
            self.assertIn("# existing", text)
            with contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(cli.main(["uninstall", "--bashrc", str(bashrc)]), 0)
            self.assertNotIn("bashmind", bashrc.read_text(encoding="utf-8").lower())
            self.assertIn("# existing", bashrc.read_text(encoding="utf-8"))

    def test_suggest_through_daemon_keeps_stdout_machine_readable(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(
            os.environ,
            {"HOME": tmp, "BASHMIND_SOCKET": str(Path(tmp) / "daemon.sock")},
            clear=False,
        ):
            socket_path = Path(os.environ["BASHMIND_SOCKET"])
            server = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
            server.bind(str(socket_path))
            server.listen(1)

            def serve():
                connection, _ = server.accept()
                with connection:
                    request = json.loads(connection.recv(65536).split(b"\n", 1)[0])
                    self.assertEqual(request["action"], "suggest")
                    payload = {
                        "ok": True,
                        "suggestion": {
                            "command": "git status",
                            "explanation": "Mostra lo stato Git.",
                            "risk": {"level": "low", "reasons": []},
                            "model": "mock",
                        },
                    }
                    connection.sendall(json.dumps(payload).encode() + b"\n")
                server.close()

            thread = threading.Thread(target=serve, daemon=True)
            thread.start()
            stdout = io.StringIO()
            stderr = io.StringIO()
            with contextlib.redirect_stdout(stdout), contextlib.redirect_stderr(stderr):
                code = cli.main(["suggest", "-q", "stato git", "--cwd", tmp])
            thread.join(timeout=2)
            self.assertFalse(thread.is_alive())
            self.assertEqual(code, 0)
            self.assertEqual(stdout.getvalue(), "git status\n")
            self.assertIn("Mostra lo stato Git", stderr.getvalue())


    def test_daemon_stop_does_not_signal_stale_pid(self):
        with tempfile.TemporaryDirectory() as tmp, mock.patch.dict(
            os.environ,
            {"HOME": tmp, "BASHMIND_SOCKET": str(Path(tmp) / "missing.sock")},
            clear=False,
        ):
            from bashmind.config import pid_path

            pid_path().write_text(str(os.getpid()), encoding="ascii")
            with mock.patch("bashmind.cli.os.kill") as kill, contextlib.redirect_stdout(io.StringIO()):
                self.assertEqual(cli.main(["daemon", "stop"]), 0)
            kill.assert_not_called()
            self.assertFalse(pid_path().exists())

    def test_version_matches_package(self):
        output = io.StringIO()
        with self.assertRaises(SystemExit) as raised, contextlib.redirect_stdout(output):
            cli.main(["--version"])
        self.assertEqual(raised.exception.code, 0)
        self.assertIn("0.2.0", output.getvalue())


if __name__ == "__main__":
    unittest.main()
