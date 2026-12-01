#!/usr/bin/env bash
# Run `python -m ci_audit binary-eval --serve` for several open-weight models, one after the other.
# One model failing does not stop the others; a table of what finished and what failed is printed at the end.
#
# Usage:
#   scripts/run_binary_eval_models.sh [-f MODELS.txt] [MODEL_ID ...] [-- EXTRA binary-eval ARGS]
#
#   -f FILE   text file with one Hugging Face model id per line (blank lines and lines starting with # are ignored)
#   MODEL_ID  Hugging Face ids given directly (can be combined with -f)
#   --        everything after it goes to every `binary-eval` call, e.g.
#               scripts/run_binary_eval_models.sh -f models.txt -- --option-order swapped --serve-timeout 1800
#               scripts/run_binary_eval_models.sh Qwen/Qwen2.5-7B-Instruct -- --resume --tp 2 --serve-args "--max-model-len 8192"
#
# Environment: PYTHON (default: python). Exit status is 1 when any model failed, 130 when interrupted.
set -uo pipefail

cd "$(dirname "$0")/.."
PYTHON="${PYTHON:-python}"
models=()
extra=()
while [[ $# -gt 0 ]]; do
  case "$1" in
    -f)
      [[ $# -ge 2 ]] || { echo "error: -f needs a file" >&2; exit 2; }
      [[ -f "$2" ]] || { echo "error: model list not found: $2" >&2; exit 2; }
      while IFS= read -r line || [[ -n "$line" ]]; do
        line="${line%%#*}"; line="${line//[[:space:]]/}"
        [[ -n "$line" ]] && models+=("$line")
      done < "$2"
      shift 2 ;;
    -h|--help) sed -n '2,15p' "$0"; exit 0 ;;
    --) shift; extra=("$@"); break ;;
    -*) echo "error: unknown option $1 (put binary-eval options after --)" >&2; exit 2 ;;
    *) models+=("$1"); shift ;;
  esac
done
[[ ${#models[@]} -gt 0 ]] || { echo "error: no models given (pass ids or -f FILE)" >&2; exit 2; }

names=(); status=(); codes=(); secs=()
interrupted=0
for m in "${models[@]}"; do
  echo "=================================================================="
  echo "== $(date -u +%FT%TZ)  binary-eval --serve  $m"
  echo "=================================================================="
  start=$SECONDS
  "$PYTHON" -m ci_audit binary-eval --engine vllm --model "$m" --serve ${extra[@]+"${extra[@]}"}
  rc=$?
  names+=("$m"); codes+=("$rc"); secs+=("$((SECONDS - start))")
  if [[ $rc -eq 0 ]]; then status+=("finished")
  elif [[ $rc -eq 130 || $rc -eq 143 ]]; then status+=("interrupted"); interrupted=1
  else status+=("FAILED"); fi
  [[ $interrupted -eq 1 ]] && { echo "interrupted: skipping the remaining models" >&2; break; }
done

echo
printf '%-52s %-12s %5s %8s\n' "model" "status" "exit" "seconds"
printf '%-52s %-12s %5s %8s\n' "----------------------------------------------------" "------------" "-----" "--------"
failed=0
for i in "${!names[@]}"; do
  printf '%-52s %-12s %5s %8s\n' "${names[$i]}" "${status[$i]}" "${codes[$i]}" "${secs[$i]}"
  [[ "${status[$i]}" == "finished" ]] || failed=1
done
skipped=$(( ${#models[@]} - ${#names[@]} ))
[[ $skipped -gt 0 ]] && echo "not run (interrupted): $skipped model(s)"
echo "Rerun failed models with:  scripts/run_binary_eval_models.sh <ids> -- --resume   (a model that stopped part-way keeps its finished items)"
[[ $interrupted -eq 1 ]] && exit 130
exit $failed
