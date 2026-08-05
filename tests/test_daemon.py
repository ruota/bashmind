import os
import subprocess
import sys
import tempfile
import time
import unittest
from pathlib import Path

from bashmind.protocol import send_request


class DaemonTests(unittest.TestCase):
    def test_daemon_ping_and_cleanup(self):
        with tempfile.TemporaryDirectory() as tmp:
            socket = Path(tmp) / "runtime/bashmind.sock"
            env = os.environ.copy()
            env.update(
                {
                    "HOME": tmp,
                    "BASHMIND_SOCKET": str(socket),
                    "PYTHONPATH": str(Path(__file__).resolve().parents[1] / "src"),
                }
            )
            proc = subprocess.Popen(
                [sys.executable, "-m", "bashmind.daemon", "run"],
                env=env,
                stdout=subprocess.PIPE,
                stderr=subprocess.PIPE,
                text=True,
            )
            try:
                deadline = time.monotonic() + 5
                while time.monotonic() < deadline and not socket.exists():
                    time.sleep(0.03)
                self.assertTrue(socket.exists(), proc.stderr.read() if proc.poll() is not None else "")
                response = send_request(socket, {"action": "ping"}, 1)
                self.assertTrue(response["pong"])
                self.assertEqual(socket.stat().st_mode & 0o777, 0o600)
            finally:
                proc.terminate()
                proc.wait(timeout=5)
                if proc.stdout:
                    proc.stdout.close()
                if proc.stderr:
                    proc.stderr.close()
            self.assertFalse(socket.exists())


if __name__ == "__main__":
    unittest.main()
