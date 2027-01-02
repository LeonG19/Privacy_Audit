#!/bin/bash
set -eu
unset $(compgen -e | grep -Ei "api_?key|access_token|auth_token" || true)
cd "$(dirname "$0")/../../../.."
unset OPENAI_API_KEY ANTHROPIC_API_KEY API_KEY SERVED_NAME QUANT
export PATH="/mnt/lagarza3/envs/vllm-gemma4-cu128/bin:$PATH"
export PYTHONPATH="$PWD/src" HF_HOME=/mnt/lagarza3/hf_cache
export HF_HUB_OFFLINE=1 HF_HUB_DISABLE_IMPLICIT_TOKEN=1 VLLM_USE_FLASHINFER_SAMPLER=0
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export XDG_CACHE_HOME=$PWD/results/laa/round5/cache
exec /home/lgarza3/anaconda3/bin/python -u -m ci_audit.laa.round5.${MODULE:-judge} "$@"
