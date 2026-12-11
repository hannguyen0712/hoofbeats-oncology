#!/bin/bash
# Image check on Sol: the kind check, the consensus of 3 descriptions and the cancer and body-part filter
# (onco/images.py) with a real vision model, Qwen2.5-VL-7B on a local vLLM server. Uses the Carney complex example's
# figure, described in the section it belongs to and in a wrong one. Prints what each step kept and dropped.
# Submit from the repo root, with the hoofbeats env active:
#   sbatch --export=ALL,PY=$CONDA_PREFIX/bin/python scripts/sol_image_consensus.sbatch
#SBATCH -J onco-images
#SBATCH -p public
#SBATCH -q class
#SBATCH -A class_cse57669240fall2026
#SBATCH -G a100:1
#SBATCH -c 8
#SBATCH --mem=64G
#SBATCH -t 0-01:00:00
#SBATCH -o onco-images-%j.out
set -uo pipefail
cd "$SLURM_SUBMIT_DIR"
PY=${PY:-}
if [ -z "$PY" ] || ! "$PY" -c "import numpy, scipy, vllm" 2>/dev/null; then
    echo "[images] give the hoofbeats env's python: sbatch --export=ALL,PY=\$CONDA_PREFIX/bin/python scripts/sol_image_consensus.sbatch"; exit 1
fi
export PATH="$(dirname "$PY"):$PATH"
export HF_HOME=${HF_HOME:-/scratch/$USER/hf_cache} HF_HUB_OFFLINE=1 VLLM_USE_FLASHINFER_SAMPLER=0
MODEL=${MODEL:-Qwen/Qwen2.5-VL-7B-Instruct}
vllm serve "$MODEL" --host 127.0.0.1 --port 8000 --max-model-len 16384 --gpu-memory-utilization 0.85 \
    --limit-mm-per-prompt '{"image": 4}' > vllm-images-$SLURM_JOB_ID.log 2>&1 &
VLLM_PID=$!
for i in $(seq 1 120); do curl -s 127.0.0.1:8000/v1/models > /dev/null && break; sleep 5; done
curl -s 127.0.0.1:8000/v1/models > /dev/null || { echo "[images] vLLM did not start"; tail -30 vllm-images-$SLURM_JOB_ID.log; exit 1; }
echo "[images] $MODEL ready"
export VISION_MODEL="$MODEL" VISION_ENDPOINT=http://127.0.0.1:8000/v1/chat/completions VISION_CACHE=results/llm_cache_images
"$PY" - <<'EOF'
import json
from pathlib import Path
from onco.engine import Engine
from onco import images as im
from onco.reader import extractor
e = Engine(log=lambda *a: None)
ext = extractor("data/kb/hp.obo")
llm = im.vision_model()
assert llm is not None, "no vision model"
ex = json.load(open("examples/published/carney_complex.json"))
img = [{"path": str(Path("examples/published") / x["path"]), "modality": "", "when": "current"} for x in ex["images"]]
leading = ["OMIM:160980", "OMIM:171400", "OMIM:131100"]          # Carney complex 1, MEN2A, MEN1
for sec, region in (("skin", ""), ("scan", ""), ("scan", "heart"), ("pathology", "")):
    items = im.checklist(e.r, sec, leading, region=region)
    res = im.describe(llm, sec, [dict(x, modality=im.SECTIONS[sec]["modalities"][0]) for x in img], items=items)
    print(f"\n=== section {sec}" + (f", region {region}" if region else ""))
    if res.error:
        print("not described:", res.error)
        continue
    pres, absn, _ = im.findings(res, lambda t: ext.findings(t, source="image"), e.ont, region)
    print(f"descriptions: {1 + len(res.samples)}, kept when {res.agree[0]} of {res.agree[1]} agree")
    print("present:", [e.ont.name(t) for t in pres])
    print("absent:", [e.ont.name(t) for t in absn])
    print("dropped (kind of image or place):", [e.ont.name(t) for t in res.dropped])
    print("first description:\n" + res.text[:800])
EOF
kill $VLLM_PID
