#!/usr/bin/env bash
set -euo pipefail
# Run after installing the built typing-cua wheel and desktop dependencies in the task image.
MODEL_PATH=${MODEL_PATH:-/mnt/bn/toutiao-arnold-hl/ymc/model/Qwen3.5-4B}
MODEL_PORT=${MODEL_PORT:-8091}
WEB_PORT=${WEB_PORT:-8080}
OUTPUT_DIR=${OUTPUT_DIR:-/mnt/bn/toutiao-arnold-hl/ymc/infer_results/duplex_typing/first_run}
PYTHON_BIN=${PYTHON_BIN:-python3}
script_dir=$(cd -- "$(dirname -- "${BASH_SOURCE[0]}")" && pwd)
mkdir -p "$OUTPUT_DIR"
export HF_HUB_OFFLINE=1 TRANSFORMERS_OFFLINE=1 TOKENIZERS_PARALLELISM=false
export ASCEND_RT_VISIBLE_DEVICES=${ASCEND_RT_VISIBLE_DEVICES:-0}
export CUDA_VISIBLE_DEVICES=-1
"$PYTHON_BIN" -m typing_cua.model_server --model "$MODEL_PATH" --device npu:0 \
  --port "$MODEL_PORT" >"$OUTPUT_DIR/model.log" 2>&1 &
model_pid=$!
trap 'kill "$model_pid" 2>/dev/null || true' EXIT
ready=false
for attempt in $(seq 1 180); do
  if curl --noproxy '*' --fail --silent "http://127.0.0.1:$MODEL_PORT/health" >/dev/null; then
    ready=true
    break
  fi
  if ! kill -0 "$model_pid" 2>/dev/null; then
    tail -60 "$OUTPUT_DIR/model.log"
    exit 1
  fi
  sleep 2
done
if [[ "$ready" != true ]]; then
  tail -60 "$OUTPUT_DIR/model.log"
  exit 1
fi
xvfb-run -a -s '-screen 0 1200x900x24' dbus-run-session -- \
  bash "$script_dir/desktop_session.sh" \
  "$PYTHON_BIN" -m typing_cua.server --model-url "http://127.0.0.1:$MODEL_PORT/v1" \
  --model-name Qwen3.5-4B --driver cua --search-engine baidu --port "$WEB_PORT" \
  --output-dir "$OUTPUT_DIR"
