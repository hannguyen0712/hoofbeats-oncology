#!/bin/bash
# Image context on cancer case reports (scripts/eval_images_multicare.py): MultiCaRe figures of patients with a cancer
# predisposition syndrome, described by Qwen2.5-VL-7B on a local vLLM server; findings checked against the captions,
# and the true syndrome's rank with and without the images. Writes results/images_multicare/.
# First, on a login node (internet), download the captions and the figures (about 3 GB of archives, deleted after):
#   python scripts/eval_images_multicare.py download            (add --half test for the locked test half)
# Then submit from the repo root, with the hoofbeats env active:
#   sbatch --export=ALL,PY=$CONDA_PREFIX/bin/python scripts/sol_images_multicare.sbatch
# The test half (run once, settings as fixed on dev): HALF=test; writes results/images_multicare_test/.
#SBATCH -J onco-mc-images
#SBATCH -p public
#SBATCH -q class
#SBATCH -A class_cse57669240fall2026
#SBATCH -G a100:1
#SBATCH -c 8
#SBATCH --mem=64G
#SBATCH -t 0-04:00:00
#SBATCH -o onco-mc-images-%j.out
set -uo pipefail
cd "$SLURM_SUBMIT_DIR"
PY=${PY:-}
if [ -z "$PY" ] || ! "$PY" -c "import numpy, scipy, pandas, vllm" 2>/dev/null; then
    echo "[mc] give the hoofbeats env's python: sbatch --export=ALL,PY=\$CONDA_PREFIX/bin/python scripts/sol_images_multicare.sbatch"; exit 1
fi
[ -e data/multicare/captions_and_labels.csv ] || { echo "[mc] run 'python scripts/eval_images_multicare.py download' on a login node first"; exit 1; }
export PATH="$(dirname "$PY"):$PATH"
export HF_HOME=${HF_HOME:-/scratch/$USER/hf_cache} HF_HUB_OFFLINE=1 VLLM_USE_FLASHINFER_SAMPLER=0 PYTHONUNBUFFERED=1
MODEL=${MODEL:-Qwen/Qwen2.5-VL-7B-Instruct}
LIMIT=${LIMIT:-150}
HALF=${HALF:-dev}
# a full A100 by default; on a 20 GB slice (-G a100.20gb:1) use MAXLEN=8192 GPU_UTIL=0.95 EAGER=1 (the 7B model's
# weights take about 16 GB, leaving little for the cache)
MAXLEN=${MAXLEN:-16384}
GPU_UTIL=${GPU_UTIL:-0.85}
EXTRA=""
[ "${EAGER:-0}" = "1" ] && EXTRA="--enforce-eager"
vllm serve "$MODEL" --host 127.0.0.1 --port 8000 --max-model-len "$MAXLEN" --gpu-memory-utilization "$GPU_UTIL" \
    --limit-mm-per-prompt '{"image": 4}' $EXTRA > vllm-mc-$SLURM_JOB_ID.log 2>&1 &
VLLM_PID=$!
for i in $(seq 1 120); do curl -s 127.0.0.1:8000/v1/models > /dev/null && break; sleep 5; done
curl -s 127.0.0.1:8000/v1/models > /dev/null || { echo "[mc] vLLM did not start"; tail -30 vllm-mc-$SLURM_JOB_ID.log; exit 1; }
echo "[mc] $MODEL ready"
export VISION_MODEL="$MODEL" VISION_ENDPOINT=http://127.0.0.1:8000/v1/chat/completions VISION_CACHE=results/llm_cache/images
"$PY" scripts/eval_images_multicare.py run --half "$HALF" --limit "$LIMIT" --workers 8
kill $VLLM_PID
