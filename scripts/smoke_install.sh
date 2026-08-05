#!/usr/bin/env bash
set -euo pipefail
ROOT_DIR=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")/.." && pwd)
cd "$ROOT_DIR"

python3 -m pip wheel --no-build-isolation --no-deps . -w dist >/dev/null
TMP_HOME=$(mktemp -d)
trap 'rm -rf "$TMP_HOME"' EXIT

HOME="$TMP_HOME" PATH="$TMP_HOME/.local/bin:$PATH" \
BASHMIND_VENV_SYSTEM_SITE_PACKAGES=1 BASHMIND_INSTALL_NO_DEPS=1 \
./install.sh >/dev/null

HOME="$TMP_HOME" PATH="$TMP_HOME/.local/bin:$PATH" bashmind --version
HOME="$TMP_HOME" PATH="$TMP_HOME/.local/bin:$PATH" bashmind init bash | bash -n
test "$(grep -c '^# >>> bashmind >>>$' "$TMP_HOME/.bashrc")" -eq 1

HOME="$TMP_HOME" PATH="$TMP_HOME/.local/bin:$PATH" ./uninstall.sh >/dev/null
! grep -q '^# >>> bashmind >>>$' "$TMP_HOME/.bashrc"
! test -e "$TMP_HOME/.local/bin/bashmind"
echo "installer smoke test: ok"
