#!/bin/bash
set -eu
cd "$(dirname "$0")/../../../.."
unset OPENAI_API_KEY ANTHROPIC_API_KEY API_KEY SERVED_NAME QUANT
export PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=$PWD/src OPENBLAS_NUM_THREADS=1
out=results/laa/diagnostics
pid=$(cat "$out/judge.pid")
while kill -0 "$pid" 2>/dev/null && [[ $(ps -p "$pid" -o stat=) != Z* ]]; do sleep 15; done
test "$(wc -l < "$out/judgments.jsonl")" = 2685
/home/lgarza3/anaconda3/bin/python -m ci_audit.laa.diagnostics.report > "$out/part1.log"
exec bash src/ci_audit/laa/diagnostics/start.sh smoke
