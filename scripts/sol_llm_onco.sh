#!/bin/bash
# Sol: start vLLM on this GPU node (127.0.0.1 only), run the oncology Part 4 model run against it, stop the server.
# Run from this repo's root inside a GPU allocation, with the conda env that has vLLM active, e.g.
#   salloc -p public -q class -A class_cse57669240fall2026 -G a100:1 -c 8 --mem=64G -t 0-2
#   bash scripts/sol_llm_onco.sh --set fresh --top 2
# Settings (environment): MODEL, MAX_LEN, SCRIPT (default scripts/llm_part4_onco.py), HF_HOME, HOOFBEATS_PATH (the main hoofbeats repo; default ../hoofbeats).
set -euo pipefail
MODEL=${MODEL:-Qwen/Qwen2.5-7B-Instruct}
MAX_LEN=${MAX_LEN:-16384}
export HF_HOME=${HF_HOME:-/scratch/$USER/hf_cache}
export HF_HUB_OFFLINE=${HF_HUB_OFFLINE:-1}
export VLLM_USE_FLASHINFER_SAMPLER=0
mkdir -p results/sol
PORT=$(python -c 'import socket; s = socket.socket(); s.bind(("127.0.0.1", 0)); print(s.getsockname()[1])')
URL="http://127.0.0.1:$PORT"
LOG="results/sol/vllm-${SLURM_JOB_ID:-local}-$PORT.log"
vllm serve "$MODEL" --host 127.0.0.1 --port "$PORT" --max-model-len "$MAX_LEN" --gpu-memory-utilization 0.85 \
    --seed 0 --generation-config vllm > "$LOG" 2>&1 &
PID=$!
trap 'kill "$PID" 2>/dev/null || true; wait "$PID" 2>/dev/null || true' EXIT
ready() { python -c "import urllib.request; urllib.request.urlopen('$URL/v1/models', timeout=3)" 2>/dev/null; }
for _ in $(seq 1 180); do
    ready && break
    kill -0 "$PID" 2>/dev/null || { echo "[sol] vLLM exited; last lines of $LOG:"; tail -40 "$LOG"; exit 1; }
    sleep 5
done
ready || { echo "[sol] vLLM not ready after 15 minutes; see $LOG"; exit 1; }
echo "[sol] vLLM ready: $MODEL on $URL"
LLM_MODEL="$MODEL" LLM_ENDPOINT="$URL/v1/chat/completions" python "${SCRIPT:-scripts/llm_part4_onco.py}" "$@"
