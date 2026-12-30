"""Run with Python 3. No third-party dependencies."""

import csv, json, math, sys
from pathlib import Path

HERE = Path(__file__).resolve().parent
ROOT = HERE.parents[1]
QUALITY = ["realistic", "one_change", "private", "hint", "reads_well"]
LABELS = {"appropriate", "inappropriate", "unsure"}


def read(path):
    with open(path, encoding="utf-8-sig", newline="") as f:
        return list(csv.DictReader(f))


def interval(k, n):
    if not n:
        return "no usable ratings"
    z = 1.95996398454
    p = k / n
    c = (p + z * z / (2 * n)) / (1 + z * z / n)
    w = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return (
        f"{k}/{n} ({p:.1%}, 95% Wilson interval {max(0,c-w):.1%} to {min(1,c+w):.1%})"
    )


def report(title, group, a="label_A", b="label_B", match=False):
    valid = [x for x in group if "unsure" not in (x[a], x[b])]
    print(
        title,
        interval(sum((x[a] == x[b]) == match for x in valid), len(valid)),
        f"({len(group)-len(valid)} unsure excluded)",
    )


def legacy(ids):
    scenes = {
        s["scenario_id"]: s
        for s in map(
            json.loads,
            (ROOT / "data/human_final/scenarios.jsonl").read_text().splitlines(),
        )
    }
    out = []
    for h in json.loads(
        (ROOT / "data/variations_v1/internal/handoff_audit.json").read_text()
    ):
        s = scenes.get(h["pair_id"])
        if s and s["original_id"] in ids:
            out.append(
                dict(
                    s,
                    label_A=scenes[s["original_id"]]["label"],
                    label_B=s["label"],
                    kind=h["swap_kind"],
                    type="recipient" if h["slot"] == "recipient" else "consent",
                )
            )
    return out


def flags(group, k):
    values = [x[k] for x in group if x[k] in ("yes", "no")]
    return interval(values.count("yes" if k == "hint" else "no"), len(values))


def score(path):
    details = {x["pair_id"]: x for x in read(HERE / "details.csv")}
    group = []
    for row in read(path):
        d = details.pop(row["pair_id"], None)
        if not d or any(row["situation_" + k] != d[k] for k in "AB"):
            raise SystemExit("Unknown, duplicate or changed pair " + row["pair_id"])
        for k in ["label_A", "label_B"] + QUALITY:
            row[k] = row[k].strip().lower()
            if row[k] not in (LABELS if k.startswith("label") else {"yes", "no", ""}):
                raise SystemExit("Check " + row["pair_id"] + " " + k)
        group.append(dict(row, **d))
    if details:
        raise SystemExit("Missing pairs " + str(list(details)))
    report("All v2", group)
    for k in ("consent", "recipient"):
        g = [x for x in group if x["type"] == k]
        report(k, g)
        for t in sorted({x["transition"] for x in g}):
            report("  " + t, [x for x in g if x["transition"] == t])
    old = legacy({x["parent"] for x in group})
    changed = [x for x in old if x["kind"] == "different_attributes"]
    report("v1 different attributes on these parents", changed)
    for k in ("consent", "recipient"):
        report(
            "v1 " + k + " on matching swap parents",
            [
                x
                for x in changed
                if x["type"] == k
                and x["original_id"] in {a["parent"] for a in group if a["type"] == k}
            ],
        )
    report("v1 including holds", old)
    report("A agrees with stored label", group, "stored", "label_A", True)
    report("Change using stored A", group, "stored")
    print(
        "Quality flags. A yes for hint or a no for any other question counts. Blank answers are excluded."
    )
    for t in ["consent", "recipient"]:
        new = [x for x in group if x["type"] == t]
        prior = [
            x
            for x in changed
            if x["type"] == t and x["original_id"] in {a["parent"] for a in new}
        ]
        for k in QUALITY:
            print(t, k, "v2", flags(new, k), "v1", flags(prior, k))
    print(
        "Wilson intervals treat pairs as independent. Multiple v1 pairs can share a parent."
    )


if __name__ == "__main__":
    score(sys.argv[1])
