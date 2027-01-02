#!/bin/bash
set -eu
cd "$(dirname "$0")/../../../.."
d=src/ci_audit/laa/round3
o=results/laa/round3
export PYTHONPATH=$PWD/src PYTHONDONTWRITEBYTECODE=1 OPENBLAS_NUM_THREADS=1
while kill -0 1618339 2>/dev/null || kill -0 1618353 2>/dev/null; do sleep 2; done
bash "$d/start.sh" >>"$o/judge.log" 2>&1
MODULE=act bash "$d/start.sh" pilot >>"$o/pilot.log" 2>&1
