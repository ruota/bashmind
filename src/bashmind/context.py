from __future__ import annotations

import os
import platform
import shutil
import subprocess
from pathlib import Path
from typing import Any

from .config import Config
from .redact import clean_history, redact

_KNOWN_TOOLS = (
    "git",
    "docker",
    "podman",
    "kubectl",
    "helm",
    "python",
    "python3",
    "node",
    "npm",
    "pnpm",
    "yarn",
    "go",
    "cargo",
    "rg",
    "fd",
    "fzf",
    "jq",
    "curl",
    "wget",
    "make",
    "cmake",
)


def _run(args: list[str], cwd: Path, timeout: float = 0.35) -> str | None:
    try:
        proc = subprocess.run(
            args,
            cwd=cwd,
            text=True,
            stdout=subprocess.PIPE,
            stderr=subprocess.DEVNULL,
            timeout=timeout,
            check=False,
            env={**os.environ, "LC_ALL": "C"},
        )
    except (OSError, subprocess.TimeoutExpired):
        return None
    if proc.returncode != 0:
        return None
    return proc.stdout.strip()


def _directory_entries(cwd: Path, limit: int) -> list[str]:
    entries: list[str] = []
    try:
        for item in sorted(cwd.iterdir(), key=lambda p: (not p.is_dir(), p.name.lower())):
            suffix = "/" if item.is_dir() else ""
            entries.append(redact(item.name) + suffix)
            if len(entries) >= limit:
                break
    except (OSError, PermissionError):
        return []
    return entries


def _git_context(cwd: Path) -> dict[str, Any] | None:
    root = _run(["git", "rev-parse", "--show-toplevel"], cwd)
    if not root:
        return None
    branch = _run(["git", "branch", "--show-current"], cwd) or "detached"
    porcelain = _run(["git", "status", "--porcelain=v1", "--untracked-files=normal"], cwd)
    changed = [] if porcelain is None else porcelain.splitlines()[:20]
    remotes = _run(["git", "remote"], cwd)
    return {
        "root": redact(root),
        "branch": branch,
        "changed_files": [redact(line) for line in changed],
        "remotes": [] if not remotes else remotes.splitlines()[:10],
    }


def collect_context(
    cfg: Config,
    *,
    current_line: str = "",
    point: int | None = None,
    history_text: str = "",
    last_exit_code: int | None = None,
    cwd: str | None = None,
) -> dict[str, Any]:
    current_dir = Path(cwd or os.getcwd()).expanduser().resolve()
    data: dict[str, Any] = {
        "os": {
            "system": platform.system(),
            "release": platform.release(),
            "machine": platform.machine(),
        },
        "shell": os.environ.get("SHELL", "bash"),
        "cwd": redact(str(current_dir)),
        "current_line": redact(current_line)[:12000],
        "cursor_position": point,
        "last_exit_code": last_exit_code,
        "available_tools": [name for name in _KNOWN_TOOLS if shutil.which(name)],
    }
    if cfg.include_directory_listing:
        data["directory_entries"] = _directory_entries(current_dir, cfg.directory_entries)
    if cfg.include_history and history_text:
        data["recent_history"] = clean_history(history_text, cfg.history_lines)
    if cfg.include_git_context and shutil.which("git"):
        git = _git_context(current_dir)
        if git:
            data["git"] = git
    return data
