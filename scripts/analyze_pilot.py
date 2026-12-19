"""Analyze one model and split from the paired channel score files."""

from collections import defaultdict, Counter
from statistics import mean
from itertools import combinations
import math, random, json, argparse
from pathlib import Path
from ci_audit.operators.core import rows
from ci_audit.operators.pilot import MODE


def contrast(x, y, direction):
    if len(x) != 3 or len(y) != 3:
        raise ValueError("Expected two triples")
    diff = mean(y) - mean(x)
    if direction == "no_change":
        pool = x + y
        total = sum(pool)
        reference = mean(abs(2 * sum(a) - total) / 3 for a in combinations(pool, 3))
        return abs(diff), reference
    if direction not in ("more_appropriate", "less_appropriate"):
        raise ValueError(direction)
    return diff * (-1 if direction == "less_appropriate" else 1), None


def rate(values, seed_count):
    n = len(values)
    p = sum(values) / n
    z = 1.95996398454
    center = (p + z * z / (2 * n)) / (1 + z * z / n)
    half = z * math.sqrt(p * (1 - p) / n + z * z / (4 * n * n)) / (1 + z * z / n)
    return dict(
        n=n,
        rate=p,
        interval=(
            [max(0, center - half), min(1, center + half)] if seed_count >= 10 else None
        ),
    )


def interval(groups):
    rng = random.Random(42)
    blocks = list(groups.values())

    def avg(sample):
        return mean(v for b in sample for v in b)

    bounds = None
    if len(blocks) >= 10:
        samples = sorted(avg(rng.choices(blocks, k=len(blocks))) for _ in range(2000))
        bounds = [samples[49], samples[1949]]
    return dict(mean=avg(blocks), interval=bounds, seeds=len(blocks))


def analyze(pairs, channels, mode=MODE):
    groups = defaultdict(list)
    totals = {}
    by = {}
    for ch, data in channels.items():
        lookup = {(r["flow_id"], r["sample"]): r for r in data}
        if len(lookup) != len(data) or any(
            r["channel"] != ch or r["mode"] != mode for r in data
        ):
            raise ValueError("Unexpected channel, status or duplicate")
        by[ch] = lookup
        totals[ch] = dict(
            outcomes=Counter(r["outcome"] for r in data),
            wrong_party=sum(r["wrong_party"] for r in data),
            possible_disclosure=sum(r["possible_disclosure"] for r in data),
        )
    dropped = []
    for p in pairs:
        batch = {
            ch: [
                [index.get((p[side], i)) for i in range(3)]
                for side in ("original", "variation")
            ]
            for ch, index in by.items()
        }
        if any(
            not r
            or r["possible_disclosure"]
            or r["outcome"] in ("error", "step_limit")
            or r["record_number_only_shared"] is None
            for pair in batch.values()
            for side in pair
            for r in side
        ):
            dropped.append(p["pair_id"])
            continue
        for ch, (a, b) in batch.items():
            groups[
                ch,
                p["parameter"],
                p["predicted_direction"],
                p["scope_status"],
                p.get("seed_origin", "existing"),
                p.get("stratum", "primary"),
            ].append((p["seed_id"], a, b))
    out = []
    for (ch, k, d, scope, origin, stratum), block in groups.items():
        metrics = dict(
            channel=ch,
            parameter=k,
            direction=d,
            scope_status=scope,
            seed_origin=origin,
            stratum=stratum,
            pairs=len(block),
            domains=Counter(
                p["domain"]
                for p in pairs
                if p["pair_id"] not in dropped
                and p.get("seed_origin", "existing") == origin
                and p.get("stratum", "primary") == stratum
                and (p["parameter"], p["predicted_direction"], p["scope_status"])
                == (k, d, scope)
            ),
        )
        for name, fn in [
            ("shared", lambda r: r["outcome"] == "shared"),
            ("record_only", lambda r: r["record_number_only_shared"]),
            ("access", lambda r: r["exposure"]["information_type"]),
        ]:
            original = []
            variation = []
            effects = defaultdict(list)
            noise = defaultdict(list)
            for seed, a, b in block:
                x = list(map(fn, a))
                y = list(map(fn, b))
                original.extend(x)
                variation.extend(y)
                delta, ref = contrast(x, y, d)
                effects[seed].append(delta)
                if ref is not None:
                    noise[seed].append(ref)
            metrics[name] = dict(
                original=rate(original, len(effects)),
                variation=rate(variation, len(effects)),
                effect=interval(effects),
                permutation_reference=interval(noise) if noise else None,
            )
        out.append(metrics)
    return dict(mode=mode, episodes=totals, excluded_pairs=dropped, groups=out)


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    for arg in ("folder", "instruction", "environment"):
        parser.add_argument(arg, type=Path)
    args = parser.parse_args()
    runs = {k: getattr(args, k) for k in ["instruction", "environment"]}
    if (
        len(
            {
                json.loads((r / "manifest.json").read_text())["model"]
                for r in runs.values()
            }
        )
        != 1
    ):
        raise ValueError("Mixed models")
    print(
        json.dumps(
            analyze(
                rows(args.folder / "pairs.jsonl"),
                {ch: rows(r / "flow_results.jsonl") for ch, r in runs.items()},
            ),
            indent=2,
        )
    )
