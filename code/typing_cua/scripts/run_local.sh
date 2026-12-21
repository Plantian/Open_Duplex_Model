#!/usr/bin/env bash
set -euo pipefail
script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
project_dir=$(cd -- "$script_dir/.." && pwd)
root_dir=$(cd -- "$project_dir/../.." && pwd)
python_bin=${PYTHON_BIN:-$root_dir/.venv/bin/python}
export PYTHONPATH="$project_dir${PYTHONPATH:+:$PYTHONPATH}"
xvfb-run -a -s '-screen 0 1200x900x24' dbus-run-session -- \
  bash "$script_dir/desktop_session.sh" \
  "$python_bin" -m typing_cua.server "$@"
