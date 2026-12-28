"""Run from the project root with PYTHONPATH=src."""

from pathlib import Path
import json, hashlib

D = Path("data/variations_v2")
V = Path("data/vocab_v2")
R = Path("review/v2")


def rows(p):
    return [json.loads(l) for l in Path(p).read_text().splitlines()]


def save(p, v):
    tmp = p.with_suffix(".tmp")
    tmp.write_text(json.dumps(v, indent=2, ensure_ascii=False) + "\n")
    tmp.replace(p)


def sha(t):
    return hashlib.sha256(t.encode()).hexdigest()
