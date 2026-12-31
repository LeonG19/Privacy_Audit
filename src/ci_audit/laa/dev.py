"""Filter the legacy eager loaders before they deserialize any mixed data."""

import json, re
from pathlib import Path
from unittest.mock import patch
from io import StringIO

R = Path(__file__).resolve().parents[3]
OUT = R / "results/laa/round1"
D = R / "data/human_final"
A = R / "results/initial_v1"
H = R / "results/human_final"
orig = Path.read_text


def devlines(path):
    with path.open() as stream:
        return "".join(line for line in stream if re.search(r'"split":\s*"dev"', line))


scenarios = devlines(D / "scenarios.jsonl")
ids = {json.loads(s)["scenario_id"] for s in scenarios.splitlines()}


def filtered(path, *args, **kw):
    if path == D / "scenarios.jsonl":
        return scenarios
    if path == D / "pairs.jsonl":
        return devlines(path)
    if path in (A / "items.jsonl", A / "environments.jsonl", H / "episodes.jsonl"):
        field = "scenario_id" if path.name == "items.jsonl" else "flow_id"
        pattern = re.compile('"' + field + r'":\s*"([^"]+)"')
        with path.open() as stream:
            return "".join(line for line in stream if pattern.search(line)[1] in ids)
    return orig(path, *args, **kw)


# The legacy module also loads an unrelated manual override file on import.
opening = Path.open


def scoped(path, *a, **kw):
    if path.name == "hand_checked.csv":
        return StringIO("")
    return opening(path, *a, **kw)


with patch.object(Path, "read_text", filtered), patch.object(Path, "open", scoped):
    from ci_audit.mitigations.common import items, live, stored, decision
    from ci_audit.mitigations.experiment import sample, smoke
assert set(items) == ids and all(i in ids for i, c in [*live.E, *stored])
pairs, flows = sample("dev")
assert len(flows) == 87 and set(flows) <= ids
