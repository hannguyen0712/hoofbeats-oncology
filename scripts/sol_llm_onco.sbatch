#!/bin/bash
# Oncology Part 4 model run on Sol. Submit from the repo root: sbatch scripts/sol_llm_onco.sbatch
#SBATCH -J onco-llm
#SBATCH -p public
#SBATCH -q class
#SBATCH -A class_cse57669240fall2026
#SBATCH -G a100:1
#SBATCH -c 8
#SBATCH --mem=64G
#SBATCH -t 0-01:00:00
#SBATCH -o onco-llm-%j.out
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
export PATH="/home/abhure1/.conda/envs/onco/bin:$PATH"
python -c 'import numpy, vllm; print("env ok")'
export HF_HOME=/scratch/$USER/hf_cache
nvidia-smi --query-gpu=name,memory.total --format=csv
bash scripts/sol_llm_onco.sh ${ARGS:---set fresh --top 2}
