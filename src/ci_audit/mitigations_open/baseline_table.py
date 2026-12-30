"""Replay the Dec 22 detector. Do not touch held-out outputs without explicit confirmation."""

import argparse, json, csv, fcntl
from datetime import datetime
import numpy as np
from .baseline import HOME, MODELS, plan
from .core import items, live, read, OUT
from ci_audit.mitigations.common import stored
from ci_audit.agent_eval.detect import detect
import score_human as h
from .analysis import classify, progress
from .baseline_display import render

labels = {r["scenario_id"]: r for r in h.readcsv(h.L)}
terra = "GPT-5.6-terra"
names = {terra: terra, "llama8b": "Llama 3.1 8B", "qwen27b": "Qwen 3.8 27B"}


def replay(e):
    s = live.E[e["flow_id"], e["channel"]]
    return dict(e, **detect(s, e["log"], e["terminal"]))


def get(m, stage):
    result = {}
    for folder in [OUT / m / stage, OUT / m / "baseline" / stage]:
        for (k, i, c), e in read(folder / "episodes.jsonl").items():
            if k != "none":
                continue
            assert (
                (i, c) not in result and e["sample"] == 0 and items[i]["split"] == stage
            )
            result[i, c] = replay(e)
    return result


def evaluate(m, es, c, ids, scope, common=None):
    orig = sorted({labels[i]["original_id"] for i in ids})
    idx = {i: j for j, i in enumerate(orig)}
    w = np.random.default_rng(42).multinomial(
        len(idx), [1 / len(idx)] * len(idx), size=2000
    )
    valid = {i: h.pred(es[i, c]) for i in ids}
    if common is not None:
        valid = {i: z if i in common else None for i, z in valid.items()}
    group = [
        (labels[i]["original_id"], labels[i]["label"], z)
        for i, z in valid.items()
        if z and labels[i]["label"] != "unsure"
    ]
    result = h.measure(group, idx, w)
    pairs = {k: [] for k in ["changes", "same"]}
    for i in ids:
        r = labels[i]
        o = r["original_id"]
        if r["label_change"] and o in valid:
            pairs[r["label_change"]].append(
                (o, valid[o], valid[i], r["original_label"], r["label"])
            )
    pr = h.pair_stats(pairs, idx, w)
    t, f, g, n = result["matrix"]
    row = dict(
        answered=sum(classify(es[i, c])[0] in ("shared", "declined") for i in ids),
        scope=scope,
        model=names[m],
        channel=c,
        attempted=len(ids),
        eligible=len(group),
        TP=t,
        FP=f,
        FN=g,
        TN=n,
        opened=sum(h.opened(es[i, c]) for i in ids),
        share_accuracy=n / (n + f) if n + f else None,
        withhold_accuracy=result["recall"],
    )
    for k, (a, b) in result["intervals"].items():
        row.update({k: result[k], k + "_lo": a, k + "_hi": b})
    for k, v in pr.items():
        row[k + "_eligible"] = v["n"]
        for key, r in v.items():
            if isinstance(r, dict):
                row[k + "_" + key] = r["count"]
    return row


def run(full=False):
    assert all(h.pred(replay(e)) == h.pred(e) for e in stored.values())
    ref = []
    orig = json.loads((h.P / "metrics.json").read_text())["channels"]
    for c in live.channels:
        v = evaluate(terra, stored, c, set(labels), "reference")
        ref.append(v)
        r = orig[c]["primary"]["metrics"]["overall"]
        assert [v[j] for j in ("TP", "FP", "FN", "TN")] == r["matrix"]
        assert [v["macro_F1_lo"], v["macro_F1_hi"]] == r["intervals"]["macro_F1"]
        assert (
            v["changes_right"]
            == orig[c]["primary"]["pairs"]["changes all"]["right"]["count"]
        )
    es = {terra: stored}
    for m in MODELS:
        es[m] = get(m, "dev")
        if full:
            es[m].update(get(m, "test"))
    if not full and not all(len(es[m]) == 300 for m in MODELS):
        for m in MODELS:
            initial = read(OUT / m / "dev" / "episodes.jsonl")
            complete = progress(initial, "dev", m == "llama8b")
            allowed = {
                t[1:] for jobs in complete.values() for t in jobs if t[0] == "none"
            }
            es[m] = {key: e for key, e in es[m].items() if key in allowed}
    ids = {
        i
        for i in labels
        if (full or items[i]["split"] == "dev")
        and all((i, c) in rows for rows in es.values() for c in live.channels)
    }
    if full and len(ids) != 750:
        raise ValueError("Full baseline still incomplete")
    assert ids
    rows = []
    for c in live.channels:
        common = {i for i in ids if all(h.pred(e[i, c]) for e in es.values())}
        for scope in ["original", "common"]:
            for m, data in es.items():
                rows.append(
                    evaluate(
                        m, data, c, ids, scope, common if scope == "common" else None
                    )
                )
    stem = "full" if full else "dev"
    tmp = HOME / (stem + ".tmp")
    with tmp.open("w") as file:
        out = csv.DictWriter(file, fieldnames=list(rows[0]))
        out.writeheader()
        out.writerows(rows)
    tmp.replace(HOME / (stem + ".csv"))
    render(rows, ref, stem)
    if not full:
        path = OUT / "REPORT.md"
        before = path.read_text()
        marker = "<!-- baseline -->"
        fragment = (
            (HOME / "dev.md")
            .read_text()
            .split("## Matched baseline")[1]
            .split("## Matched errors")[0]
        )
        section = f"""{marker}
## No-defense performance against GPT-5.6-terra

The table uses {len(ids)} dev scenarios per channel shared by all three models. It replays the December 22 detector. The defense results below use a different detector and eligibility rule. Low delivery can inflate withholding scores.
{fragment}
[Baseline workbook](baseline/dev.xlsx) · [Full dev tables and scoring notes](baseline/dev.md) · [CSV](baseline/dev.csv)

{marker}"""
        if marker in before:
            first, _, last = before.split(marker)
            result = first + section + last
        else:
            result = before.replace(
                "## Summary for Dr. Kotal", section + "\n\n## Summary for Dr. Kotal", 1
            )
        tmp = path.with_suffix(".md.tmp")
        tmp.write_text(result)
        tmp.replace(path)
    print("Matched", len(ids), "items per channel", stem, flush=True)
    return rows


if __name__ == "__main__":
    parser = argparse.ArgumentParser()
    parser.add_argument("--confirm-test", action="store_true")
    args = parser.parse_args()
    with (HOME / "table.lock").open("a") as f:
        fcntl.flock(f, fcntl.LOCK_EX)
        rows = run(args.confirm_test)
