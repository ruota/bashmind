from __future__ import annotations

import argparse
import json
import os
import signal
import socketserver
import sys
import threading
from pathlib import Path
from typing import Any

from . import __version__
from .config import load_config, pid_path, socket_path
from .engine import Engine

_MAX_MESSAGE = 1_048_576


class _State:
    def __init__(self) -> None:
        self.cfg = load_config()
        self.engine = Engine(self.cfg)
        self.lock = threading.Lock()


_STATE = _State()


class RequestHandler(socketserver.StreamRequestHandler):
    def handle(self) -> None:
        raw = self.rfile.readline(_MAX_MESSAGE + 1)
        if len(raw) > _MAX_MESSAGE:
            self._send({"ok": False, "error": "Richiesta troppo grande"})
            return
        try:
            request = json.loads(raw.decode("utf-8"))
            if not isinstance(request, dict):
                raise ValueError("Richiesta non valida")
            action = str(request.get("action", "suggest"))
            context = request.get("context") or {}
            if not isinstance(context, dict):
                raise ValueError("Contesto non valido")
            if action == "ping":
                self._send({"ok": True, "pong": True, "version": __version__})
            elif action == "explain":
                text = _STATE.engine.explain(str(request.get("command", "")), context)
                self._send({"ok": True, "text": text})
            else:
                suggestion = _STATE.engine.request(action, str(request.get("query", "")), context)
                self._send({"ok": True, "suggestion": suggestion.to_dict()})
        except Exception as exc:  # daemon boundary: always return a controlled error
            self._send({"ok": False, "error": f"{type(exc).__name__}: {exc}"})

    def _send(self, payload: dict[str, Any]) -> None:
        self.wfile.write(json.dumps(payload, ensure_ascii=False).encode("utf-8") + b"\n")


class ThreadedUnixServer(socketserver.ThreadingMixIn, socketserver.UnixStreamServer):
    daemon_threads = True
    allow_reuse_address = True


def _cleanup(sock: Path, pid: Path) -> None:
    for path in (sock, pid):
        try:
            path.unlink()
        except FileNotFoundError:
            pass
        except OSError:
            pass


def run_server() -> int:
    sock = socket_path()
    pid = pid_path()
    sock.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    _cleanup(sock, pid)
    server = ThreadedUnixServer(str(sock), RequestHandler)
    try:
        sock.chmod(0o600)
    except OSError:
        pass
    pid.write_text(str(os.getpid()), encoding="ascii")

    def stop(_signum: int, _frame: Any) -> None:
        threading.Thread(target=server.shutdown, daemon=True).start()

    signal.signal(signal.SIGTERM, stop)
    signal.signal(signal.SIGINT, stop)
    try:
        server.serve_forever(poll_interval=0.25)
    finally:
        server.server_close()
        _cleanup(sock, pid)
    return 0


def main(argv: list[str] | None = None) -> int:
    parser = argparse.ArgumentParser(description="Daemon locale BashMind")
    parser.add_argument("command", nargs="?", default="run", choices=["run"])
    parser.parse_args(argv)
    return run_server()


if __name__ == "__main__":
    sys.exit(main())
