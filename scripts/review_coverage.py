"""Forecast from internal assignment metadata only. No split files or packets are read."""

import csv, json
from collections import Counter
from pathlib import Path
from ci_audit.human_review import exclusions, source_check, caps, read, I
import pulp


def totals(pairs):
    return Counter(
        p["parameter"] + " " + ("hold" if p["direction"] == "no_change" else "flip")
        for p in pairs
    )


def capped(group):
    m = pulp.LpProblem("coverage", pulp.LpMaximize)
    x = {
        p["pair_id"]: pulp.LpVariable("pair" + str(i), cat="Binary")
        for i, p in enumerate(group)
    }
    caps(m, group, x)
    for split in ("dev", "test"):
        caps(m, [p for p in group if p["split"] == split], x)
    m += pulp.lpSum(x.values())
    assert m.solve(pulp.PULP_CBC_CMD(msg=False)) == 1
    return [p for p in group if x[p["pair_id"]].value() > 0.5]


def main():
    key = read(I / "review_key.json")
    decisions = read("human_decisions.json")
    path = Path("review/v0.1/returned/B/operator_review.repaired.csv")
    with path.open(encoding="utf-8-sig", newline="") as f:
        next(f)
        checks = {
            r["row"]: source_check(r, key["operators"][r["row"]])
            for r in csv.DictReader(f)
        }
    confirmed = [k for k, v in checks.items() if v["matches"] and v["quoted"]]
    pairs = [p for p in key["pairs"].values() if p["split"] != "calibration"]
    rejected = {
        p["pair_id"]: exclusions(p, decisions)
        for p in pairs
        if exclusions(p, decisions)
    }
    eligible = [p for p in pairs if p["pair_id"] not in rejected]
    supported = [p for p in eligible if p["row"] in confirmed]
    groups = {
        "all": pairs,
        "after_exclusions": eligible,
        "after_caps": capped(eligible),
        "with_source_support": supported,
        "with_source_and_caps": capped(supported),
    }
    data = dict(
        confirmed=confirmed,
        checks=checks,
        excluded=rejected,
        counts={n: totals(g) for n, g in groups.items()},
    )
    (I / "review_forecast.json").write_text(json.dumps(data, indent=2))
    print(confirmed, Counter(v for r in rejected.values() for v in r))
    for name, group in groups.items():
        print(name, len(group), totals(group))


if __name__ == "__main__":
    main()
