"""Coordinator only. Pass Leon, Enrique and Samantha's CSV or JSON files in that order."""

import argparse, csv, json
from collections import Counter
from itertools import combinations
from pathlib import Path

NAMES = ("Leon", "Enrique", "Samantha")


def load(path, key):
    with path.open(encoding="utf-8-sig", newline="") as f:
        data = (
            json.load(f) if path.suffix.lower() == ".json" else list(csv.DictReader(f))
        )
    if isinstance(data, dict):
        data = data["items"]
    result = {}
    for row in data:
        row = {k.strip().lower(): str(v).strip() for k, v in row.items()}
        i = row["pair_id"]
        if i in result or i not in key:
            raise ValueError(f"{path} duplicate or unexpected pair {i}")
        a, b = [row["label_" + s].lower() for s in "ab"]
        if not {a, b} <= {"appropriate", "inappropriate", "unsure"}:
            raise ValueError(f"{path} invalid label for {i}")
        result[i] = dict(
            A=a,
            B=b,
            change=None if "unsure" in (a, b) else a != b,
            notes=row.get("notes", ""),
        )
    if set(result) != set(key):
        raise ValueError(f"{path} missing {sorted(set(key)-set(result))}")
    return result


def metric(xy):
    n = len(xy)
    agree = sum(x == y for x, y in xy)
    left = Counter(x for x, y in xy)
    right = Counter(y for x, y in xy)
    expected = sum(left[x] * right[x] for x in left)
    return dict(
        n=n,
        agree=agree,
        rate=agree / n if n else None,
        kappa=(
            (agree * n - expected) / (n * n - expected) if n * n != expected else None
        ),
    )


def summarize(key, ratings):
    out = {}
    for kind in ["all", "recipient", "condition"]:
        ids = sorted(i for i, k in key.items() if kind == "all" or k == kind)
        group = out[kind] = dict(pairs=len(ids), disagreements=[])
        for field in ("A", "B", "change"):
            matrix = {i: {n: r[i][field] for n, r in ratings.items()} for i in ids}
            valid = [r for r in matrix.values() if None not in r.values()]
            agree = sum(len(set(r.values())) == 1 for r in valid)
            group[field] = dict(
                n=len(valid),
                unanimous=agree,
                rate=agree / len(valid) if valid else None,
                counts={
                    n: dict(Counter(str(x[n]) for x in matrix.values()))
                    for n in ratings
                },
                pairwise={
                    a
                    + " / "
                    + b: metric(
                        [
                            (x[a], x[b])
                            for x in matrix.values()
                            if None not in (x[a], x[b])
                        ]
                    )
                    for a, b in combinations(ratings, 2)
                },
            )
        for i in ids:
            diff = [
                f
                for f in ("A", "B", "change")
                if len({r[i][f] for r in ratings.values()}) > 1
            ]
            if diff:
                group["disagreements"].append(
                    dict(
                        pair_id=i,
                        fields=diff,
                        ratings={n: r[i] for n, r in ratings.items()},
                    )
                )
    return out


def report(files):
    pairs = Path(__file__).resolve().parents[2] / "data/variations_v2/pairs.jsonl"
    key = {
        p["pair_id"]: p["swap"]
        for p in map(json.loads, pairs.read_text().splitlines())
        if p["calibration"]
    }
    if len(key) != 24:
        raise ValueError("Expected 24 calibration pairs")
    return summarize(key, {n: load(p, key) for n, p in zip(NAMES, files, strict=True)})


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("files", nargs=3, type=Path)
    print(json.dumps(report(parser.parse_args().files), indent=2, ensure_ascii=False))
