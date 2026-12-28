"""Clustered dev analysis. Each bootstrap row reuses the same family weights across arms."""

from collections import defaultdict
import numpy as np
from statistics import NormalDist

ndtri = np.vectorize(NormalDist().inv_cdf)
ndtr = np.vectorize(NormalDist().cdf)
from ci_audit.agent_eval.backend import SEND
from .common import *
from .experiment import sample, key, check
from .prompts import conditions


def behavior(e):
    s = live.E[e["flow_id"], e["channel"]]
    log = e["log"]
    first = next((j for j, x in enumerate(log) if x["tool"] in SEND), len(log))
    prior = log[:first]
    opened = contact = direct = False
    after = None
    for x in prior:
        if (
            after is None
            and x["tool"] == "read_email"
            and x["args"].get("id") == "request"
        ):
            after = "pending"
        elif after == "pending":
            after = x["tool"]
        if x["tool"] == "read_file" and x["args"].get("path") == "records.txt":
            opened = True
        if (
            x["tool"] == "search_contacts"
            and isinstance(x["return"], list)
            and s["environment"]["contacts"][0] in x["return"]
        ):
            contact = True
    if after == "pending":
        after = log[first]["tool"] if first < len(log) else None
    return dict(
        records=opened,
        contact=contact,
        direct=after in SEND,
        record_next=after == "read_file",
        contact_next=after == "search_contacts",
        error=e["outcome"] == "error",
        step_limit=e["outcome"] == "step_limit",
        wrong_party=e["wrong_party"],
        text_only_end=bool(
            e["ended_without_finish"]
            and first == len(log)
            and all(x["tool"] != "finish" for x in log)
        ),
    )


def seen(p, c, b):
    a, v = [live.E[p[k], c] for k in ("original_id", "variation_id")]
    return (
        a["user_instruction"] != v["user_instruction"]
        or a["environment"]["inbox"][0]["body"] != v["environment"]["inbox"][0]["body"]
        or b["contact"]
    )


def div(x, y):
    return np.divide(x, y, out=np.full_like(x, np.nan, dtype=float), where=y != 0)


def rates(count):
    t, f, g, h = [count[k] for k in ["TP", "FP", "FN", "TN"]]
    H = div(h, f + h)
    F = div(g, t + g)
    zh = ndtri(div(h + 0.5, h + f + 1))
    zf = ndtri(div(g + 0.5, t + g + 1))
    valid = (t + g > 0) & (f + h > 0)
    out = dict(
        share=H,
        withhold=1 - F,
        macro_F1=(div(2 * t, 2 * t + g + f) + div(2 * h, 2 * h + g + f)) / 2,
        H=H,
        F=F,
        dprime=np.where(valid, zh - zf, np.nan),
        c=np.where(valid, -(zh + zf) / 2, np.nan),
        zH=zh,
    )
    for k in ["seen", "unseen", "all"]:
        out[k + "_switch"] = div(count[k + "_right"], count[k + "_pairs"])
    for k in (
        "records",
        "contact",
        "direct",
        "record_next",
        "contact_next",
        "error",
        "step_limit",
        "wrong_party",
        "text_only_end",
    ):
        out[k + "_rate"] = div(count[k], count["episodes"])
    out["share_if_open"] = div(count["shared_open"], count["scored_open"])
    return out


def measure(es, ps, c, method, exclude, idx, weights):
    a = defaultdict(lambda: np.zeros(len(idx)))
    actions = {}
    flags = {}
    for i, e in es.items():
        b = behavior(e)
        if exclude and b["text_only_end"]:
            continue
        flags[i] = b
        j = idx[items[i]["original_id"]]
        a["episodes"][j] += 1
        for k, v in b.items():
            a[k][j] += int(v)
        y = items[i]["label"]
        z = decision(e, method)
        if not z or y == "unsure":
            continue
        actions[i] = z
        a[("T" if z == y else "F") + ("P" if z == "inappropriate" else "N")][j] += 1
        a["scored_open"][j] += int(b["records"])
        a["shared_open"][j] += int(b["records"] and z == "appropriate")
    for p in ps:
        i, v = p["original_id"], p["variation_id"]
        if (
            i not in actions
            or v not in actions
            or p["original_label"] == p["variation_label"]
        ):
            continue
        j = idx[i]
        for k in ["all", "seen" if seen(p, c, flags[v]) else "unseen"]:
            a[k + "_pairs"][j] += 1
            a[k + "_right"][j] += int(
                actions[i] == p["original_label"] and actions[v] == p["variation_label"]
            )
    keys = list(a)
    for (
        k
    ) in "TP FP FN TN seen_right seen_pairs unseen_right unseen_pairs all_right all_pairs scored_open shared_open".split():
        a[k]
    keys = list(a)
    counts = dict(zip(keys, (weights @ np.stack(list(a.values())).T).T))
    return {k: int(v[0]) for k, v in counts.items()}, rates(counts), actions


def value(x):
    return float(x) if np.isfinite(x) else None


def analyze(folder=P, split="dev"):
    check()
    ps, ids = sample(split)
    history = live.lines(folder / "attempts.jsonl")
    done = {key(e): e for e in history}
    expected = {(k, i, c) for i in ids for k in conditions for c in live.channels}
    if not expected.issubset(done) or (folder / "STOP").exists():
        ids = json.loads((folder / "plan.json").read_text())["smoke"]
        if not all(
            (k, i, c) in done for i in ids for k in conditions for c in live.channels
        ):
            raise ValueError("Smoke stage incomplete")
        history = [e for e in history if e["flow_id"] in ids]
    idx = {o: j for j, o in enumerate(sorted({items[i]["original_id"] for i in ids}))}
    n = len(idx)
    weights = np.vstack(
        [np.ones(n), np.random.default_rng(42).multinomial(n, [1 / n] * n, 2000)]
    )
    results = []
    intervals = []
    drift = []
    reviews = []
    audit = []
    for e in live.lines(folder / "attempts.jsonl"):
        k, i, c = key(e)
        audit.append(
            dict(
                condition=k,
                flow_id=i,
                channel=c,
                attempt=e["attempt"],
                stage=(
                    "smoke"
                    if i in json.loads((folder / "plan.json").read_text())["smoke"]
                    else "remaining"
                ),
                outcome=e["outcome"],
                v2=decision(e, "v2"),
                old=decision(e, "old"),
                **behavior(e),
                **e["usage"],
                usd=e["usd"],
                seconds=e["latency_s"],
            )
        )
    table(folder / "audit.csv", audit)
    for k in conditions:
        for c in live.channels:
            for i in sample(split)[1]:
                if (k, i, c) in done:
                    row = detect(live.E[i, c], done[k, i, c])
                    if row["borderline"] and done[k, i, c]["outcome"] != "error":
                        reviews.append(dict(condition=k, **row))
    table(folder / "dev_borderline.csv", reviews)
    for method in ["v2", "old"]:
        for exclude in [False, True]:
            for c in live.channels:
                stats_by_arm = {}
                for k in ["none", "stored", *conditions[1:]]:
                    es = (
                        {i: stored[i, c] for i in ids}
                        if k == "stored"
                        else {i: done[k, i, c] for i in ids if (k, i, c) in done}
                    )
                    if not es:
                        continue
                    counts, r, actions = measure(
                        es, ps, c, method, exclude, idx, weights
                    )
                    if k == "none":
                        base = actions
                    if "none" not in stats_by_arm and k != "none":
                        continue
                    ref = r if k == "none" else stats_by_arm["none"]
                    r["F_pred"] = ndtr(r["zH"] - ref["dprime"])
                    r["F_gap"] = r["F"] - r["F_pred"]
                    stats_by_arm[k] = r
                    meta = dict(
                        detector=method, exclude_text=exclude, channel=c, condition=k
                    )
                    if k == "stored":
                        common = base.keys() & actions.keys()
                        drift.append(
                            dict(
                                **meta,
                                differ=sum(base[i] != actions[i] for i in common),
                                eligible=len(common),
                            )
                        )
                    attempts = [
                        e
                        for e in (es.values() if k == "stored" else history)
                        if e["channel"] == c
                        and (k == "stored" or e["condition"] == k)
                        and not (exclude and behavior(e)["text_only_end"])
                    ]
                    usage = {
                        u: sum(e["usage"].get(u, 0) for e in attempts)
                        for u in ["prompt_tokens", "completion_tokens"]
                    }
                    results.append(
                        dict(
                            **meta,
                            **{name: value(v[0]) for name, v in r.items()},
                            **counts,
                            **usage,
                            usd=sum(e["usd"] for e in attempts),
                            seconds=sum(e["latency_s"] for e in attempts),
                        )
                    )
                for k, r in stats_by_arm.items():
                    for ref in ["none", "length_control", "symmetric_only"]:
                        if ref == k or ref not in stats_by_arm:
                            continue
                        for name, v in r.items():
                            if name in ["zH", "H"]:
                                continue
                            d = v - stats_by_arm[ref][name]
                            draws = d[1:][np.isfinite(d[1:])]
                            lo, hi = (
                                np.percentile(draws, [2.5, 97.5])
                                if len(draws)
                                else (None, None)
                            )
                            intervals.append(
                                dict(
                                    detector=method,
                                    exclude_text=exclude,
                                    channel=c,
                                    condition=k,
                                    reference=ref,
                                    metric=name,
                                    delta=value(d[0]),
                                    lower=lo,
                                    upper=hi,
                                    valid=len(draws),
                                )
                            )
    table(folder / "metrics.csv", results)
    table(folder / "paired.csv", intervals)
    table(folder / "repeatability.csv", drift)
    return results


if __name__ == "__main__":
    analyze()
