#!/bin/bash
set -eu
cd "$(dirname "$0")/.."
unset OPENAI_API_KEY
while tmux has-session -t pairs19b 2>/dev/null; do sleep 4; done
test -f overnight/stages.json
! grep -q STOPPED overnight/STATUS.md || exit 25
python overnight/more.py
python overnight/prep.py
python overnight/live.py --resume
if test -f overnight/report.py; then python overnight/report.py; fi
