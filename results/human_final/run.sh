#!/bin/bash
umask 077
export PYTHONDONTWRITEBYTECODE=1
exec >>service.log 2>&1
python live.py
if test -f offline.ready; then python merge.py && python score_human.py; fi
