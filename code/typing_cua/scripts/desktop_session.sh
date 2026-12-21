#!/usr/bin/env bash
set -euo pipefail
openbox --sm-disable >"${TMPDIR:-/tmp}/typing-cua-openbox.log" 2>&1 &
desktop_pid=$!
trap 'kill "$desktop_pid" 2>/dev/null || true' EXIT
"$@"
