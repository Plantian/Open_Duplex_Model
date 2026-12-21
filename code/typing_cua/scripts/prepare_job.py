"""Render a reviewable single-910B job from the user's reference configuration."""
from __future__ import annotations

import argparse
import copy
import hashlib
import json
import re
import shlex
from pathlib import Path


def build(reference, wheel: Path, commit: str, output_root: str):
    if not re.fullmatch(r"[0-9a-f]{40}", commit):
        raise ValueError("a full source commit is required")
    config = copy.deepcopy(reference.get("request_config", reference))
    for attachment in config.get("attachments", []):
        if attachment.get("seed_job_attachment", {}).get("is_seed_critical_job"):
            raise ValueError("critical reference requires separate review")
    config.pop("request_context", None)
    config["name"] = "[duplex]typing_qwen35_4b_cua_debug"
    config["description"] = f"Typed incremental prefill + OK commit; Qwen3.5-4B; source {commit}; no training"
    template = config["job_config"]["job_template_config"]
    template.pop("git_repo", None)
    template["apt"] = ["xvfb", "openbox", "dbus-x11", "x11-utils", "fonts-noto-cjk",
                       "libnss3", "libasound2", "libgbm1", "libatk-bridge2.0-0", "libgtk-3-0"]
    envs = template.setdefault("env_map", {})
    envs.update({"MODEL_PATH": "/mnt/bn/toutiao-arnold-hl/ymc/model/Qwen3.5-4B",
                 "HF_HUB_OFFLINE": "1", "TRANSFORMERS_OFFLINE": "1",
                 "TOKENIZERS_PARALLELISM": "false", "ASCEND_RT_VISIBLE_DEVICES": "0",
                 "CUDA_VISIBLE_DEVICES": "-1", "TYPING_CUA_SOURCE_COMMIT": commit})
    if envs.get("http_proxy"):
        envs["TYPING_CUA_BROWSER_PROXY"] = envs["http_proxy"]
    digest = hashlib.sha256(wheel.read_bytes()).hexdigest()
    wheel_arg = shlex.quote(str(wheel))
    output_arg = shlex.quote(output_root)
    # Commands and model parameters are visible in the platform config; no runtime code patches.
    template["entrypoint_full_script"] = f'''#!/usr/bin/env bash
set -euo pipefail
export PATH=/usr/local/python3.11.15/bin:$PATH
export LD_LIBRARY_PATH=/usr/local/python3.11.15/lib:${{LD_LIBRARY_PATH:-}}
set +u
source /usr/local/Ascend/ascend-toolkit/set_env.sh
set -u
OUTPUT_ROOT={output_arg}
OUTPUT_DIR="$OUTPUT_ROOT/${{ARNOLD_TRIAL_ID:-local}}"
mkdir -p "$OUTPUT_DIR"
printf '%s  %s\\n' {shlex.quote(digest)} {wheel_arg} | sha256sum -c -
python3 -m venv --system-site-packages "$OUTPUT_DIR/venv"
PYTHON_BIN="$OUTPUT_DIR/venv/bin/python"
"$PYTHON_BIN" -m pip install --no-cache-dir {shlex.quote(str(wheel) + '[cua]')} transformers==5.12.1 'numpy<2'
"$PYTHON_BIN" -m playwright install chromium
"$PYTHON_BIN" -m typing_cua.model_server --model "$MODEL_PATH" --device npu:0 --port 8091 >"$OUTPUT_DIR/model.log" 2>&1 &
model_pid=$!
trap 'kill "$model_pid" 2>/dev/null || true' EXIT
ready=false
for attempt in $(seq 1 180); do
  if curl --noproxy '*' --fail --silent http://127.0.0.1:8091/health > /dev/null; then ready=true; break; fi
  if ! kill -0 "$model_pid" 2>/dev/null; then tail -60 "$OUTPUT_DIR/model.log"; exit 1; fi
  sleep 2
done
if [[ "$ready" != true ]]; then tail -60 "$OUTPUT_DIR/model.log"; exit 1; fi
xvfb-run -a -s '-screen 0 1200x900x24' dbus-run-session -- bash -c 'openbox --sm-disable >"$1/openbox.log" 2>&1 & shift; exec "$@"' _ "$OUTPUT_DIR" \\
  "$PYTHON_BIN" -m typing_cua.server --model-url http://127.0.0.1:8091/v1 --model-name Qwen3.5-4B \\
  --driver cua --search-engine baidu --port 8080 --output-dir "$OUTPUT_DIR"
'''
    for option in config.get("options", []):
        if option.get("kind") == "debug":
            option["debug_options"] = {"enable_debug_mode": False, "tools": ["vscode"]}
    roles = config["resource_config"]["arnold_resource_config"]["roles"]
    if len(roles) != 1 or roles[0]["gpu"] != 1 or roles[0]["num"] != 1:
        raise ValueError("expected the verified single-card reference")
    return config


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--reference", type=Path, required=True)
    parser.add_argument("--wheel", type=Path, required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--output-root", default="/mnt/bn/toutiao-arnold-hl/ymc/infer_results/duplex_typing/debug")
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    config = build(json.loads(args.reference.read_text()), args.wheel, args.commit, args.output_root)
    args.output.parent.mkdir(parents=True, exist_ok=True)
    args.output.write_text(json.dumps(config, ensure_ascii=False, indent=2) + "\n")
    print(args.output)
