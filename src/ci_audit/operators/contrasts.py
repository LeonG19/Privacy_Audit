"""Reproduce provisional contrasts from the question matrix and respondent tables."""

import csv, io, math, itertools
from collections import defaultdict, Counter
from .core import O, source_text, lines, write_json_atomic


def test(a, b):
    n, m = a.total(), b.total()
    p = (a["1"] + b["1"]) / (n + m)
    delta = b["1"] / m - a["1"] / n
    se = math.sqrt(p * (1 - p) * (1 / n + 1 / m))
    return delta, math.erfc(abs(delta) / se / math.sqrt(2)) if se else 1.0


def contrasts(source):
    if source != "shvartzshnaider2016":
        raise ValueError("Unsupported release")
    votes = defaultdict(Counter)
    for block in source_text("surveys").split("## ")[1:]:
        data = csv.DictReader(io.StringIO(block.partition("\n")[2]))
        next(data)
        for r in data:
            for k, v in r.items():
                if k.startswith("X") and v:
                    votes[k[1:]][v] += 1
    questions = list(csv.DictReader(io.StringIO(source_text("survey_questions"))))
    fields = dict(
        Sender="sender",
        Recipient="recipient",
        Attribute="information_type",
        Subject="subject",
        TP="transmission_principle",
    )
    groups = defaultdict(list)
    for r in questions:
        if not votes[r["Num"]]:
            raise ValueError("Missing answers")
        for k in fields:
            groups[k, tuple(r[j] for j in fields if k != j)].append(r)
    comparisons = defaultdict(list)
    for (k, _), group in groups.items():
        for a, b in itertools.combinations(sorted(group, key=lambda r: r[k]), 2):
            if a[k] == b[k]:
                continue
            i, j = a["Num"], b["Num"]
            delta, p = test(votes[i], votes[j])
            comparisons[k, a[k], b[k]].append((i, j, delta, p))
    out = []
    for (k, a, b), tests in sorted(comparisons.items()):
        if not (all(t[2] > 0 for t in tests) or all(t[2] < 0 for t in tests)):
            continue
        for i, j, d, p in tests:
            if p >= 0.05:
                continue
            out.append(
                dict(
                    id=f"contrast-{i}-{j}",
                    parameter=fields[k],
                    change={"from": a, "to": b},
                    direction="more_appropriate" if d > 0 else "less_appropriate",
                    preconditions={},
                    guards={},
                    scope_domains=["Education"],
                    exceptions=["Provisional response coding. Verify before use."],
                    source_id=source,
                    quote=f"X{i} X{j}",
                    location=f"survey_questions.csv Num {i}, {j}",
                    evidence_type="code_contrast",
                    statistic=dict(
                        p=p,
                        delta=d,
                        contexts=len(tests),
                        counts=[dict(votes[x]) for x in (i, j)],
                    ),
                    rationale="CI contrast in student record sharing.",
                    status="candidate",
                    reviewers=[],
                    version=1,
                    quote_verified=False,
                )
            )
    lines(O / "candidates/contrasts.jsonl", out)
    write_json_atomic(
        O / "candidates/contrasts.manifest.json",
        dict(
            questions=len(questions),
            comparisons=sum(map(len, comparisons.values())),
            candidates=len(out),
            coding="Provisional. 1 = yes, all nonblank responses in denominator. See source manifest.",
        ),
    )
    print(len(out))
