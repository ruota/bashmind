#!/usr/bin/env bash
set -euo pipefail
BIN_DIR=${HOME}/.local/bin
DATA_DIR=${XDG_DATA_HOME:-"$HOME/.local/share"}/bashmind
if command -v bashmind >/dev/null 2>&1; then
  bashmind daemon stop >/dev/null 2>&1 || true
  bashmind uninstall || true
fi
rm -f "$BIN_DIR/bashmind" "$BIN_DIR/bashmindd"
rm -rf "$DATA_DIR"
echo "BashMind rimosso. La configurazione in ~/.config/bashmind è stata conservata."
