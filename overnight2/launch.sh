#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
while ! test -f overnight2/internal/advice.json; do
 if grep -q STOPPED overnight2/STATUS.md; then exit 25; fi
 sleep 3
done
python overnight2/export.py
python overnight2/live.py --resume
if test -f overnight2/report.py; then python overnight2/report.py; fi
