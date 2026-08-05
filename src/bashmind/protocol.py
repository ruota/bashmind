from __future__ import annotations

import json
import socket
from pathlib import Path
from typing import Any

_MAX_MESSAGE = 1_048_576


class DaemonUnavailable(ConnectionError):
    pass


def send_request(path: Path, payload: dict[str, Any], timeout: float) -> dict[str, Any]:
    raw = json.dumps(payload, ensure_ascii=False, separators=(",", ":")).encode("utf-8") + b"\n"
    if len(raw) > _MAX_MESSAGE:
        raise ValueError("Richiesta troppo grande")
    sock = socket.socket(socket.AF_UNIX, socket.SOCK_STREAM)
    sock.settimeout(timeout)
    try:
        sock.connect(str(path))
        sock.sendall(raw)
        chunks: list[bytes] = []
        size = 0
        while True:
            part = sock.recv(65536)
            if not part:
                break
            chunks.append(part)
            size += len(part)
            if size > _MAX_MESSAGE:
                raise ValueError("Risposta del daemon troppo grande")
            if b"\n" in part:
                break
    except (FileNotFoundError, ConnectionRefusedError, socket.timeout, OSError) as exc:
        raise DaemonUnavailable(str(exc)) from exc
    finally:
        sock.close()
    data = b"".join(chunks).split(b"\n", 1)[0]
    if not data:
        raise DaemonUnavailable("Il daemon ha chiuso la connessione senza rispondere")
    value = json.loads(data.decode("utf-8"))
    if not isinstance(value, dict):
        raise ValueError("Risposta daemon non valida")
    return value
