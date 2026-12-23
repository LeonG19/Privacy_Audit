#!/bin/bash
umask 077
exec >>service.log 2>&1
export PYTHONDONTWRITEBYTECODE=1
python live.py
python score_human.py
