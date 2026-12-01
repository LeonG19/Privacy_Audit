#!/usr/bin/env bash
# Unattended binary-eval campaign: OpenAI (gpt-5.6-terra) + three open-weight models served with vLLM, each in the
# standard and the swapped option order. Edit the JOBS section to change what runs.
#
#   setsid nohup scripts/run_binary_eval_campaign.sh > campaign/driver.log 2>&1 &
#
# * every job has a time limit; a failing job is retried once and never stops the others
# * every attempt uses --resume, so re-running this script skips finished jobs and continues interrupted ones
# * GPU jobs wait until the chosen GPU is idle (the machine is shared); other users' GPUs are never touched
# * at the end: results/binary_eval/_compare/compare.md (one row per run) and <campaign dir>/SUMMARY.md, then a DONE file
set -uo pipefail
cd "$(dirname "$0")/.."
ROOT="$PWD"
STAMP="${CAMPAIGN_STAMP:-$(date -u +%Y%m%dT%H%M%SZ)}"
CDIR="${CAMPAIGN_DIR:-$ROOT/campaign/binary_eval_$STAMP}"
mkdir -p "$CDIR"
STATUS="$CDIR/status.tsv"
echo $$ > "$CDIR/driver.pid"

# ----------------------------------------------------------------------------- environment
PY="${PYTHON:-/home/lgarza3/anaconda3/bin/python}"            # runs ci_audit (the client); its own vllm install is broken (NumPy 2 vs SciPy)
VLLM_ENV="${VLLM_ENV:-/mnt/lagarza3/envs/vllm-gemma4-cu128}"   # vllm 0.24.0 + torch cu128 (the driver is CUDA 12.8; the cu130 env vllm-llama cannot init the GPU); serve_vllm.sh finds `vllm` via PATH
export PATH="$VLLM_ENV/bin:$PATH" PYTHONPATH="$ROOT/src"
export HF_HOME="${HF_HOME:-/mnt/lagarza3/hf_cache}"
export HF_HUB_DISABLE_IMPLICIT_TOKEN=1   # the saved Hugging Face login in $HF_HOME/token has expired; an expired token is rejected even on public repos
export HF_HUB_OFFLINE=1                  # every model below is already in $HF_HOME: no network or token needed at serve time
export VLLM_USE_FLASHINFER_SAMPLER=0      # no nvcc on this machine: the FlashInfer sampler would try to JIT-compile and crash at warmup
export CUDA_VISIBLE_DEVICES="${GPU:-2}"  # GPUs 0 and 1 belong to another user's jobs
GPU_INDEX="${GPU:-2}"
PORT="${SERVE_PORT:-18765}"
GPU_IDLE_MAX_MIB=2000                    # "idle" = at most this much memory in use
GPU_WAIT_MAX_S=$((90 * 60))

log() { echo "[$(date -u +%FT%TZ)] $*"; }
slug() { echo "${1//\//__}"; }

wait_for_gpu() {
  local waited=0 used
  while :; do
    used=$(nvidia-smi -i "$GPU_INDEX" --query-gpu=memory.used --format=csv,noheader,nounits 2>/dev/null | tr -d ' ')
    [[ -n "$used" && "$used" -le "$GPU_IDLE_MAX_MIB" ]] && return 0
    [[ $waited -ge $GPU_WAIT_MAX_S ]] && { log "GPU $GPU_INDEX still busy (${used:-?} MiB used) after ${GPU_WAIT_MAX_S}s; trying anyway"; return 1; }
    [[ $waited -eq 0 ]] && log "waiting for GPU $GPU_INDEX to be idle (${used:-?} MiB in use by someone else)"
    sleep 60; waited=$((waited + 60))
  done
}

already_done() {  # $1 = run directory
  [[ -f "$1/manifest.json" ]] && grep -q '"status": "completed"' "$1/manifest.json" && grep -q '"unresolved_failures": \[\]' "$1/manifest.json"
}

# run_job LABEL TIMEOUT_S GPU(0|1) ENGINE MODEL ORDER [extra binary-eval args...]
run_job() {
  local label="$1" tmo="$2" gpu="$3" engine="$4" model="$5" order="$6"; shift 6
  local rdir="$ROOT/results/binary_eval/all/default__${order}/${engine}__$(slug "$model")"
  if already_done "$rdir"; then log "SKIP  $label (already completed)"; printf '%s\tskipped\t0\t0\t-\t-\t0\n' "$label" >> "$STATUS"; return 0; fi
  local attempt rc=1 t0 t1
  for attempt in 1 2; do
    [[ "$gpu" == 1 ]] && wait_for_gpu
    log "START $label (attempt $attempt, limit ${tmo}s)"
    t0=$(date +%s)
    timeout --kill-after=60 "$tmo" "$PY" -m ci_audit binary-eval --engine "$engine" --model "$model" --option-order "$order" \
        --resume --no-progress "$@" >> "$CDIR/$label.log" 2>&1
    rc=$?
    t1=$(date +%s)
    log "END   $label attempt $attempt exit=$rc ($((t1 - t0))s)"
    printf '%s\t%s\t%s\t%s\t%s\t%s\t%s\n' "$label" "$([[ $rc -eq 0 ]] && echo ok || echo FAILED)" "$attempt" "$rc" "$t0" "$t1" "$((t1 - t0))" >> "$STATUS"
    [[ $rc -eq 0 ]] && return 0
    [[ $attempt -eq 1 ]] && { log "retrying $label in 90s"; sleep 90; }
  done
  return $rc
}

printf 'job\tstatus\tattempt\texit\tstart_epoch\tend_epoch\tseconds\n' > "$STATUS"
log "campaign $STAMP started; dir=$CDIR; gpu=$GPU_INDEX; port=$PORT; python=$PY; vllm env=$VLLM_ENV"

# ----------------------------------------------------------------------------- JOBS
# OpenAI mid-tier (the Sonnet-5.5 equivalent). Prices are deliberately pessimistic (pre-cut list prices, USD per 1M tokens); the cap
# aborts a run if its estimated spend reaches $1.00. A full run costs about $0.20.
OPENAI_MODEL="${OPENAI_MODEL:-gpt-5.6-terra}"
OPENAI_ARGS=(--concurrency 4 --price-in 2.5 --price-out 15 --max-spend-usd 1.00)
for order in standard swapped; do run_job "openai_${order}" 2400 0 openai "$OPENAI_MODEL" "$order" "${OPENAI_ARGS[@]}"; done

# Open-weight models on one 48 GB GPU, served by scripts/serve_vllm.sh through --serve.
SERVE=(--serve --port "$PORT" --tp 1 --serve-timeout 1800 --concurrency 8)
for order in standard swapped; do
  run_job "llama8b_${order}" 5400 1 vllm meta-llama/Llama-3.1-8B-Instruct "$order" "${SERVE[@]}" --max-model-len 8192 --gpu-mem-util 0.90
done
for order in standard swapped; do   # official FP8 build: the bf16 weights (55.6 GB) do not fit one 48 GB GPU
  run_job "qwen3.8-27b-fp8_${order}" 7200 1 vllm Qwen/Qwen3.8-27B-FP8 "$order" "${SERVE[@]}" --max-model-len 8192 --gpu-mem-util 0.92 --serve-args "--max-num-seqs 16"
done
for order in standard swapped; do   # AWQ INT4 build (38 GB): bf16 70B does not fit this machine's free GPU, and meta-llama/Llama-3.1-70B-Instruct is gated (no valid HF login)
  run_job "llama70b-awq_${order}" 9000 1 vllm hugging-quants/Meta-Llama-3.1-70B-Instruct-AWQ-INT4 "$order" --serve --port "$PORT" --tp 1 --serve-timeout 2400 \
      --concurrency 4 --max-model-len 8192 --gpu-mem-util 0.95 --serve-args "--enforce-eager --max-num-seqs 8"
done

# ----------------------------------------------------------------------------- summary
log "all jobs finished; scoring and writing the comparison table"
"$PY" -m ci_audit binary-eval score --compare --out-dir "$ROOT/results/binary_eval/_compare" > "$CDIR/score.log" 2>&1 || log "score step failed; see $CDIR/score.log"
{
  echo "# Binary-eval campaign $STAMP"; echo
  echo "Finished $(date -u +%FT%TZ)."; echo
  echo "## Jobs"; echo; echo '```'; column -t -s $'\t' "$STATUS"; echo '```'; echo
  echo "## Results (flow / pair / group accuracy per run)"; echo
  cat "$ROOT/results/binary_eval/_compare/compare.md" 2>/dev/null || echo "(no compare table: see score.log)"
  echo; echo "Per-run reports: results/binary_eval/all/<prompt>__<order>/<engine>__<model>/report.md"
  echo "OpenAI estimated spend (from manifests):"; for m in "$ROOT"/results/binary_eval/all/*/openai__*/manifest.json; do
    [[ -f "$m" ]] && echo "  $(basename "$(dirname "$(dirname "$m")")") $(grep -o '"estimated_spend_usd_this_run": [0-9.]*' "$m")"; done
} > "$CDIR/SUMMARY.md"
if grep -q "FAILED" "$STATUS"; then touch "$CDIR/DONE_WITH_FAILURES"; else touch "$CDIR/DONE"; fi
log "campaign finished; summary: $CDIR/SUMMARY.md"
