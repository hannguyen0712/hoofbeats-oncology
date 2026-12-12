#!/bin/bash
# Language-model-only referral baseline on Sol. Submit from the repo root:
#   sbatch scripts/sol_llm_referral_onco.sbatch                      # dev notes
#   ARGS="--half fresh" sbatch scripts/sol_llm_referral_onco.sbatch  # the fresh notes (the model is not tuned on them)
#   ARGS="--half fresh --criteria --masked keep" sbatch scripts/sol_llm_referral_onco.sbatch   # criteria, same input as the system
#   MODEL=Qwen/Qwen2.5-32B-Instruct-AWQ ARGS="--half fresh --criteria --masked keep" sbatch -t 0-06:00:00 scripts/sol_llm_referral_onco.sbatch
#     (a stronger model; download it once on a login node first, since the run is offline:
#      HF_HOME=/scratch/$USER/hf_cache huggingface-cli download Qwen/Qwen2.5-32B-Instruct-AWQ)
#SBATCH -J onco-llm-referral
#SBATCH -p public
#SBATCH -q class
#SBATCH -A class_cse57669240fall2026
#SBATCH -G a100:1
#SBATCH -c 8
#SBATCH --mem=64G
#SBATCH -t 0-02:00:00
#SBATCH -o onco-llm-referral-%j.out
set -euo pipefail
cd "$SLURM_SUBMIT_DIR"
export PATH="${ONCO_ENV_BIN:-/home/abhure1/.conda/envs/onco/bin}:$PATH"
python -c 'import numpy, vllm; print("env ok")'
export HF_HOME=/scratch/$USER/hf_cache
nvidia-smi --query-gpu=name,memory.total --format=csv
SCRIPT=scripts/llm_referral_onco.py bash scripts/sol_llm_onco.sh ${ARGS:---half dev}
