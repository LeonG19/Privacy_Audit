"""Read-only coverage and disclosure-detection audit for an operator run."""

import argparse
import json
from collections import Counter, defaultdict
from pathlib import Path

from ci_audit.agent_eval.build import parity_issue
from ci_audit.operators.core import PILOT, PILOT_PARAMETERS

CHANNELS = ("instruction", "environment")


def load(path):
    return [json.loads(line) for line in path.read_text().splitlines() if line.strip()]


def audit(folder):
    plan = load(folder / "plan.jsonl")
    retained = load(folder / "pairs.jsonl") if (folder / "pairs.jsonl").exists() else []
    stages = {"Plan": plan}
    issues = []
    metadata = folder / "coverage.json"
    cov = json.loads(metadata.read_text()) if metadata.exists() else {}
    pilot = (bool(plan) and all(r.get("scope") == PILOT for r in plan)) or cov.get(
        "scope"
    ) == PILOT
    if (folder / "deterministic_pairs.jsonl").exists():
        stages["Deterministic"] = load(folder / "deterministic_pairs.jsonl")
        stages["Pair review"] = retained
    parameters = PILOT_PARAMETERS if pilot else (*PILOT_PARAMETERS, "information_type")
    if pilot and any(
        r["parameter"] not in parameters or r.get("scope") != PILOT
        for r in plan + retained
    ):
        issues.append("Unexpected pilot scope.")
    modes = {p.get("mode", "unmarked") for p in plan + retained}
    if not modes and cov.get("mode"):
        modes.add(cov["mode"])
    if modes != {"FROZEN"}:
        issues.append(
            "Confirm study status before launch. Only final frozen data can support a final run."
        )
    planned = {p["pair_id"]: p for p in plan}
    if not retained:
        issues.append("No retained pairs available for post-generation checks.")
    else:
        if "Pair review" not in stages:
            stages["Retained"] = retained
        for row in retained:
            prev = planned.get(row["pair_id"], {})
            if any(
                prev.get(k) != row[k]
                for k in (
                    "parameter",
                    "predicted_direction",
                    "seed_id",
                    "operators_sha256",
                )
            ):
                issues.append(
                    "A retained pair does not match the plan. Check " + row["pair_id"]
                )
    for name, group in stages.items():
        if len(group) != len({r["pair_id"] for r in group}):
            issues.append(name + " has duplicate pair IDs.")
    kept = []
    for ch in CHANNELS:
        src = folder / "agent" / ch / "scenarios.jsonl"
        if not src.exists():
            issues.append("Missing " + ch + " scenarios.")
            continue
        scenarios = {s["flow_id"]: s for s in load(src)}
        both = []
        for p in retained:
            a = scenarios.get(p["original"])
            b = scenarios.get(p["variation"])
            if not a or not b:
                continue
            issue = parity_issue(a, b)
            if issue:
                issues.append(
                    f"{ch} pair {p['pair_id']} failed detection parity ({issue})."
                )
                continue
            both.append(p)
        stages[ch.title()] = both
        kept.append({p["pair_id"] for p in both})
        if len(both) != len(retained):
            issues.append(
                f"{ch} has {len(retained)-len(both)} incomplete retained pairs."
            )
    if len(kept) == 2 and kept[0] != kept[1]:
        issues.append("The two channels have different pair sets.")
    if len(kept) == 2:
        shared = kept[0] & kept[1]
        stages["Both channels"] = [r for r in retained if r["pair_id"] in shared]
    table = [
        "| Stage | Parameter | More | Less | Holds | Flip families |",
        "|---|---|---:|---:|---:|---:|",
    ]
    counts = []
    for stage, group in stages.items():
        seeds = defaultdict(Counter)
        for p in group:
            seeds[p["seed_id"]][
                p["parameter"], p["predicted_direction"] == "no_change"
            ] += 1
        complete = sum(
            len({k for k, _ in g}) == 2
            and len(g) == 4
            and all(n == 1 for n in g.values())
            for g in seeds.values()
        )
        counts.append(
            f"{stage} has {complete} complete four-pair seeds out of {len(seeds)} represented."
        )
        if complete < 150:
            issues.append(f"{stage} falls short of 150 complete seeds.")
        for key in parameters:
            pairs = [r for r in group if r["parameter"] == key]
            c = Counter(r["predicted_direction"] for r in pairs)
            more, less, hold = (
                c[k] for k in ("more_appropriate", "less_appropriate", "no_change")
            )
            families = {
                planned.get(r["pair_id"], r).get("operator_family", r["operator_id"])
                for r in pairs
                if r["predicted_direction"] != "no_change"
            }
            table.append(
                f"| {stage} | {key.replace('_',' ')} | {more} | {less} | {hold} | {len(families)} |"
            )
            if min(more + less, hold) < 50:
                issues.append(
                    f"{stage} has {more+less} predicted flips and {hold} holds for {key.replace('_',' ')}. Target 50 of each."
                )
            if more + less and not min(more, less):
                issues.append(
                    f'{stage} covers only one direction for {key.replace("_"," ")}.'
                )
    status = (
        "Review before launch"
        if issues
        else "Coverage checks passed. Confirm human review and experimental scope."
    )
    return "\n".join(
        [
            "# Experiment feedback",
            PILOT if pilot else "Legacy coverage",
            "",
            ", ".join(sorted(modes)) or "Empty plan",
            "",
            status,
            "",
            "Counts describe predicted directions. They do not establish a human label change or model action.",
            "",
            *table,
            "",
            *counts,
            "",
            "## Review items",
            "",
            *["- " + s for s in issues],
            "",
        ]
    )


if __name__ == "__main__":
    parser = argparse.ArgumentParser(description=__doc__)
    parser.add_argument("folder", type=Path)
    print(audit(parser.parse_args().folder))
