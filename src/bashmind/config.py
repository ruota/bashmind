from __future__ import annotations

import dataclasses
import os
from pathlib import Path
from typing import Any

try:
    import tomllib
except ModuleNotFoundError:  # pragma: no cover - Python 3.10 only
    import tomli as tomllib  # type: ignore[no-redef]


@dataclasses.dataclass(slots=True)
class Config:
    model: str = "gpt-5-nano"
    reasoning_effort: str = "minimal"
    timeout_seconds: float = 15.0
    max_output_tokens: int = 1024
    history_lines: int = 12
    directory_entries: int = 35
    include_history: bool = True
    include_directory_listing: bool = True
    include_git_context: bool = True
    daemon_enabled: bool = True
    api_base: str | None = None


def _home() -> Path:
    return Path(os.environ.get("HOME") or Path.home())


def config_dir() -> Path:
    root = Path(os.environ.get("XDG_CONFIG_HOME") or (_home() / ".config"))
    return root / "bashmind"


def config_path() -> Path:
    return config_dir() / "config.toml"


def runtime_dir() -> Path:
    xdg_runtime = os.environ.get("XDG_RUNTIME_DIR")
    if xdg_runtime:
        base = Path(xdg_runtime)
    else:
        base = Path(os.environ.get("XDG_CACHE_HOME") or (_home() / ".cache"))
    path = base / "bashmind"
    path.mkdir(parents=True, exist_ok=True, mode=0o700)
    try:
        path.chmod(0o700)
    except OSError:
        pass
    return path


def socket_path() -> Path:
    override = os.environ.get("BASHMIND_SOCKET")
    return Path(override).expanduser() if override else runtime_dir() / "bashmind.sock"


def pid_path() -> Path:
    return runtime_dir() / "bashmind.pid"


def log_path() -> Path:
    return runtime_dir() / "bashmind.log"


def _coerce(current: Any, new: Any) -> Any:
    if isinstance(current, bool):
        if isinstance(new, bool):
            return new
        if isinstance(new, str):
            return new.strip().lower() in {"1", "true", "yes", "on"}
    if isinstance(current, int) and not isinstance(current, bool):
        return int(new)
    if isinstance(current, float):
        return float(new)
    if current is None:
        return None if new in (None, "", "null") else str(new)
    return str(new)


def load_config() -> Config:
    cfg = Config()
    path = config_path()
    if path.exists():
        with path.open("rb") as fh:
            data = tomllib.load(fh)
        section = data.get("bashmind", data)
        for field in dataclasses.fields(cfg):
            if field.name in section:
                setattr(cfg, field.name, _coerce(getattr(cfg, field.name), section[field.name]))

    env_map = {
        "BASHMIND_MODEL": "model",
        "BASHMIND_REASONING_EFFORT": "reasoning_effort",
        "BASHMIND_TIMEOUT": "timeout_seconds",
        "BASHMIND_MAX_OUTPUT_TOKENS": "max_output_tokens",
        "BASHMIND_HISTORY_LINES": "history_lines",
        "BASHMIND_DAEMON": "daemon_enabled",
        "OPENAI_BASE_URL": "api_base",
    }
    for env_name, field_name in env_map.items():
        if env_name in os.environ:
            setattr(cfg, field_name, _coerce(getattr(cfg, field_name), os.environ[env_name]))
    # Keep malformed or extreme values from making the shell widget unusable.
    cfg.model = cfg.model.strip() or "gpt-5-nano"
    cfg.reasoning_effort = cfg.reasoning_effort.strip().lower()
    if cfg.reasoning_effort not in {"", "none", "minimal", "low", "medium", "high", "xhigh", "max"}:
        raise ValueError(f"reasoning_effort non valido: {cfg.reasoning_effort}")
    cfg.timeout_seconds = min(max(cfg.timeout_seconds, 1.0), 120.0)
    cfg.max_output_tokens = min(max(cfg.max_output_tokens, 64), 2048)
    cfg.history_lines = min(max(cfg.history_lines, 0), 100)
    cfg.directory_entries = min(max(cfg.directory_entries, 0), 250)
    return cfg


def default_config_text() -> str:
    return """# BashMind configuration\n[bashmind]\nmodel = \"gpt-5-nano\"\nreasoning_effort = \"minimal\"\ntimeout_seconds = 15.0\nmax_output_tokens = 1024\nhistory_lines = 12\ndirectory_entries = 35\ninclude_history = true\ninclude_directory_listing = true\ninclude_git_context = true\ndaemon_enabled = true\n# api_base = \"https://api.openai.com/v1\"\n"""


def ensure_default_config(force: bool = False) -> Path:
    path = config_path()
    path.parent.mkdir(parents=True, exist_ok=True, mode=0o700)
    if force or not path.exists():
        path.write_text(default_config_text(), encoding="utf-8")
        try:
            path.chmod(0o600)
        except OSError:
            pass
    return path
