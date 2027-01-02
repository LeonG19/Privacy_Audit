"""Replay the registered mix on saved dev votes only."""

import csv
import hashlib
import io
from collections import Counter
from pathlib import Path

import numpy as np

from ..round3.report import ARMS, OUT, agent, m, old, read_new, score, t

DEST = OUT.parent / "round4"
PRIVATE = Path.home() / "laa_private/labels_dev_relabel_part1.csv"
DIGEST = "6d29332b56c0753c35b22f7d9c515afe459bc6b0b8c5cd68c0a2758ef4841390"
DRAWS = ["draw42", *ARMS]
KEYS = [t.YES, t.NO, "balanced"]


def new_labels():
    raw = PRIVATE.read_bytes()
    if hashlib.sha256(raw).hexdigest() != DIGEST:
        raise ValueError("Private CSV hash mismatch. Stop.")
    labels = {}
    for row in csv.DictReader(io.StringIO(raw.decode("utf-8-sig"))):
        i = row["scenario_id"]
        if i in t.flows:
            if i in labels:
                raise ValueError("Duplicate dev row")
            labels[i] = row["label"]
    if Counter(labels.values()) != {t.YES: 43, t.NO: 22, "unsure": 22}:
        raise ValueError("Unexpected dev counts")
    return {i: {"label": y} for i, y in labels.items() if y != "unsure"}


def replay():
    saved = {**old.read_judges(), **read_new()}
    results = {}
    for arm in DRAWS:
        source = "J_precedent" if arm == "draw42" else arm
        pred = {}
        for i in t.flows:
            votes = [
                m.parse(e["answer"])[0]
                for (k, j, n, swap), e in saved.items()
                if j == i and ((k == source and n < 3) or (k == "J_full" and n < 2))
            ]
            if len(votes) != 5 or None in votes:
                raise ValueError("Missing or unparsed saved vote")
            pred[i] = (m.majority(votes), votes.count(t.YES) / 5)
        results[arm] = pred
    return results


def table(labels, predictions, baseline):
    study = m.Study(list(labels), labels)
    base = agent(study, baseline)[0]
    rows = {"symmetric_only": base}
    for arm, pred in predictions.items():
        rows[arm] = study.stats(pred)[0]
    avg = rows["Mean 42 to 46"] = {
        k: np.mean([rows[f"draw{n}"][k] for n in range(42, 47)], axis=0)
        for k in KEYS
    }
    lines = ["| Arm | Share | Withhold | Average | Δ share [95%] | Δ withhold [95%] | Δ average [95%] |",
             "|---|---:|---:|---:|---:|---:|---:|"]
    for arm, row in rows.items():
        cells = [arm, *[f"{100*row[k][0]:.1f}" for k in KEYS]]
        for k in KEYS:
            delta = 100 * (row[k] - base[k])
            lo, hi = np.nanpercentile(delta[1:], [2.5, 97.5])
            cells.append(f"{delta[0]:+.1f} [{lo:+.1f}, {hi:+.1f}]" if row is not base else "")
        lines.append("| " + " | ".join(cells) + " |")
    gap = 100 * (rows["shuffled"]["balanced"][0] - avg["balanced"][0])
    lines.append(f"\nShuffling changed the average by {gap:+.1f} points.")
    if abs(gap) <= 3:
        lines.append("The example labels did not matter by the three point rule.")
    return "\n".join(lines), [avg[k][0] - base[k][0] for k in KEYS[:2]]


def main():
    new = new_labels() if PRIVATE.exists() else None
    predictions = replay()
    baseline = score.load(score.ENV, 3)["symmetric_only"]
    original = t.labels()
    body, changes = table({i: original[i] for i in t.flows}, predictions, baseline)
    parts = ["# Round 4 dev replay", "Rates are percentages. Differences are points against symmetric_only. Intervals use 2,000 paired draws by original with seed 42.", "## Old labels", body]
    if new is None:
        parts.append("Rule 1 is pending. The private CSV is missing.")
    else:
        body, other = table(new, predictions, baseline)
        passed = min(changes) >= 0 and min(other) >= .05
        parts.extend(["## New labels", body, "Rule 1 passed. Continue." if passed else "Rule 1 failed. Stop."])
    report = "\n\n".join(parts) + "\n"
    (DEST / "REPORT.md").write_text(report)
    print(report)


if __name__ == "__main__":
    main()
