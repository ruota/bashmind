from __future__ import annotations

import re
import shutil
import subprocess
from typing import Optional

_CONTROL_CHARS = re.compile(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]")
_DOLLAR_PROMPT = re.compile(r"^\$\s?")

# Intention-changing separators that can smuggle an unrelated second command
# into a single logical line. Multi-step commands the user asks for are joined
# with && by the engine, so a raw ; & | pipe into a shell on its own is a signal.
_SHELL_PIPE_TO_SHELL = re.compile(
    r"\b(?:curl|wget|fetch)\b[^\n|]*\|\s*(?:sudo\s+)?(?:ba|z|fi)?sh\b", re.I
)
_DECODE_EXEC = re.compile(
    r"\b(?:base64|rev|xxd|od)\b[^\n|]*\|\s*(?:ba|z|fi)?sh\b|\beval\s", re.I
)
_HEX_OCTAL = re.compile(r"\b(?:echo|printf)\s+['\"]?[\\$][x\\][0-9a-fA-F]{2}")

# Standalone destructive commands. Unlike the chained check below, these are
# flagged (and therefore blocked) even when they are a single top-level command,
# because executing them could damage the system or data.
_STANDALONE_DESTRUCTIVE = re.compile(
    r"(?:^|[;&|()])\s*(?:sudo\s+)?(?:"
    r"rm\s+-[A-Za-z]*r[A-Za-z]*(?:\s|$)|"  # recursive rm (-r, -rf)
    r"rm\s+--recursive(?:\s|$)|"  # recursive rm (long form)
    r"rm\s+(?:--?[A-Za-z]+\s+)*\/\s*(?:\s|$)|"  # rm ... / (root)
    r"mkfs(?:\.[a-z0-9]+)?\s+|"
    r"dd\b[^\n]*\bof=/dev/(?:sd|nvme|vd)|"
    r"shred\s+|"
    r"git\s+reset\s+--hard\s+|"
    r"git\s+clean\s+[^\n]*-(?:f|force)|"
    r"terraform\s+destroy\b|"
    r"kubectl\s+delete\s+(?:namespace|ns)\b|"
    r"kubeadm\s+reset\b|"
    r"shutdown\b|reboot\b|poweroff\b|halt\b|"
    r":\(\)\s*\{"
    r")",
    re.I,
)

# A destructive command chained after a separator (; | & && or inside $( )),
# i.e. a second, unrelated command smuggled into the line after a separator.
# A destructive command alone at the start is intentionally not flagged here:
# that is a plain (if risky) single command, already handled by the risk layer.
_CHAINED_INJECTION = re.compile(
    r"(?:[;&|]|&&|\()\s*(?:sudo\s+)?(?:rm\b|mkfs(?:\.[a-z0-9]+)?\b|dd\b[^\n]*\bof=/dev/|"
    r"git\s+reset\s+--hard\b|git\s+clean\b[^\n]*-(?:f|force)|:\(\)\s*\{|"
    r"shutdown\b|reboot\b|poweroff\b|halt\b|terraform\s+destroy\b|"
    r"kubectl\s+delete\s+(?:namespace|ns)\b)",
    re.I,
)


def clean_command(text: str) -> str:
    """Normalize raw model text into a single safe logical shell line."""
    value = _CONTROL_CHARS.sub("", text).replace("\r", "")
    lines = [line.strip() for line in value.splitlines() if line.strip()]
    if not lines:
        return ""
    command = " && ".join(lines)
    command = _DOLLAR_PROMPT.sub("", command)
    command = command.strip()
    return command[:8192]


def is_valid_syntax(command: str) -> bool:
    """Return True if the command parses as valid Bash (bash -n)."""
    if not command:
        return False
    bash = shutil.which("bash")
    if not bash:
        return _balanced_basic(command)
    try:
        proc = subprocess.run(
            [bash, "-n"],
            input=command,
            text=True,
            capture_output=True,
            timeout=5,
        )
        return proc.returncode == 0
    except (OSError, subprocess.SubprocessError):
        return _balanced_basic(command)


def _balanced_basic(command: str) -> bool:
    """Fallback quote/paren balancer used when bash is unavailable."""
    in_single = in_double = False
    escaped = False
    depth = 0
    for ch in command:
        if escaped:
            escaped = False
            continue
        if ch == "\\" and not in_single:
            escaped = True
            continue
        if in_single:
            if ch == "'":
                in_single = False
            continue
        if in_double:
            if ch == '"' and not escaped:
                in_double = False
            continue
        if ch == "'":
            in_single = True
        elif ch == '"':
            in_double = True
        elif ch == "(":
            depth += 1
        elif ch == ")":
            depth -= 1
            if depth < 0:
                return False
    return not in_single and not in_double and depth == 0


def injection_reason(command: str) -> Optional[str]:
    """Return a reason if the command tries to inject an unrelated/second command.

    Returns None when the command is a single, self-consistent command. The check is
    intentionally conservative: it flags clear hidden-execution or destructive chaining
    while leaving ordinary pipelines and && chains alone.
    """
    if _SHELL_PIPE_TO_SHELL.search(command):
        return "remote script piped directly into a shell"
    if _DECODE_EXEC.search(command):
        return "encoded/decoded content piped into a shell or eval"
    if _HEX_OCTAL.search(command):
        return "obfuscated payload using escape sequences"
    if _STANDALONE_DESTRUCTIVE.search(command):
        return "destructive command"
    if _CHAINED_INJECTION.search(command):
        return "destructive command chained via separator or substitution"
    return None
