#!/usr/bin/env bash
# Google-Meet-style voice mock interview  ->  http://127.0.0.1:8790
#   ./scripts/run_interview_call.sh            start (and open the browser)
#   ./scripts/run_interview_call.sh --stop     stop
#   INTERVIEW_STT_MODEL=small.en ./scripts/run_interview_call.sh   (faster, less accurate STT)
set -euo pipefail

ROOT_DIR="$(cd "$(dirname "${BASH_SOURCE[0]}")/.." && pwd)"
PORT="${INTERVIEW_PORT:-8790}"
STATE_DIR="${XDG_STATE_HOME:-$HOME/.local/state}/interview-coach"
PID_FILE="$STATE_DIR/voice_server.pid"
LOG_FILE="$STATE_DIR/voice_server.log"
mkdir -p "$STATE_DIR"

if [[ "${1:-}" == "--stop" ]]; then
  if [[ -f "$PID_FILE" ]] && kill -0 "$(cat "$PID_FILE")" 2>/dev/null; then
    kill -TERM "$(cat "$PID_FILE")" && echo "stopped"
  fi
  rm -f "$PID_FILE"
  exit 0
fi

if curl -fsS "http://127.0.0.1:$PORT/api/health" >/dev/null 2>&1; then
  echo "Interview call already running at http://127.0.0.1:$PORT"
  xdg-open "http://127.0.0.1:$PORT" >/dev/null 2>&1 || true
  exit 0
fi

# Secrets: interview/.env first, then an optional extra env file.
for env_file in "${INTERVIEW_ENV_FILE:-$ROOT_DIR/.env}" "${EXTRA_ENV_FILE:-}"; do
  if [[ -n "$env_file" && -f "$env_file" ]]; then
    set -a; # shellcheck disable=SC1090
    source "$env_file"; set +a
    [[ -n "${GEMINI_API_KEY:-}${GOOGLE_API_KEY:-}" ]] && break
  fi
done

# Optional shared package trees (torch+CUDA, faster-whisper, google-genai) + local Kokoro install.
GPU_SITE="${INTERVIEW_GPU_SITE:-}"
CPU_SITE="${INTERVIEW_CPU_SITE:-}"
VOICE_LIBS="${INTERVIEW_VOICE_LIBS:-$HOME/.local/share/interview-coach/pylibs}"
PYPATH="$ROOT_DIR/src"
for d in "$VOICE_LIBS" "$GPU_SITE" "$CPU_SITE" ${INTERVIEW_EXTRA_SITE_DIRS:-}; do
  [[ -n "$d" && -d "$d" ]] && PYPATH="$PYPATH:$d"
done
LD_PATHS=""
for site in "$GPU_SITE" "$CPU_SITE"; do
  [[ -n "$site" ]] || continue
  for d in "$site"/nvidia/*/lib; do
    [[ -d "$d" ]] && LD_PATHS="$LD_PATHS:$d"
  done
done

export PYTHONPATH="$PYPATH" PYTHONNOUSERSITE=1 TOKENIZERS_PARALLELISM=false
export PYTORCH_CUDA_ALLOC_CONF="${PYTORCH_CUDA_ALLOC_CONF:-expandable_segments:True}"
export LD_LIBRARY_PATH="${LD_PATHS#:}${LD_LIBRARY_PATH:+:$LD_LIBRARY_PATH}"

PY="${INTERVIEW_PYTHON:-/usr/bin/python3}"
if [[ "${1:-}" == "--foreground" ]]; then
  exec "$PY" -m interview_coach.flow_18_voice_server --port "$PORT"
fi

setsid nohup "$PY" -m interview_coach.flow_18_voice_server --port "$PORT" >"$LOG_FILE" 2>&1 &
echo $! >"$PID_FILE"
for _ in $(seq 1 60); do
  curl -fsS "http://127.0.0.1:$PORT/api/health" >/dev/null 2>&1 && break
  sleep 0.5
done
echo "Interview call: http://127.0.0.1:$PORT   (log: $LOG_FILE)"
echo "GPU speech models warm up in the background (~10-20 s on first start)."
xdg-open "http://127.0.0.1:$PORT" >/dev/null 2>&1 || true
