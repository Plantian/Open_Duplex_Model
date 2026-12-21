"""Retry only the NPU model backend using an already installed runtime."""
from __future__ import annotations

import argparse
import hashlib
import json
import re
import shlex
from pathlib import Path


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("--config", type=Path, required=True)
    parser.add_argument("--sid", required=True)
    parser.add_argument("--wheel", type=Path, required=True)
    parser.add_argument("--runtime-env", type=Path, required=True)
    parser.add_argument("--commit", required=True)
    parser.add_argument("--output-root", required=True)
    parser.add_argument("--output", type=Path, required=True)
    args = parser.parse_args()
    if not re.fullmatch(r"[0-9a-f]{40}", args.commit):
        parser.error("commit must be a full source SHA")
    if not (args.runtime_env / "pyvenv.cfg").is_file():
        parser.error("cached runtime must contain pyvenv.cfg")
    config = json.loads(args.config.read_text())
    template = config["job_config"]["job_template_config"]
    template["apt"] = []
    template["env_map"]["TYPING_CUA_SOURCE_COMMIT"] = args.commit
    digest = hashlib.sha256(args.wheel.read_bytes()).hexdigest()
    wheel = shlex.quote(str(args.wheel))
    python = shlex.quote(str(args.runtime_env / "bin/python"))
    template["entrypoint_full_script"] = f'''#!/usr/bin/env bash
set -euo pipefail
export PATH=/usr/local/python3.11.15/bin:$PATH
export LD_LIBRARY_PATH=/usr/local/python3.11.15/lib:${{LD_LIBRARY_PATH:-}}
set +u
source /usr/local/Ascend/ascend-toolkit/set_env.sh
set -u
export OMP_NUM_THREADS=4 MKL_NUM_THREADS=4
export PYTHONPATH={wheel}:${{PYTHONPATH:-}}
OUTPUT_ROOT={shlex.quote(args.output_root)}
OUTPUT_DIR="$OUTPUT_ROOT/${{ARNOLD_TRIAL_ID}}"
mkdir -p "$OUTPUT_DIR"
printf '%s  %s\\n' {digest} {wheel} | sha256sum -c -
{python} -m typing_cua.model_server --model "$MODEL_PATH" --device npu:0 --port 8091 --threads 4 >"$OUTPUT_DIR/model.log" 2>&1
'''
    request = {"sid": args.sid,
               "description": f"Bing live demo model backend; source {args.commit}; cached runtime; no training"}
    for key in ["job_config", "resource_config", "attachments", "options"]:
        request[key] = config[key]
    args.output.write_text(json.dumps(request, ensure_ascii=False, indent=2) + "\n")
    args.output.with_suffix(".sh").write_text(template["entrypoint_full_script"])
    print(args.output)
