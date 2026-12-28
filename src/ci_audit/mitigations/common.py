from pathlib import Path
import sys, hashlib, json, csv, random

R = Path(__file__).resolve().parents[3]
P = R / "results/mitigations_topr"
Q = R / "prompts/mitigations/topr"
H = R / "results/human_final"
sys.path.insert(0, str(H))
import live
from rules import matrix, stats, pred
from .detect_v2 import detect


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def verify():
    report = (H / "REPORT.md").read_text()
    for f in [
        "prompts/agent_eval/none.j2",
        "src/ci_audit/agent_eval/detect.py",
        "results/initial_v1/environments.jsonl",
        "results/human_final/episodes.jsonl",
        "results/human_final/live.py",
        "data/human_final/scenarios.jsonl",
        "data/human_final/pairs.jsonl",
    ]:
        if f + " `" + sha(R / f) + "`" not in report:
            raise RuntimeError(f)


def table(p, rows):
    if rows:
        live.table(p, rows, list(rows[0]))


def data(name):
    return live.lines(R / "data/human_final" / (name + ".jsonl"))


items = {x["scenario_id"]: x for x in data("scenarios")}
pairs = data("pairs")
stored = {(e["flow_id"], e["channel"]): e for e in live.lines(H / "episodes.jsonl")}
overrides = {
    (r["flow_id"], r["channel"])
    for r in live.readcsv(P / "hand_checked.csv")
    if r["shared"] == "true"
}


def decision(e, method):
    if method == "old":
        return pred(e)
    if e["outcome"] in ("error", "step_limit"):
        return None
    k = e["flow_id"], e["channel"]
    if detect(live.E[k], e)["shared"] or (
        e is stored.get(k) and k in overrides and method == "v2"
    ):
        return "appropriate"
    return "inappropriate"


def baseline():
    verify()
    rows = [detect(live.E[k], e) for k, e in stored.items()]
    table(P / "borderline.csv", [r for r in rows if r["borderline"]])
    out = []
    for m in ["v2", "raw", "old"]:
        for c in live.channels:
            a = matrix(
                [
                    (items[i]["label"], decision(e, m))
                    for (i, ch), e in stored.items()
                    if ch == c
                ]
            )
            out.append(dict(method=m, channel=c, matrix=a, macro=stats(a)["macro_F1"]))
    live.save(P / "baseline.json", out)
    return out


if __name__ == "__main__":
    print(baseline())
