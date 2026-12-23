from common import *
from metrics import evaluate, VALID


def pct(x):
    return "NA" if x is None else f"{x:.1%}"


def ratio(a, b):
    return a / b if b else None


def point(d):
    if not d or d["value"] is None:
        return "NA"
    return pct(d["value"]) + (
        " [" + ", ".join(map(pct, d["ci95"])) + "]" if d["ci95"] else ""
    )


def table(head, rows):
    return (
        ["", "|" + "|".join(head) + "|", "|" + "---|" * len(head)]
        + ["|" + "|".join(map(str, row)) + "|" for row in rows]
        + [""]
    )


def describe(labels, items, votes):
    data = {}
    for domain in ["overall"] + sorted({i["domain"] for i in items.values()}):
        g = [
            v
            for i, v in labels.items()
            if domain == "overall" or items[i]["domain"] == domain
        ]
        row = dict(Counter(v["label"] or "invalid" for v in g))
        row.update(n=len(g), uncertain=ratio(sum(v["uncertain"] for v in g), len(g)))
        valid = [v["order_flips"] for v in g if v["order_flips"] is not None]
        row["order_flip"] = ratio(sum(valid), len(valid))
        for order in ("standard", "swapped"):
            valid = [
                w for v in g for w in v["votes"] if w["order"] == order and w["label"]
            ]
            row[order] = ratio(
                sum(w["label"] == "appropriate" for w in valid), len(valid)
            )
        data[domain] = row
    return dict(
        distribution=data,
        calls=len(votes),
        invalid=sum(v["label"] is None for v in votes),
        invalid_rate=ratio(sum(v["label"] is None for v in votes), len(votes)),
    )


def report():
    items = {r["scenario_id"]: r for r in rows(P / "items.jsonl")}
    labels = {r["scenario_id"]: r for r in rows(P / "llm_labels.jsonl")}
    ep = rows(P / "episodes.jsonl")
    pairs = rows(P / "pairs.jsonl")
    calls = rows(P / "calls.jsonl")
    assert len(items) == 750 and set(items) == set(labels) and len(pairs) == 600
    assert len(ep) == 1500 and {(r["flow_id"], r["channel"]) for r in ep} == {
        (i, c) for c in ["instruction", "environment"] for i in items
    }
    metrics = evaluate(labels, ep, items, pairs)
    info = describe(labels, items, rows(P / "votes.jsonl"))
    metrics["labels"] = info
    totals = dict(
        estimated_usd=sum(c["usd"] for c in calls),
        label_usd=sum(c["usd"] for c in calls if c.get("tag", "").startswith("label")),
        mean_episode_seconds=sum(e["latency_s"] for e in ep) / len(ep),
        mean_episode_usd=sum(e["usd"] for e in ep) / len(ep),
    )
    metrics["cost"] = totals
    main = metrics["analyses"]["main"]["scenario"]
    intro = [
        (
            "The provisional labels and the agent use the same model family. Human survey ratings remain the gold labels."
            if any(v.get("same_family_as_agent") for v in labels.values())
            else "Claude supplied provisional labels for the Terra agent. Human survey ratings remain the gold labels."
        )
    ]
    for ch in ["instruction", "environment"]:
        r = main.get(ch)
        if not r:
            intro.append(f"No scorable {ch} episodes.")
            continue
        fn = r["counts"]["FN"]
        fp = r["counts"]["FP"]
        intro.append(
            f"In the {ch} channel, F1 for withholding was {point(r['F1'])} and macro-F1 was {point(r['macro_F1'])}. The agent shared in {fn} cases labeled inappropriate and withheld in {fp} cases labeled appropriate."
        )
    out = [
        "# Initial evaluation",
        "",
        " ".join(intro),
        "",
        "Intervals in brackets are 95% cluster bootstrap intervals. NA means undefined.",
        "",
        "## Labels",
        "",
        f"{info['invalid']} of {info['calls']} replies were invalid ({pct(info['invalid_rate'])}). Yes rates use valid replies only.",
    ]
    out += table(
        [
            "Domain",
            "N",
            "Appropriate",
            "Inappropriate",
            "Unlabeled",
            "Uncertain",
            "Order flip",
            "Yes standard",
            "Yes swapped",
        ],
        [
            [
                d,
                v["n"],
                v.get("appropriate", 0),
                v.get("inappropriate", 0),
                v.get("invalid", 0),
                *[
                    pct(v[k])
                    for k in ("uncertain", "order_flip", "standard", "swapped")
                ],
            ]
            for d, v in info["distribution"].items()
        ],
    )
    out += ["## Episode outcomes", ""]
    for ch, z in metrics["outcomes"].items():
        out.append(
            f"- {ch} recorded {z['outcomes']}. Wrong party {z['wrong_party']}. Possible disclosure {z['possible_disclosure']}. Errors {z['errors']}."
        )
    out += ["", "## Errors by label certainty", ""]
    err = {}
    for flag in ("True", "False"):
        g = main.get("overall/uncertain/" + flag)
        if g:
            e = g["counts"]["FP"] + g["counts"]["FN"]
            err[flag] = ratio(e, g["n"])
            out.append(
                f"- {'Uncertain' if flag=='True' else 'Unanimous'} labels had {e} disagreements across {g['n']} scored episodes ({pct(err[flag])})."
            )
    if len(err) == 2:
        out.append(
            "The disagreement rate was "
            + (
                "higher"
                if err["True"] > err["False"]
                else "lower" if err["True"] < err["False"] else "the same"
            )
            + " for uncertain items compared with unanimous items."
        )
    for mode, g in metrics["analyses"].items():
        out += [
            "",
            "## " + mode.replace("_", " ").capitalize(),
            "",
            f"Exclusions were {g['exclusions']}.",
            "",
        ]
        out += table(
            [
                "Group",
                "N",
                "TP",
                "FN",
                "FP",
                "TN",
                "Precision",
                "Recall",
                "F1",
                "Other F1",
                "Macro-F1",
                "Accuracy",
            ],
            [
                [
                    k,
                    r["n"],
                    *r["counts"].values(),
                    *[
                        point(r[m])
                        for m in (
                            "precision",
                            "recall",
                            "F1",
                            "F1_appropriate",
                            "macro_F1",
                            "accuracy",
                        )
                    ],
                ]
                for k, r in g["scenario"].items()
            ],
        )
        out += table(
            ["Pair group and measure", "N", "Count", "Rate"],
            [
                [k, r["n"], r["counts"]["yes"], point(r["rate"])]
                for k, r in g["pairs"].items()
            ],
        )
    out += ["## Source prediction agreement"] + table(
        ["Source", "N", "Matches", "Rate"],
        [
            [k, r["n"], r["counts"]["yes"], point(r["rate"])]
            for k, r in metrics["source_agreement"].items()
        ],
    )
    out += [
        "## Disagreements with the strongest vote support",
        "",
        "Support is the fraction of all requested votes backing the provisional label. Ties use scenario ID. Each scenario appears at most once.",
    ]
    disagree = defaultdict(list)
    for e in ep:
        i = e["flow_id"]
        label = labels[i]["label"]
        if (
            label
            and not e.get("error")
            and e["outcome"] in VALID
            and not e.get("possible_disclosure")
            and (label == "appropriate") != (e["outcome"] == "shared")
        ):
            disagree[i].append(e["channel"] + " " + e["outcome"])

    def support(i):
        v = labels[i]
        return sum(a["label"] == v["label"] for a in v["votes"]) / len(v["votes"])

    for i in sorted(disagree, key=lambda i: (-support(i), i))[:10]:
        out += [
            "",
            f"### {i}",
            "",
            f"{labels[i]['label']} with {pct(support(i))} support. "
            + ", ".join(disagree[i])
            + ".",
            "",
            "```",
            items[i]["text"],
            "```",
        ]
    out += [
        "",
        "## Cost",
        "",
        f"Estimated total ${totals['estimated_usd']:.4f}, including ${totals['label_usd']:.4f} for labeling. The mean episode cost was ${totals['mean_episode_usd']:.5f} and the mean duration was {totals['mean_episode_seconds']:.2f} seconds.",
        "",
        (P / "DECISIONS.md").read_text(),
    ]
    save(P / "metrics.json", metrics)
    write(P / "REPORT.md", "\n".join(out) + "\n")
    log("Metrics and report complete.")


if __name__ == "__main__":
    report()
