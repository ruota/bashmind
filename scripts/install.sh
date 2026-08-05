#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
DATA_DIR=${XDG_DATA_HOME:-"$HOME/.local/share"}/bashmind
VENV="$DATA_DIR/venv"
BIN_DIR=${HOME}/.local/bin

command -v python3 >/dev/null 2>&1 || { echo "python3 non trovato" >&2; exit 1; }
python3 -m venv "$VENV"
"$VENV/bin/python" -m pip install "$ROOT_DIR"
mkdir -p "$BIN_DIR"
ln -sf "$VENV/bin/bashmind" "$BIN_DIR/bashmind"
ln -sf "$VENV/bin/bashmindd" "$BIN_DIR/bashmindd"

case ":$PATH:" in
  *":$BIN_DIR:"*) ;;
  *) echo "Nota: aggiungi $BIN_DIR al PATH." ;;
esac

"$BIN_DIR/bashmind" install
cat <<'MSG'

Installazione completata.
1. Esporta la chiave: export OPENAI_API_KEY='...'
2. Ricarica Bash: source ~/.bashrc
3. Premi Ctrl-G in una riga di comando.
MSG
