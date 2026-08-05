#!/usr/bin/env bash
set -euo pipefail

ROOT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
DATA_DIR=${XDG_DATA_HOME:-"$HOME/.local/share"}/bashmind
VENV="$DATA_DIR/venv"
BIN_DIR=${HOME}/.local/bin

command -v python3 >/dev/null 2>&1 || { echo "python3 non trovato" >&2; exit 1; }

venv_args=()
if [[ ${BASHMIND_VENV_SYSTEM_SITE_PACKAGES:-0} == 1 ]]; then
    venv_args+=(--system-site-packages)
fi
python3 -m venv "${venv_args[@]}" "$VENV"

pip_args=()
install_target=$ROOT_DIR
if [[ ${BASHMIND_INSTALL_NO_DEPS:-0} == 1 ]]; then
    pip_args+=(--no-deps --no-build-isolation)
    shopt -s nullglob
    wheels=("$ROOT_DIR"/dist/bashmind_ai-*.whl)
    shopt -u nullglob
    if (( ${#wheels[@]} > 0 )); then
        install_target=${wheels[-1]}
    fi
fi
"$VENV/bin/python" -m pip install --upgrade "${pip_args[@]}" "$install_target"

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
