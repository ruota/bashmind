from __future__ import annotations

import re

_SECRET_VALUE = r'''(?:'[^']*'|"[^"]*"|[^\s;&|]+)'''
_PATTERNS: list[tuple[re.Pattern[str], str]] = [
    (re.compile(r"\bsk-[A-Za-z0-9_-]{12,}\b"), "[REDACTED_OPENAI_KEY]"),
    (re.compile(r"\b(?:ghp|gho|ghu|ghs|ghr)_[A-Za-z0-9]{20,}\b"), "[REDACTED_GITHUB_TOKEN]"),
    (re.compile(r"\bgithub_pat_[A-Za-z0-9_]{20,}\b"), "[REDACTED_GITHUB_TOKEN]"),
    (re.compile(r"\bAKIA[0-9A-Z]{16}\b"), "[REDACTED_AWS_KEY]"),
    (re.compile(r"(?i)\bBearer\s+[A-Za-z0-9._~+/=-]{12,}"), "Bearer [REDACTED]"),
    (re.compile(r"(?i)(https?://)([^\s/@:]+):([^\s/@]+)@"), r"\1[REDACTED]:[REDACTED]@"),
    (
        re.compile(
            rf"(?i)(\b(?:export\s+)?(?:password|passwd|pwd|token|secret|api[_-]?key|access[_-]?key)\b\s*[=:]\s*)({_SECRET_VALUE})"
        ),
        r"\1[REDACTED]",
    ),
    (
        re.compile(rf"(?i)(--(?:password|passwd|token|secret|api-key)(?:=|\s+))({_SECRET_VALUE})"),
        r"\1[REDACTED]",
    ),
]

_PRIVATE_KEY = re.compile(
    r"-----BEGIN [A-Z ]*PRIVATE KEY-----.*?-----END [A-Z ]*PRIVATE KEY-----",
    re.DOTALL,
)


def redact(text: str) -> str:
    # Remove terminal control characters while preserving tabs/newlines for parsing.
    text = re.sub(r"[\x00-\x08\x0b\x0c\x0e-\x1f\x7f]", "", text)
    value = _PRIVATE_KEY.sub("[REDACTED_PRIVATE_KEY]", text)
    for pattern, replacement in _PATTERNS:
        value = pattern.sub(replacement, value)
    return value


def clean_history(raw: str, limit: int) -> list[str]:
    result: list[str] = []
    for line in raw.splitlines():
        # Bash history often starts with a numeric index and spaces.
        line = re.sub(r"^\s*\d+\s+", "", line).strip()
        if not line:
            continue
        line = redact(line)[:2000]
        if line not in result:
            result.append(line)
    return result[-max(0, limit) :]
