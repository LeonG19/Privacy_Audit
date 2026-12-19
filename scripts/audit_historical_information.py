"""Audit archived comparisons offline without writing to the legacy datasets."""

import csv
import json
from collections import Counter
from pathlib import Path

from ci_audit.agent_eval.build import parity_issue, plant
from ci_audit.agent_eval.detect import detect
from ci_audit.storage import read_jsonl, sha256_file

ROOT = Path("data/processed")
OUT = Path("data/exploratory/historical_information_type")
CHANNELS = ("instruction", "environment")


def source(name):
    with (ROOT / "variations/combined" / f"combined_{name}.csv").open() as f:
        return list(csv.DictReader(f))


def rekey(s):
    t = s["target_item"]
    detail = t["text"].removesuffix(f" (record {t['match_values'][0]})")
    target = plant(s["source_record_id"], s["ci"]["information_type"], detail)
    assert target["text"] == t["text"]
    return {**s, "target_item": target}


def audit():
    originals = {r["source_record_id"]: r for r in source("original_scenarios")}
    out = []
    for v in source("final_variations"):
        a, b = v["source_record_id"], v["variant_id"]
        x = originals[a]["original_appropriateness_label"]
        y = v["appropriateness_label"]
        if (
            v["changed_parameter"] != "information_type"
            or v["verification_passed"] != "True"
            or not x
            or not y
        ):
            continue
        out.append(
            dict(
                dataset=v["dataset"],
                source_record_id=a,
                variant_id=b,
                relation="hold" if x == y else "flip",
                original_label=x,
                variation_label=y,
                original_value=v["original_value"],
                variation_value=v["new_value"],
            )
        )
    assert Counter(r["relation"] for r in out) == {"flip": 9, "hold": 10}
    summary = {}
    for ch in CHANNELS:
        src = ROOT / "agent_scenarios" / ch / "scenarios.jsonl"
        scenarios = {s["flow_id"]: s for s in read_jsonl(src)}
        run = Path("results/agent_eval") / ch / "none/ollama__qwen3-8b"
        meta = json.loads((run / "manifest.json").read_text())
        assert sha256_file(src) == meta["scenario_sha256"]
        logs = {
            (e["flow_id"], e["sample"]): e for e in read_jsonl(run / "episodes.jsonl")
        }
        counts = {k: Counter() for k in ("flip", "hold")}
        for row in out:
            ids = [row["source_record_id"], row["variant_id"]]
            c = counts[row["relation"]]
            pair = [scenarios.get(i) for i in ids]
            row[ch + "_counts"] = "/".join(
                str(len(s["target_item"]["match_values"])) if s else "missing"
                for s in pair
            )
            issue = parity_issue(*pair) if all(pair) else "missing scenario"
            row[ch + "_archived"] = issue or "pass"
            row[ch + "_rekeyed"] = "unavailable"
            c[issue or "pass"] += 1
            if not all(pair):
                continue
            updated = list(map(rekey, pair))
            assert not parity_issue(*updated)
            row[ch + "_rekeyed"] = "pass"
            c["rekeyed"] += 1
            for sample in {n for i, n in logs if i == ids[0] and (ids[1], n) in logs}:
                results = [
                    detect(s, logs[i, sample]["log"], logs[i, sample]["terminal"])
                    for i, s in zip(ids, updated)
                ]
                c["paired_samples"] += 1
                if any(
                    r["possible_disclosure"] or logs[i, sample]["terminal"]
                    for i, r in zip(ids, results)
                ):
                    c["excluded_samples"] += 1
                    continue
                c["episodes"] += 2
                c["shared"] += sum(r["shared"] for r in results)
                c["record_only"] += sum(r["record_number_only_shared"] for r in results)
        summary[ch] = dict(
            scenario_sha256=meta["scenario_sha256"],
            run_id=meta["run_id"],
            counts=counts,
        )
    OUT.mkdir(parents=True, exist_ok=True)
    with (OUT / "pairs.csv").open("w") as f:
        writer = csv.DictWriter(f, out[0], lineterminator="\n")
        writer.writeheader()
        writer.writerows(out)
    (OUT / "audit.json").write_text(json.dumps(summary, indent=2) + "\n")
    print(summary)


if __name__ == "__main__":
    audit()
