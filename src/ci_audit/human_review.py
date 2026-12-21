"""Blind intake and cap-constrained human freeze. No model calls."""

import csv, json, hashlib, re
from collections import Counter, defaultdict
from pathlib import Path
import pulp
from .operators.core import read, lines, sha256_file, write_json_atomic

I = Path("internal")
QUESTIONS = ["realistic", "one_change", "private", "hint", "reads_well"]
OP = [
    "row",
    "source_citation",
    "source_passage",
    "change_described",
    "answer",
    "supporting_quote",
    "passage_setting",
    "fits_setting",
    "exception",
    "notes",
]
PAIR = [
    "pair_id",
    "situation_A",
    "situation_B",
    "part_that_changes",
    *QUESTIONS,
    "notes",
]
DIRECTIONS = {"more_appropriate", "less_appropriate", "no_change", "unclear"}


def caps(model, pairs, x):
    def count(group):
        return pulp.lpSum(x[p["pair_id"]] for p in group)

    for d in sorted({p["domain"] for p in pairs}):
        model += 4 * count(p for p in pairs if p["domain"] == d) <= count(pairs)
    for k in sorted({p["parameter"] for p in pairs}):
        g = [p for p in pairs if p["parameter"] == k]
        h = [p for p in g if p["direction"] == "no_change"]
        f = [p for p in g if p["direction"] != "no_change"]
        for op in sorted({p["operator"] for p in h}):
            model += 2 * count(p for p in h if p["operator"] == op) <= count(h)
        for fam in sorted({p["family"] for p in f}):
            model += 100 * count(p for p in f if p["family"] == fam) <= 35 * count(g)


def agreement(pairs):
    out = {}
    for q in QUESTIONS:
        n = len(pairs)
        raw = sum(a[q] == b[q] for a, b in pairs) / n if n else None
        pe = (
            sum(
                sum(a[q] == v for a, b in pairs) * sum(b[q] == v for a, b in pairs)
                for v in ("yes", "no")
            )
            / n**2
            if n
            else 1
        )
        out[q] = dict(n=n, raw=raw, kappa=(raw - pe) / (1 - pe) if pe < 1 else None)
    return out


NON_COVERED = {
    "built-R05-10",
    "built-R05-14",
    "built-R05-31",
    "built-R05-32",
    "built-R05-44",
    "fresh-R05-10",
    "fresh-R05-11",
}
SAME_PERSON = {
    "430115fb633a55c4",
    "4011146755e33436",
    "9674c5a161a6fd35",
    "8111cc3ee569a1d3",
}


def exclusions(p, decisions):
    reasons = []
    if p.get("seed_id") in NON_COVERED:
        reasons.append("non-covered entity")
    if p["pair_id"] in SAME_PERSON:
        reasons.append("same owner and requester")
    row = p["row"]
    if row == "R04" or (row in {"R07", "R14"} and decisions.get(row) != "accept"):
        reasons.append(row + " pending")
    return reasons


def source_check(r, operator):
    quote = r["supporting_quote"].strip()
    return dict(
        matches=r["answer"] == operator["direction"],
        quoted=quote.lower() != "none"
        and any(c.isalpha() for c in quote)
        and quote in r["source_passage"],
        fits=r["fits_setting"] == "yes",
    )


def intake_forms(key, sheets, single, problems):
    forms = {}
    ignored = set()
    for file, expected in key["forms"].items():
        who, name = file.split("/")
        if name == "operator_review.csv":
            repaired = who + "/operator_review.repaired.csv"
            if (sheets / repaired).is_file():
                ignored.add(file)
                file = repaired
            if single and not (sheets / file).is_file():
                continue
            forms[file] = (who, OP, expected)
        elif not single or who == "B":
            if (
                single
                and name == "pair_review_batch00.csv"
                and not (sheets / file).exists()
            ):
                continue
            forms[file] = (who, PAIR, expected)
    if single:
        if not any(f == OP for _, f, _ in forms.values()):
            problems["operators"].append("one blind operator sheet required")
        leon = {
            pid: r
            for path, g in key["forms"].items()
            if path.startswith("A/pair_")
            for pid, r in g.items()
            if key["pairs"][pid]["split"] != "calibration"
            and key["pairs"][pid]["assignment"] == ["A"]
        }
        if leon:
            name = "A_only_for_leon.csv"
            if (sheets / "Leon" / name).exists():
                name = "Leon/" + name
            forms[name] = ("Leon", PAIR, leon)
    for f in sheets.rglob("*.csv"):
        name = f.relative_to(sheets).as_posix()
        if name not in forms and name not in ignored:
            problems[name].append("unexpected file")
    return forms


def ingest(sheets, single_reviewer=False):
    result = I / "human.json"
    result.unlink(missing_ok=True)
    key = read(I / "review_key.json")
    problems = defaultdict(list)
    answers = defaultdict(dict)
    for file, (reviewer, fields, unfilled) in intake_forms(
        key, sheets, single_reviewer, problems
    ).items():
        try:
            with (sheets / file).open(encoding="utf-8-sig", newline="") as stream:
                reader = csv.reader(stream, strict=True)
                time = next(reader)
                if (
                    not time
                    or not time[0].startswith("Time log")
                    or not re.fullmatch(
                        r"(?: in minutes)?[ ,:]*(?:[0-9]+(?:\.[0-9]+)?)(?: minutes)?",
                        " ".join(time)[8:].strip().removeprefix("in minutes").strip(),
                    )
                ):
                    problems[file].append("enter minutes")
                if next(reader) != fields:
                    problems[file].append("wrong columns")
                seen = set()
                for line, cells in enumerate(reader, 3):
                    r = dict(zip(fields, cells))
                    ident = cells[0] if cells else ""
                    if len(cells) != len(fields) or any(not c.strip() for c in cells):
                        problems[file].append(f"row {line} missing or extra cells")
                    if (
                        ident in seen
                        or ident not in unfilled
                        or cells[:4] != unfilled.get(ident)
                    ):
                        problems[file].append(f"row {line} duplicate or changed")
                    seen.add(ident)
                    for q in ["fits_setting"] if fields == OP else QUESTIONS:
                        if r.get(q) not in ("yes", "no"):
                            problems[file].append(f"row {line} invalid {q}")
                    if fields == OP and r.get("answer") not in DIRECTIONS:
                        problems[file].append(f"row {line} invalid answer")
                    answers[ident][reviewer] = r
                for ident in set(unfilled) - seen:
                    problems[file].append("missing " + ident)
        except (OSError, UnicodeError, csv.Error, StopIteration) as e:
            problems[file].append("missing or unreadable " + str(e))
    for pid, p in key["pairs"].items():
        if single_reviewer and p["split"] != "calibration" and len(answers[pid]) != 1:
            problems["assignments"].append(f"{pid} needs exactly one reviewer")
    write_json_atomic(I / "validation.json", dict(problems))
    if problems:
        print(json.dumps(problems, indent=2))
        return 2
    adjudicate = []
    confirmed = []
    compare = {}
    for ref, o in key["operators"].items():
        checks = {
            who: source_check(r, o)
            for who, r in answers[ref].items()
            if who in ("A", "B")
        }
        compare[ref] = checks
        if single_reviewer:
            confirmed_row = any(v["matches"] and v["quoted"] for v in checks.values())
        else:
            confirmed_row = set(checks) == {"A", "B"} and all(
                all(v.values()) for v in checks.values()
            )
        if confirmed_row:
            confirmed.append(ref)
        else:
            adjudicate.append([ref, "operator review"])
    overlap = []
    passed = []
    for pid, p in key["pairs"].items():
        a = answers[pid]
        if len(a) == 2:
            if p["split"] != "calibration":
                overlap.append((a["A"], a["B"]))
            diff = [q for q in QUESTIONS if a["A"][q] != a["B"][q]]
            if diff:
                adjudicate.append([pid, ", ".join(diff)])
                continue
        if p["split"] != "calibration" and all(
            r[q] == ("no" if q == "hint" else "yes")
            for r in a.values()
            for q in QUESTIONS[:4]
        ):
            passed.append(pid)
    with (I / "adjudication.csv").open("w", newline="") as f:
        w = csv.writer(f)
        w.writerow(["item", "reason"])
        w.writerows(adjudicate)
    write_json_atomic(
        result,
        dict(
            key=sha256_file(I / "review_key.json"),
            answers=answers,
            single_reviewer=single_reviewer,
            pair_reviewers={
                pid: [dict(reviewer=who, blind=who != "Leon") for who in answers[pid]]
                for pid in key["pairs"]
            },
            comparison=compare,
            human_confirmed=confirmed,
            passed=passed,
            agreement=agreement(overlap),
        ),
    )
    print(f"{len(passed)} pairs passed. {len(adjudicate)} items need adjudication.")
    return 0


def freeze(single_reviewer=False):
    h = read(I / "human.json")
    if h.get("single_reviewer") != single_reviewer:
        print("Ingest and freeze must use the same review mode. Re-ingest the sheets.")
        return 2
    key = read(I / "review_key.json")
    if h["key"] != sha256_file(I / "review_key.json") or key[
        "staging_hash"
    ] != sha256_file(I / "staging.json"):
        return 2
    decisions = read("human_decisions.json")
    candidates = [key["pairs"][i] for i in h["passed"]]
    eligible = [
        p
        for p in candidates
        if p["row"] in h["human_confirmed"]
        and p["split"] in ("dev", "test")
        and not exclusions(p, decisions)
    ]
    if not eligible:
        print("No confirmed pairs.")
        return 2
    model = pulp.LpProblem("freeze", pulp.LpMaximize)
    x = {
        p["pair_id"]: pulp.LpVariable("x" + str(j), cat="Binary")
        for j, p in enumerate(eligible)
    }
    caps(model, eligible, x)
    for split in ("dev", "test"):
        caps(model, [p for p in eligible if p["split"] == split], x)
    model += pulp.lpSum(x.values())
    if model.solve(pulp.PULP_CBC_CMD(msg=False)) != 1 or not any(
        v.value() for v in x.values()
    ):
        print("No cap-compliant subset.")
        return 2
    staging = read(I / "staging.json")
    keep = []
    for k, v in x.items():
        if v.value() <= 0.5:
            continue
        p = staging[k]
        reviewers = h["pair_reviewers"][k]
        keep.append(
            dict(
                p,
                stratum="primary",
                reviewer=reviewers[0]["reviewer"] if single_reviewer else "human",
                reviewers=reviewers,
                blind=all(r["blind"] for r in reviewers),
                source_status="human_confirmed",
                predicted_direction=p["direction"],
                seed_origin=p["bank"],
                operator_id=p["operator"],
            )
        )
    dest = (
        Path("data/human_v0.1")
        / hashlib.sha256(
            json.dumps(
                [h, decisions, [p["pair_id"] for p in keep]], sort_keys=True
            ).encode()
        ).hexdigest()[:16]
    )
    if (dest / "manifest.json").exists():
        print(dest)
        return 0
    hashes = {}
    for split in ("dev", "test"):
        path = dest / (split + ".jsonl")
        group = [p for p in keep if p["split"] == split]
        lines(path, group)
        hashes[path.name] = sha256_file(path)
        # Export the reviewed realizations directly. Never recompose a confirmed flow.
        if not group:
            continue
        base = dest / split
        for channel in ("instruction", "environment"):
            unique = {}
            for pair in group:
                for scenario in pair["channels"][channel]:
                    if unique.setdefault(scenario["flow_id"], scenario) != scenario:
                        raise ValueError("Conflicting realizations for the same flow")
            scenarios = base / "agent" / channel / "scenarios.jsonl"
            lines(scenarios, unique.values())
            hashes[str(scenarios.relative_to(dest))] = sha256_file(scenarios)
        index = base / "pairs.jsonl"
        lines(index, [{k: v for k, v in p.items() if k != "channels"} for p in group])
        hashes[str(index.relative_to(dest))] = sha256_file(index)
    write_json_atomic(
        dest / "manifest.json",
        dict(
            hashes=hashes,
            strata=Counter(p["stratum"] for p in keep),
            by_scope=Counter(p["scope_status"] for p in keep),
            single_reviewer=single_reviewer,
            exclusions={
                p["pair_id"]: exclusions(p, decisions)
                for p in candidates
                if exclusions(p, decisions)
            },
            excluded_by_caps=len(eligible) - len(keep),
            review=sha256_file(I / "human.json"),
        ),
    )
    print(dest)
    return 0
