"""Binary appropriateness evaluation (ConCI-style): is each information flow, judged on its own, appropriate to share?"""
from __future__ import annotations


class BinaryEvalError(Exception):
    """User-facing problem (bad input, changed prompt on --resume, server not coming up, ...). Messages never contain secrets."""
