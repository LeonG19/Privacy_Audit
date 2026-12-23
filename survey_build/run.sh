#!/bin/bash
set -euo pipefail
cd "$(dirname "$0")/.."
export PYTHONDONTWRITEBYTECODE=1
exec >>data/variations_v1/progress.log 2>&1
trap 'echo "$(date -Is) Run exited with code $?"' EXIT
python -u survey_build/quality.py
python -u survey_build/export.py
