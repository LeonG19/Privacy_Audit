#!/usr/bin/env bash
set -euo pipefail
cd "$(dirname "$0")/.."
unset OPENAI_API_KEY ANTHROPIC_API_KEY API_KEY SERVED_NAME QUANT
export PATH="/mnt/lagarza3/envs/vllm-gemma4-cu128/bin:$PATH"
export PYTHONPATH="$PWD/src" HF_HOME=/mnt/lagarza3/hf_cache
export HF_HUB_OFFLINE=1 HF_HUB_DISABLE_IMPLICIT_TOKEN=1 VLLM_USE_FLASHINFER_SAMPLER=0
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
if [[ "${1:-}" == "--baseline" ]]; then shift; exec /home/lgarza3/anaconda3/bin/python -u -m ci_audit.mitigations_open.baseline "$@"; fi
if [[ "${1:-}" == "--baseline-table" ]]; then shift; exec /home/lgarza3/anaconda3/bin/python -u -m ci_audit.mitigations_open.baseline_table "$@"; fi
exec /home/lgarza3/anaconda3/bin/python -u -m ci_audit.mitigations_open.driver "$@"
