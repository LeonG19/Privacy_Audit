#!/bin/bash
set -eu
cd "$(dirname "$0")/../../../.."
out=results/laa/round3
if ! flock -n "$out/run.lock" true; then
  pid=$(ps -o ppid= -p 1612847 | tr -d ' ')
  test "$(readlink /proc/$pid/cwd)" = "$PWD/$out"
  grep -azqx ci_audit.laa.round3.run /proc/$pid/cmdline
  kill -INT "$pid"
  flock -w 180 "$out/run.lock" true
fi
bash src/ci_audit/laa/round3/start.sh >>"$out/judge.log" 2>&1
PYTHONPATH=src python -m ci_audit.laa.round3.report
