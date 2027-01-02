#!/bin/bash
# start.sh prepare | run | stop | check
set -eu
for k in $(compgen -e); do case "${k^^}" in *API_KEY*|*APIKEY*|*ACCESS_TOKEN*|*AUTH_TOKEN*) unset "$k";; esac; done
cd "$(dirname "$0")/../../../.."
T=$PWD/results/baselines/test
case "$1" in
  stop)  touch "$T/STOP"; echo "No new runs. In-flight runs finish, then the servers close."; exit;;
  check) cat "$T/status.txt" "$T/estimate.txt" 2>/dev/null; grep -E "ARM STOPPED|Traceback|Error|Finished|Stopped|Replica" "$T/run.log" | grep -v "^Saved" | tail -15; kill -0 "$(cat "$T/pid")" 2>/dev/null && echo "Process alive" || echo "Process not running"; exit;;
esac
unset SERVED_NAME QUANT
export PATH="/mnt/lagarza3/envs/vllm-gemma4-cu128/bin:$PATH"
export PYTHONPATH="$PWD/src" HF_HOME=/mnt/lagarza3/hf_cache
export HF_HUB_OFFLINE=1 HF_HUB_DISABLE_IMPLICIT_TOKEN=1 VLLM_USE_FLASHINFER_SAMPLER=0
export OPENBLAS_NUM_THREADS=1 OMP_NUM_THREADS=1 PYTHONDONTWRITEBYTECODE=1
export XDG_CACHE_HOME=$T/cache
exec /home/lgarza3/anaconda3/bin/python -u "$T/code/${MODULE:-run}.py" "$@"
