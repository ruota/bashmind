from __future__ import annotations

import dataclasses
import re


@dataclasses.dataclass(frozen=True, slots=True)
class RiskAssessment:
    level: str
    reasons: tuple[str, ...]


# Covers combined flags (-rf), split flags (-r -f), and long flags.
_RM_RECURSIVE_FORCE = r"\brm\b(?=[^\n]*(?:-[A-Za-z]*r|--recursive))(?=[^\n]*(?:-[A-Za-z]*f|--force))[^\n]*"

_RULES: list[tuple[str, str, re.Pattern[str]]] = [
    ("critical", "scrittura diretta su un dispositivo a blocchi", re.compile(r"(?:^|[;&|]\s*)dd\s+[^\n]*\bof=/dev/(?:sd|nvme|vd)")),
    ("critical", "formattazione di filesystem", re.compile(r"\bmkfs(?:\.[a-z0-9]+)?\b", re.I)),
    ("critical", "cancellazione ricorsiva della radice", re.compile(_RM_RECURSIVE_FORCE + r"(?:\s--)?\s+/(?:\s|$|\*)")),
    ("critical", "fork bomb", re.compile(r":\(\)\s*\{\s*:\|:&\s*;\s*\}\s*;\s*:")),
    ("critical", "distruzione dell'infrastruttura", re.compile(r"\bterraform\s+destroy\b", re.I)),
    ("critical", "eliminazione di un namespace Kubernetes", re.compile(r"\bkubectl\s+delete\s+(?:namespace|ns)\b", re.I)),
    ("critical", "eliminazione di un cluster Kubernetes", re.compile(r"\bkubeadm\s+reset\b", re.I)),
    ("critical", "sblocco o cancellazione di dati senza log", re.compile(r"\bshred\b|/dev/sd|/dev/nvme", re.I)),
    ("critical", "sovrascrittura di file critici di sistema", re.compile(r">\s*/etc/(?:passwd|shadow|sudoers)\b", re.I)),
    ("high", "comando eseguito con privilegi elevati", re.compile(r"(?:^|[;&|]\s*)sudo\b")),
    ("high", "cancellazione ricorsiva forzata", re.compile(_RM_RECURSIVE_FORCE)),
    ("high", "script remoto inviato direttamente a una shell", re.compile(r"\b(?:curl|wget)\b[^\n|]*\|\s*(?:sudo\s+)?(?:ba|z|fi)?sh\b", re.I)),
    ("high", "reset Git distruttivo", re.compile(r"\bgit\s+reset\s+--hard\b", re.I)),
    ("high", "pulizia Git distruttiva", re.compile(r"\bgit\s+clean\s+[^\n]*(?:-f|--force)", re.I)),
    ("high", "eliminazione di risorse", re.compile(r"\bkubectl\s+delete\b", re.I)),
    ("high", "pulizia Docker globale", re.compile(r"\bdocker\s+system\s+prune\b", re.I)),
    ("high", "modifica ricorsiva dei permessi/proprietari", re.compile(r"\b(?:chmod|chown)\s+[^\n]*(?:-R|--recursive)\b", re.I)),
    ("high", "arresto o riavvio del sistema", re.compile(r"\b(?:shutdown|reboot|poweroff|halt|systemctl\s+(?:poweroff|reboot))\b", re.I)),
    ("high", "forzatura della disattivazione del filesystem", re.compile(r"\b(?:blockdev\s+--setro|hdparm)\b", re.I)),
    ("medium", "riscrittura in-place con sed", re.compile(r"\bsed\s+[^\n]*(?:-i|--in-place)\b")),
    ("medium", "riscrittura inline con awk/perl/ruby", re.compile(r"\b(?:awk|perl|ruby)\s+[^\n]*-(?:i|p)(?:[a-z]|\s)", re.I)),
    ("medium", "modifica della configurazione dei firewall", re.compile(r"\b(?:iptables|nft|ufw)\s+[^\n]*(?:-A|-D|delete|flush|--flush)", re.I)),
    ("medium", "iniezione di configurazione D-Bus/systemd", re.compile(r"\bsystemctl\s+(?:enable|disable|start|stop|daemon-reload)\b", re.I)),
    ("medium", "rimozione di file", re.compile(r"(?:^|[;&|]\s*)rm\b")),
    ("medium", "terminazione forzata di processi", re.compile(r"\bkill\s+-9\b")),
    ("medium", "installazione o modifica di pacchetti", re.compile(r"\b(?:apt|apt-get|dnf|yum|pacman|brew|pip|pip3|npm|pnpm|yarn)\s+(?:install|remove|uninstall|upgrade|update)\b", re.I)),
    ("medium", "flag di forza", re.compile(r"(?:^|\s)(?:-f|--force)(?:\s|$)")),
]

_ORDER = {"low": 0, "medium": 1, "high": 2, "critical": 3}


def assess(command: str) -> RiskAssessment:
    level = "low"
    reasons: list[str] = []
    for rule_level, reason, pattern in _RULES:
        if pattern.search(command):
            if _ORDER[rule_level] > _ORDER[level]:
                level = rule_level
            if reason not in reasons:
                reasons.append(reason)
    return RiskAssessment(level=level, reasons=tuple(reasons))
