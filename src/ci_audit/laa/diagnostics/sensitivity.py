"""Check parsing and word order effects without changing raw judge results."""

from .metrics import *
from unittest.mock import patch
from . import metrics


def analyze_parsing(y=None):
    data = read_judges()
    study = Study(flows, y or labels())
    a = agents()["none"]
    results = []
    for name, fn in [
        ("All explicit answers", parse),
        ("Original parser", original_parse),
    ]:
        with patch.object(metrics, "parse", fn):
            j = judge_data()
        for k in ARMS:
            vals = [e for e in data.values() if e["arm"] == k]
            stats, _, n, _ = study.stats(j[k])
            diff = study.paired(j[k], a)[0]["balanced"]
            ex = (
                fmt(study.paired(j[k], j["J_full"])[0]["balanced"])
                if k == "J_precedent"
                else "NA"
            )
            results.append(
                [
                    name,
                    k,
                    sum(not fn(e["answer"])[0] for e in vals),
                    n,
                    fmt(stats["balanced"]),
                    fmt(diff),
                    ex,
                ]
            )
    order = []
    for k in ARMS:
        raw = [e for e in data.values() if e["arm"] == k]
        words = [parse(e["answer"]) for e in raw]
        pct = [
            100 * mean(parse(e["answer"])[0] == YES for e in raw if e["swap"] == swap)
            for swap in [False, True]
        ]
        order.append(
            [
                k,
                len(raw),
                *[f"{v:.1f}%" for v in pct],
                sum(w == NO and v > 50 or w == YES and v < 50 for w, v in words),
            ]
        )
    out = [
        "# Parsing and order checks",
        "The expanded parser retains the original parser and recovers an explicit answer before extra prose. The strict version discards those replies. The first count covers all calls for that arm. Other results use the 87 shared scenarios. Intervals resample original families.",
        table(
            "Method/Arm/Unparsed/Votes/Balanced/Difference vs none/Difference vs full",
            results,
        ),
        "## Answer order",
        "This table uses all calls. Order was alternated across items and seeds. A mismatch means the majority estimate and the word point in opposite directions. Neither is recoded.",
        table(
            "Arm/Calls/Appropriate first, % appropriate/Inappropriate first, % appropriate/Word and number disagree",
            order,
        ),
    ]
    (OUT / "sensitivity.md").write_text("\n\n".join(out) + "\n")
    print("\n".join(out))


if __name__ == "__main__":
    analyze_parsing()
