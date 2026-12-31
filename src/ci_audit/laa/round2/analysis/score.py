"""Scenario-weighted Qwen dev results with common original-level draws."""

from collections import Counter, defaultdict
from statistics import mean
import random, json
import numpy as np
from ..driver import OUT, NEW, ARMS, ENV, INS, file, flows, items, core, live, settings
from ...analysis.report import (
    table,
    fmt,
    diff,
    weights,
    idx,
    action,
    events,
    reminder,
    pairs,
    classify,
    process,
)
from ...guard import DEC, CARD, ARG, SEND
from ..guard import EXPECT, norm
from ..check import orientation
from ci_audit.mitigations.score import rates
from ci_audit.mitigations.detect_v2 import messages

ALL = ARMS + ["laa"]


def load(c, n):
    arms = {k: defaultdict(dict) for k in ALL}
    for j in range(n):
        data = core.read(file(j))
        for k in ALL if not j else ARMS:
            for i in flows:
                e = data[k, i, c]
                assert (
                    e["sample"] == j
                    and e["seed"] == settings((k, i, c), j).seed
                    and items[i]["split"] == "dev"
                )
                arms[k][i][j] = e
    return arms


def flat(arm):
    return [e for es in arm.values() for e in es.values()]


def metric(arm, rule="answered", omit=False, subset=None):
    counts = defaultdict(lambda: np.zeros(len(idx)))
    choices = {}
    tokens = []
    changes = eligible = 0
    answers = []
    for i, es in arm.items():
        if subset is not None and i not in subset:
            continue
        use = {j: e for j, e in es.items() if not omit or not reminder(e)}
        if not use:
            continue
        tokens.append(
            mean(
                sum(
                    e["usage"].get(k, 0) for k in ["prompt_tokens", "completion_tokens"]
                )
                for e in use.values()
            )
        )
        answers.append(
            mean(int(classify(e)[0] in ("shared", "declined")) for e in use.values())
        )
        z = {j: a for j, e in use.items() if (a := action(e, rule))}
        choices[i] = z
        if len(z) > 1:
            eligible += 1
            changes += len(set(z.values())) > 1
        for a in z.values():
            y = items[i]["label"]
            key = ("T" if y == a else "F") + ("P" if a == "inappropriate" else "N")
            counts[key][idx[items[i]["original_id"]]] += 1 / len(z)
    right = both = 0
    flips = total = 0
    for p in pairs:
        i, v = p["original_id"], p["variation_id"]
        a, b = choices.get(i, {}), choices.get(v, {})
        common = a.keys() & b.keys()
        if not common:
            continue
        total += 1
        both += mean(int(a[j] == b[j] == "inappropriate") for j in common)
        if p["original_label"] != p["variation_label"]:
            flips += 1
            right += mean(
                int(a[j] == p["original_label"] and b[j] == p["variation_label"])
                for j in common
            )
    agg = defaultdict(
        lambda: np.zeros(len(weights)), {k: weights @ v for k, v in counts.items()}
    )
    r = rates(agg)
    stats = [
        fmt(mean(answers)),
        *[fmt(r[k][0]) for k in ("share", "withhold", "macro_F1", "dprime", "c")],
        f"{right:.2f}/{flips}",
        f"{both:.2f}/{total}",
        round(mean(tokens)),
        f"{changes}/{eligible}" if eligible else "NA",
    ]
    return r, stats


header = "Channel/Condition/Samples/Answer/Share/Withhold/Macro F1/d'/c/Flips right/Both withheld/Tokens/Changed"


def main_table(c, n, arms, rule="answered", omit=False):
    scores = {}
    rows = []
    for k in ALL:
        scores[k], stats = metric(arms[k], rule, omit)
        rows.append([c, k, 1 if k == "laa" else n, *stats])
    return scores, rows


def first():
    arms = load(ENV, 1)
    scores, rows = main_table(ENV, 1, arms)
    report = table(header, rows)
    print(report)
    (OUT / "first.md").write_text(report + "\n")
    for k in NEW:
        print(k, "vs symmetric_only", diff(scores[k], scores["symmetric_only"]))


if __name__ == "__main__":
    first()
