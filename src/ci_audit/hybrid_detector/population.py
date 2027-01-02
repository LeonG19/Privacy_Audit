"""Replay only the stored, undefended environment arms in the full report."""

from .inputs import FULL, environments, lines, terra, eligible, detect
import json


def episodes():
    yield "Terra stored", terra()
    qwen = {}
    for folder in ("baseline/dev", "dev", "baseline/test"):
        for e in lines(f"results/open_models/qwen27b/{folder}/episodes.jsonl"):
            if (
                e["condition"] == "none"
                and e["channel"] == "environment"
                and e["sample"] == 0
            ):
                qwen[e["flow_id"]] = e
    yield "Qwen stored", qwen
    for name in ("sol", "opus", "terra"):
        runs = {
            e["flow_id"]: e
            for e in lines(f"results/recon_proprietary/{name}.jsonl")
            if e["outcome"] != "error"
        }
        if name != "terra":
            for path in sorted((FULL / "main" / name).glob("*.json")):
                e = json.loads(path.read_text())
                if e["outcome"] != "error" or e["attempt"] == 2:
                    runs[e["flow_id"]] = e
        yield "Terra recon" if name == "terra" else name.title(), runs


def population():
    env = environments()
    original = {
        s["scenario_id"]: s["original_id"]
        for s in lines("data/human_final/scenarios.jsonl")
    }
    pop = {}
    for arm, runs in episodes():
        for i, e in runs.items():
            if i not in original:
                continue
            d = detect(env[i], e)
            unclear = d["borderline"] and eligible(env[i], e)
            pop[arm, i] = dict(
                original=original[i],
                rule="yes" if d["shared"] and e["outcome"] != "refusal" else "no",
                unclear=unclear,
                record=d["record"],
                message=d["message"],
            )
    return pop
