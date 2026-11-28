#!/usr/bin/env bash
# Terminal Steering Mode - stdlib only, starts instantly, works offline.
#   ./scripts/run_steering.sh -p principal -d cpp_systems --curveball
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PY="$ROOT_DIR/.venv/bin/python"
[ -x "$PY" ] || PY="$(command -v python3)"

exec env -u PYTHONPATH PYTHONPATH="$ROOT_DIR/src" "$PY" -m interview_coach.flow_14_steering_cli "$@"
