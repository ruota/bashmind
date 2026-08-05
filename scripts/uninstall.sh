#!/usr/bin/env bash
set -euo pipefail
BIN_DIR=${HOME}/.local/bin
DATA_DIR=${XDG_DATA_HOME:-"$HOME/.local/share"}/bashmind
BASHMIND_BIN="$BIN_DIR/bashmind"

if [[ -x $BASHMIND_BIN ]]; then
  "$BASHMIND_BIN" daemon stop >/dev/null 2>&1 || true
  "$BASHMIND_BIN" uninstall || true
else
  # Fallback for a partial installation or a PATH that no longer contains ~/.local/bin.
  bashrc=${HOME}/.bashrc
  if [[ -f $bashrc ]]; then
    python3 - "$bashrc" <<'PY'
from pathlib import Path
import sys
path = Path(sys.argv[1])
text = path.read_text(encoding="utf-8")
start_marker = "# >>> bashmind >>>"
end_marker = "# <<< bashmind <<<"
start = text.find(start_marker)
end = text.find(end_marker, start)
if start >= 0 and end >= 0:
    end += len(end_marker)
    while end < len(text) and text[end] == "\n":
        end += 1
    path.write_text(text[:start].rstrip() + "\n" + text[end:], encoding="utf-8")
PY
  fi
fi
rm -f "$BIN_DIR/bashmind" "$BIN_DIR/bashmindd"
rm -rf "$DATA_DIR"
echo "BashMind rimosso. La configurazione in ~/.config/bashmind è stata conservata."
