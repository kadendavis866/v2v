#!/usr/bin/env bash
set -euo pipefail

SCRIPT_DIR="$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" >/dev/null 2>&1 && pwd)"
cd "$SCRIPT_DIR"

VENV_DIR=".venv"
MODULE="v2v.app"

if command -v python3 >/dev/null 2>&1; then
  PY=python3
elif command -v python >/dev/null 2>&1; then
  PY=python
else
  exit 1
fi

if [[ ! -d "$VENV_DIR" || ! -f "$VENV_DIR/bin/activate" ]]; then
  echo "Creating virtual environment..."
  "$PY" -m venv "$VENV_DIR"
fi

source "$VENV_DIR/bin/activate"

export PYTHONPATH="$SCRIPT_DIR/src${PYTHONPATH:+:$PYTHONPATH}"

python -m pip install --upgrade "hatchling>=1.25" >/dev/null || true
python -m pip install --upgrade wheel >/dev/null || true

if ! python - <<'PYCHK'
import importlib.util, sys
sys.exit(0 if importlib.util.find_spec("v2v") else 1)
PYCHK
then
  python -m pip install -e .
fi

# add to list as needed
for pkg in numpy pygame simpy; do
  python - <<PYCHK || { echo "Installing $pkg..."; python -m pip install "$pkg"; }
import importlib.util, sys
sys.exit(0 if importlib.util.find_spec("$pkg") else 1)
PYCHK
done

echo "Launching V2V simulation..."
exec python -m "$MODULE" "$@"
