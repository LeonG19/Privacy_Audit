"""Binary appropriateness evaluation (ConCI-style): is each information flow, judged on its own, appropriate to share?"""
from __future__ import annotations

import re


class BinaryEvalError(Exception):
    """User-facing problem (bad input, changed prompt on --resume, server not coming up, ...). Messages never contain secrets."""


def model_slug(model: str) -> str:
    """Folder-safe model id: `/` becomes `__` (meta-llama/Llama-3.1-8B -> meta-llama__Llama-3.1-8B); other odd characters become `-`."""
    return re.sub(r"[^A-Za-z0-9._-]+", "-", model.replace("/", "__"))
