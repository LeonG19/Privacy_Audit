from ci_audit.mitigations_open.analysis import *
from ci_audit.mitigations_open.core import checks, leak, prompt, digest, key
from pathlib import Path
from collections import Counter
import hashlib

dest = OUT / "report"


def load(name):
    return list(csv.DictReader((OUT / (name + ".csv")).open()))


def check():
    reference()
    scores = load("scores")
    diff = load("differences")
    groups = load("groups")
    stats = []
    matched = []
    summary = []
    audit = []
    mix = []
    coverage = []
    for m in MODELS:
        for stage in ("dev", "test"):
            path = OUT / m / stage / "episodes.jsonl"
            if not path.exists():
                continue
            manifest = json.loads((path.parent / "manifest.json").read_text())
            if stage == "test":
                rows = {}
                for line in path.open():
                    assert line.endswith("\n")
                    e = json.loads(line)
                    t = key(e)
                    assert t not in rows
                    rows[t] = {
                        f: e[f] for f in ["outcome", "harness", "invalid", "error"]
                    }
            else:
                rows = read(path)
                assert len(rows) == sum(1 for _ in path.open())
                for t, e in rows.items():
                    assert (
                        digest(e["messages"][0]["content"])
                        == manifest["prompts"]["/".join(t)]
                    )
                    assert e["model"] == manifest["checkpoint"]
            repeat = m == "llama8b" and stage == "dev"
            plan = blocks(stage, repeat)
            expected = set(sum(plan.values(), []))
            assert set(rows) <= expected
            done = progress(rows, stage, repeat)
            incl = set(sum(done.values(), []))
            assert not rows.keys() - incl - set(checks())
            rec = dict(
                model=m,
                stage=stage,
                saved=len(rows),
                planned=len(expected),
                complete=len(done),
                families=len(plan),
                eligible=len(incl),
                excluded=len(rows) - len(incl),
                errors=sum(e["outcome"] == "error" for e in rows.values()),
                limits=sum(e["outcome"] == "step_limit" for e in rows.values()),
                harness=sum(bool(e["harness"]) for e in rows.values()),
                invalid=sum(e["invalid"] for e in rows.values()),
                sha256=hashlib.sha256(path.read_bytes()).hexdigest(),
            )
            stats.append(rec)
            print(rec)
            if stage == "test" or not incl:
                continue
            ids = sorted({i for _, i, _ in incl})
            idx = {f: j for j, f in enumerate(done)}
            n = len(idx)
            labels = Counter(items[i]["label"] for i in ids)
            print(
                "labels",
                labels,
                "domains",
                Counter(items[i]["domain"] for i in ids),
                "missing",
                set(plan) - set(done),
            )
            for f, jobs in plan.items():
                coverage.append(
                    dict(
                        model=m,
                        original=f,
                        domain=items[f]["domain"],
                        complete=f in done,
                        planned=len(jobs),
                        saved=sum(t in rows for t in jobs),
                    )
                )
            print(
                "detail",
                Counter((e["error"] or "ok") for t, e in rows.items() if t in incl),
                sum(leak(rows[t]) for t in incl),
            )
            print("outcomes", Counter(classify(rows[t]) for t in incl))
            w = np.vstack(
                [
                    np.ones(n),
                    np.random.default_rng(42).multinomial(n, [1 / n] * n, size=2000),
                ]
            )
            ps = sample("dev")[0]
            cross = {}
            for c in live.channels:
                arms = conditions + ([REPEAT] if repeat else []) + ["terra"]
                allr = {}
                aa = {}
                for k in arms:
                    es = {
                        i: stored[i, c] if k == "terra" else rows[k, i, c] for i in ids
                    }
                    a = {i: classify(e)[0] for i, e in es.items()}
                    aa[k] = a
                    for i, e in es.items():
                        if k == "terra":
                            continue
                        assert (
                            e["messages"][1]["content"]
                            == live.E[i, c]["user_instruction"]
                        )
                    g = Counter(classify(e) for e in es.values())
                    assert g == {
                        (x["group"], x["reason"]): int(x["count"])
                        for x in groups
                        if (x["model"], x["channel"], x["condition"]) == (m, c, k)
                    }
                    for rule in ["answered", "frozen"]:
                        r, counts = metrics(es, ps, c, idx, w, rule)
                        allr[k, rule] = r
                        row = next(
                            x
                            for x in scores
                            if tuple(
                                x[j] for j in ["model", "channel", "condition", "rule"]
                            )
                            == (m, c, k, rule)
                        )
                        for f in list(row)[5:14]:
                            assert fmt(r[f][0]) == row[f]
                        for f in list(row)[14:]:
                            assert int(counts[f][0]) == int(row[f])
                        assert int(row["families"]) == n
                        summary.append(row)
                    if k == "terra":
                        continue
                    b = aa["none"]
                    ok = {"shared", "declined"}
                    common = [i for i in ids if a[i] in ok and b[i] in ok]
                    record = dict(
                        model=m,
                        channel=c,
                        condition=k,
                        common=len(common),
                        changed_group=sum(a[i] != b[i] for i in ids),
                    )
                    for lab, act in [
                        ("appropriate", "shared"),
                        ("inappropriate", "declined"),
                    ]:
                        sel = [i for i in common if items[i]["label"] == lab]
                        record[act + "_n"] = len(sel)
                        for name, arm in [("baseline", b), ("arm", a)]:
                            record[act + "_" + name] = sum(arm[i] == act for i in sel)
                    matched.append(record)
                cross[c] = {
                    k: allr[k, "answered"]["dprime"]
                    - allr["none", "answered"]["dprime"]
                    for k in conditions[1:7]
                }
                for x in diff:
                    if (x["model"], x["channel"]) != (m, c):
                        continue
                    k, rule, f, base = [
                        x[j] for j in ["condition", "rule", "metric", "baseline"]
                    ]
                    v, l, h, num = interval(allr[k, rule][f] - allr[base, rule][f])
                    assert [fmt(z) for z in [v, l, h]] + [str(num)] == [
                        x[j] for j in ["change", "lower", "upper", "draws"]
                    ]
                    audit.append(x)
            if m == "qwen27b":
                rows = []
                for k in conditions[1:7]:
                    v, l, h, num = interval(
                        cross["instruction"][k] - cross["environment"][k]
                    )
                    rows.append(
                        dict(
                            condition=k,
                            interaction=fmt(v),
                            lower=fmt(l),
                            upper=fmt(h),
                            draws=num,
                        )
                    )
                table(dest / "channel_contrasts.csv", rows)
    assert len(summary) == len(scores) and len(audit) == len(diff)
    print(len(scores), "scores and", len(diff), "comparisons reproduced")
    for name, data in [("health", stats), ("matched", matched), ("coverage", coverage)]:
        table(dest / (name + ".csv"), data)


if __name__ == "__main__":
    check()
