from __future__ import annotations

import argparse
import json
import os
import shutil
import signal
import subprocess
import sys
import time
from pathlib import Path
from typing import Any

from . import __version__
from .config import (
    Config,
    config_path,
    ensure_default_config,
    load_config,
    log_path,
    pid_path,
    socket_path,
)
from .context import collect_context
from .engine import Engine
from .protocol import DaemonUnavailable, send_request
from .shell import BASH_INIT

_RESET = "\033[0m"
_DIM = "\033[2m"
_YELLOW = "\033[33m"
_RED = "\033[31m"
_MAGENTA = "\033[35m"
_GREEN = "\033[32m"


def _tty(text: str, color: str = "") -> str:
    return f"{color}{text}{_RESET}" if sys.stderr.isatty() and color else text


def _error(message: str) -> None:
    print(_tty(f"bashmind: {message}", _RED), file=sys.stderr)


def _start_daemon() -> bool:
    sock = socket_path()
    if sock.exists():
        try:
            pong = send_request(sock, {"action": "ping"}, 0.35)
            return bool(pong.get("pong"))
        except Exception:
            try:
                sock.unlink()
            except OSError:
                pass
    log_file = log_path().open("ab", buffering=0)
    try:
        subprocess.Popen(
            [sys.executable, "-m", "bashmind.daemon", "run"],
            stdin=subprocess.DEVNULL,
            stdout=log_file,
            stderr=log_file,
            start_new_session=True,
            close_fds=True,
        )
    except OSError:
        return False
    finally:
        log_file.close()
    deadline = time.monotonic() + 2.5
    while time.monotonic() < deadline:
        if sock.exists():
            try:
                pong = send_request(sock, {"action": "ping"}, 0.25)
                if pong.get("pong"):
                    return True
            except Exception:
                pass
        time.sleep(0.04)
    return False


def _call(payload: dict[str, Any], cfg: Config) -> dict[str, Any]:
    if cfg.daemon_enabled:
        try:
            return send_request(socket_path(), payload, cfg.timeout_seconds + 2)
        except DaemonUnavailable:
            if _start_daemon():
                try:
                    return send_request(socket_path(), payload, cfg.timeout_seconds + 2)
                except DaemonUnavailable:
                    pass
    engine = Engine(cfg)
    action = str(payload.get("action", "suggest"))
    if action == "explain":
        return {"ok": True, "text": engine.explain(str(payload.get("command", "")), payload.get("context") or {})}
    suggestion = engine.request(action, str(payload.get("query", "")), payload.get("context") or {})
    return {"ok": True, "suggestion": suggestion.to_dict()}


def _context_from_args(args: argparse.Namespace, cfg: Config) -> dict[str, Any]:
    history = getattr(args, "history", None)
    if history is None:
        history = os.environ.get("BASHMIND_HISTORY", "")
    exit_code = getattr(args, "exit_code", None)
    if exit_code is None and os.environ.get("BASHMIND_LAST_STATUS", "").lstrip("-").isdigit():
        exit_code = int(os.environ["BASHMIND_LAST_STATUS"])
    return collect_context(
        cfg,
        current_line=getattr(args, "current_line", "") or "",
        point=getattr(args, "point", None),
        history_text=history or "",
        last_exit_code=exit_code,
        cwd=getattr(args, "cwd", None),
    )


def _render_metadata(data: dict[str, Any]) -> None:
    explanation = str(data.get("explanation", "")).strip()
    risk = data.get("risk") or {}
    level = str(risk.get("level", "low"))
    reasons = risk.get("reasons") or []
    color = {"low": _GREEN, "medium": _YELLOW, "high": _RED, "critical": _MAGENTA}.get(level, "")
    if explanation:
        print(_tty(f"↳ {explanation}", _DIM), file=sys.stderr)
    if level != "low":
        suffix = f": {', '.join(map(str, reasons))}" if reasons else ""
        print(_tty(f"⚠ rischio {level}{suffix}", color), file=sys.stderr)
        print(_tty("  Il comando è stato solo inserito: controllalo prima di premere Invio.", _DIM), file=sys.stderr)


def _suggest(args: argparse.Namespace, action: str) -> int:
    cfg = load_config()
    query = args.query
    if not query and not sys.stdin.isatty():
        query = sys.stdin.read().strip()
    if action == "fix":
        command = args.command.strip()
        query = f"Correggi questo comando Bash: {command}"
        if args.exit_code is not None:
            query += f". Ultimo exit status: {args.exit_code}."
    if not query:
        _error("specifica una richiesta con --query")
        return 2
    context = _context_from_args(args, cfg)
    payload = {"action": action, "query": query, "context": context}
    try:
        result = _call(payload, cfg)
    except Exception as exc:
        _error(str(exc))
        return 1
    if not result.get("ok"):
        _error(str(result.get("error", "errore sconosciuto")))
        return 1
    suggestion = result.get("suggestion") or {}
    if args.json:
        print(json.dumps(suggestion, ensure_ascii=False, indent=2))
    else:
        _render_metadata(suggestion)
        print(str(suggestion.get("command", "")))
    return 0


def _explain(args: argparse.Namespace) -> int:
    cfg = load_config()
    context = _context_from_args(args, cfg)
    try:
        result = _call({"action": "explain", "command": args.command, "context": context}, cfg)
    except Exception as exc:
        _error(str(exc))
        return 1
    if not result.get("ok"):
        _error(str(result.get("error", "errore sconosciuto")))
        return 1
    print(str(result.get("text", "")))
    return 0


def _daemon_ping(timeout: float = 0.8) -> bool:
    try:
        result = send_request(socket_path(), {"action": "ping"}, timeout)
        return bool(result.get("ok") and result.get("pong"))
    except Exception:
        return False


def _remove_stale_daemon_files() -> None:
    for path in (socket_path(), pid_path()):
        try:
            path.unlink()
        except FileNotFoundError:
            pass
        except OSError:
            pass


def _daemon_command(args: argparse.Namespace) -> int:
    if args.daemon_action == "start":
        if _start_daemon():
            print(f"daemon attivo: {socket_path()}")
            return 0
        _error(f"impossibile avviare il daemon; controlla {log_path()}")
        return 1
    if args.daemon_action == "status":
        if _daemon_ping():
            print(f"attivo (pid {pid_path().read_text().strip() if pid_path().exists() else '?'})")
            return 0
        print("non attivo")
        return 1
    if args.daemon_action == "stop":
        # Never signal a PID from a stale file: first prove that our Unix socket answers.
        if not _daemon_ping():
            _remove_stale_daemon_files()
            print("daemon non attivo")
            return 0
        try:
            pid = int(pid_path().read_text(encoding="ascii").strip())
            os.kill(pid, signal.SIGTERM)
        except (FileNotFoundError, ValueError, ProcessLookupError):
            _remove_stale_daemon_files()
            print("daemon non attivo")
            return 0
        except PermissionError as exc:
            _error(str(exc))
            return 1
        deadline = time.monotonic() + 1.5
        while time.monotonic() < deadline:
            if not pid_path().exists() and not socket_path().exists():
                break
            time.sleep(0.05)
        print("daemon arrestato")
        return 0
    return 2


def _install(args: argparse.Namespace) -> int:
    bashrc = Path(args.bashrc).expanduser()
    start = "# >>> bashmind >>>"
    end = "# <<< bashmind <<<"
    block = f"{start}\n# AI Bash command assistant (Ctrl-G)\neval \"$(bashmind init bash)\"\n{end}\n"
    existing = bashrc.read_text(encoding="utf-8") if bashrc.exists() else ""
    if start in existing:
        print(f"integrazione già presente in {bashrc}")
        return 0
    bashrc.parent.mkdir(parents=True, exist_ok=True)
    separator = "" if not existing or existing.endswith("\n") else "\n"
    with bashrc.open("a", encoding="utf-8") as fh:
        fh.write(separator + "\n" + block)
    ensure_default_config()
    print(f"integrazione aggiunta a {bashrc}")
    print("esegui: source ~/.bashrc")
    return 0


def _uninstall(args: argparse.Namespace) -> int:
    bashrc = Path(args.bashrc).expanduser()
    if not bashrc.exists():
        return 0
    text = bashrc.read_text(encoding="utf-8")
    start = text.find("# >>> bashmind >>>")
    end_marker = "# <<< bashmind <<<"
    end = text.find(end_marker, start)
    if start >= 0 and end >= 0:
        end += len(end_marker)
        while end < len(text) and text[end] == "\n":
            end += 1
        bashrc.write_text(text[:start].rstrip() + "\n" + text[end:], encoding="utf-8")
        print(f"integrazione rimossa da {bashrc}")
    return 0


def _bash_major_version() -> int:
    bash = shutil.which("bash")
    if not bash:
        return 0
    try:
        output = subprocess.check_output([bash, "-c", "printf %s \"$BASH_VERSINFO\""], text=True, timeout=1)
        return int(output.strip())
    except (OSError, ValueError, subprocess.SubprocessError):
        return 0


def _doctor(_args: argparse.Namespace) -> int:
    cfg = load_config()
    bash_major = _bash_major_version()
    checks = [
        ("Python >= 3.10", sys.version_info >= (3, 10), sys.version.split()[0]),
        ("Bash disponibile", shutil.which("bash") is not None, shutil.which("bash") or "non trovato"),
        ("Bash >= 4", bash_major >= 4, str(bash_major) if bash_major else "non rilevato"),
        ("OPENAI_API_KEY", bool(os.environ.get("OPENAI_API_KEY")), "impostata" if os.environ.get("OPENAI_API_KEY") else "mancante"),
        ("Modello", True, cfg.model),
        ("Config", True, str(config_path())),
    ]
    failed = False
    for name, ok, detail in checks:
        mark = "✓" if ok else "✗"
        color = _GREEN if ok else _RED
        print(f"{_tty(mark, color)} {name}: {detail}")
        failed |= not ok
    try:
        from openai import OpenAI
        import importlib.metadata

        _ = OpenAI
        try:
            sdk_version = importlib.metadata.version("openai")
        except importlib.metadata.PackageNotFoundError:
            sdk_version = "installato"
        print(f"{_tty('✓', _GREEN)} openai SDK: {sdk_version}")
    except (ImportError, AttributeError):
        print(f"{_tty('✗', _RED)} openai SDK: non installato")
        failed = True
    return 1 if failed else 0


def build_parser() -> argparse.ArgumentParser:
    parser = argparse.ArgumentParser(prog="bashmind", description="AI a bassa latenza dentro Bash")
    parser.add_argument("--version", action="version", version=f"%(prog)s {__version__}")
    sub = parser.add_subparsers(dest="subcommand", required=True)

    common = argparse.ArgumentParser(add_help=False)
    common.add_argument("--current-line", default="")
    common.add_argument("--point", type=int)
    common.add_argument("--history")
    common.add_argument("--cwd")
    common.add_argument("--exit-code", type=int)
    common.add_argument("--json", action="store_true")

    suggest = sub.add_parser("suggest", parents=[common], help="genera o completa un comando")
    suggest.add_argument("--query", "-q")
    suggest.set_defaults(func=lambda a: _suggest(a, "suggest"))

    complete = sub.add_parser("complete", parents=[common], help="completa un comando parziale")
    complete.add_argument("--query", "-q")
    complete.set_defaults(func=lambda a: _suggest(a, "complete"))

    fix = sub.add_parser("fix", parents=[common], help="prova a correggere un comando")
    fix.add_argument("--command", "-c", required=True)
    fix.add_argument("--query", default=None, help=argparse.SUPPRESS)
    fix.set_defaults(func=lambda a: _suggest(a, "fix"))

    explain = sub.add_parser("explain", parents=[common], help="spiega un comando")
    explain.add_argument("--command", "-c", required=True)
    explain.set_defaults(func=_explain)

    init = sub.add_parser("init", help="stampa l'integrazione shell")
    init.add_argument("shell", choices=["bash"])
    init.set_defaults(func=lambda _a: (print(BASH_INIT, end=""), 0)[1])

    install = sub.add_parser("install", help="aggiunge BashMind a .bashrc")
    install.add_argument("--bashrc", default="~/.bashrc")
    install.set_defaults(func=_install)

    uninstall = sub.add_parser("uninstall", help="rimuove BashMind da .bashrc")
    uninstall.add_argument("--bashrc", default="~/.bashrc")
    uninstall.set_defaults(func=_uninstall)

    config = sub.add_parser("config", help="gestisce la configurazione")
    config.add_argument("action", choices=["init", "path", "show"])

    def config_cmd(a: argparse.Namespace) -> int:
        if a.action == "init":
            print(ensure_default_config())
        elif a.action == "path":
            print(config_path())
        else:
            path = ensure_default_config()
            print(path.read_text(encoding="utf-8"), end="")
        return 0

    config.set_defaults(func=config_cmd)

    daemon = sub.add_parser("daemon", help="gestisce il daemon locale")
    daemon.add_argument("daemon_action", choices=["start", "stop", "status"])
    daemon.set_defaults(func=_daemon_command)

    doctor = sub.add_parser("doctor", help="controlla l'installazione")
    doctor.set_defaults(func=_doctor)
    return parser


def main(argv: list[str] | None = None) -> int:
    parser = build_parser()
    args = parser.parse_args(argv)
    return int(args.func(args))


if __name__ == "__main__":
    raise SystemExit(main())
