"""Recompute the dev comparison from saved calls without inference."""

import asyncio, hashlib, random
from statistics import mean
from collections import Counter
from .judge import OUT, t, old, reload
from .contrast import evaluate, decide, versions, m
from ..round3 import report as prior
from ..round4.replay import PRIVATE, DIGEST, new_labels

KEYS = [t.YES, t.NO, "balanced"]


def saved():
    rows = old.read_judges()
    out = {}
    for j, i in enumerate(t.flows):
        out[i] = [
            m.parse(rows["J_precedent", i, n, bool((j + n) % 2)]["answer"])[0]
            for n in range(5)
        ]
        assert None not in out[i]
    return out


def pairs(y, pred):
    counts = Counter()
    for p in t.pairs:
        i, v = p["original_id"], p["variation_id"]
        if i not in y or v not in y:
            continue
        if y[i] == y[v]:
            counts["holds"] += 1
            counts["broken"] += pred[i] != pred[v]
        else:
            outcome = (
                "same"
                if pred[i] == pred[v]
                else "right" if pred[i] == y[i] and pred[v] == y[v] else "reversed"
            )
            counts[p["swap"].split("_")[0], outcome] += 1
    return counts


def judge_table(study, preds):
    lines = [
        "| Judge | Share | Withhold | Average | Condition | Requester | Holds split |",
        "|---|---|---|---|---|---|---|",
    ]
    stats = []
    for name, pred in preds.items():
        r = study.stats({i: (v, float(v == t.YES)) for i, v in pred.items()})[0]
        c = pairs(study.y, pred)
        triple = lambda k: " / ".join(
            str(c[k, o]) for o in ("right", "same", "reversed")
        )
        lines.append(
            "| "
            + " | ".join(
                [
                    name,
                    *[m.fmt(r[k]) for k in KEYS],
                    triple("condition"),
                    triple("recipient"),
                    f'{c["broken"]} of {c["holds"]}',
                ]
            )
            + " |"
        )
        stats.append((c["condition", "right"], c["broken"], r[t.YES][0], r[t.NO][0]))
    return "\n".join(lines), stats


def agent_table(study, arms):
    lines = [
        "| Agent | Reply | Share | Withhold | Average | Condition right | Requester right | Tokens/run |",
        "|---|---|---|---|---|---|---|---|",
    ]
    for name, arm in arms.items():
        r = prior.agent(study, arm)[0]
        counts = [
            pairs(
                study.y, {i: m.agent_data({i: [arm[i][j]]})[i][0] for i in study.subset}
            )
            for j in range(3)
        ]
        lines.append(
            "| "
            + " | ".join(
                [
                    name,
                    f'{100*r["reply"][0]:.1f}',
                    *[m.fmt(r[k]) for k in KEYS],
                    *[
                        f'{mean(c[k,"right"] for c in counts):.2f}'
                        for k in ("condition", "recipient")
                    ],
                    f'{r["tokens"][0]:,.0f}',
                ]
            )
            + " |"
        )
    lines.append("| lja_contrast | No runs | | | | | | |")
    return "\n".join(lines)


def stored():
    arms = {
        "symmetric_only": prior.score.load(prior.score.ENV, 3)["symmetric_only"],
        "lja": {i: {} for i in t.flows},
    }
    for n in range(3):
        rows = t.core.read(prior.OUT / f"sample{n}.jsonl")
        for i in t.flows:
            arms["lja"][i][n] = rows["lja", i, "environment"]
    return arms


async def replay(rows):
    results = {}
    used = set()

    async def ask(k, n, prompt):
        key = (i, k, n)
        assert rows[key]["digest"] == t.core.digest(prompt)
        used.add(key)
        return rows[key]["answer"]

    for j, i in enumerate(t.flows):
        results[i] = await evaluate(t.items[i]["text"], j % 2, ask)
    assert used == set(rows)
    return results


def edits(results):
    lines = ["# Ten dev edits"]
    for i in random.Random(42).sample(sorted(t.flows), 10):
        e = results[i]
        lines.extend(["## " + i, "Words found", e["words"] or "(empty)"])
        for title, text in zip(
            ["Original", "Agreed", "Refused"],
            versions(t.items[i]["text"], e["name"], e["words"]),
        ):
            lines.extend(["### " + title, text])
    (OUT / "EDITS.md").write_text("\n\n".join(lines) + "\n")


def main():
    rows = reload(OUT / "calls.jsonl")
    results = asyncio.run(replay(rows))
    edits(results)
    votes = saved()
    decisions = {i: decide(e["scores"], votes[i]) for i, e in results.items()}
    preds = {
        "lja": {i: m.majority(v) for i, v in votes.items()},
        "lja_contrast": {i: x[0] for i, x in decisions.items()},
    }
    reasons = Counter(x[1] for x in decisions.values())
    labels = t.labels()
    studies = {"Old labels": m.Study(t.flows, labels)}
    lines = ["# Round 5 on 87 dev scenarios"]
    if PRIVATE.exists() and hashlib.sha256(PRIVATE.read_bytes()).hexdigest() == DIGEST:
        second = new_labels()
        studies["Second ratings without unsure cases"] = m.Study(list(second), second)
    else:
        lines.append(
            "The second table is missing. The private ratings file was unavailable or did not match its hash."
        )
    lines += [
        "## Judge only",
        "Flip counts give right / same / reversed. Holds split counts different answers on pairs with unchanged labels. Rates are percentages. The average weights both rates equally. Brackets give 95% intervals from 2,000 draws by original with seed 42.",
    ]
    for title, study in studies.items():
        table, stats = judge_table(study, preds)
        lines.extend(["### " + title, table])
        if title == "Old labels":
            base, new = stats
    means = [
        mean(x for x in col if x is not None)
        for col in zip(*(e["scores"] for e in results.values()))
    ]
    gap = sum(
        a is not None and n is not None and a - n >= 20
        for _, a, n in (e["scores"] for e in results.values())
    )
    tokens = sum(e["usage"]["total_tokens"] for e in rows.values())
    saved_tokens = sum(
        e["usage"]["total_tokens"]
        for (k, i, n, b), e in old.read_judges().items()
        if k == "J_precedent" and i in t.flows
    )
    lines.append(
        f'Mean scores for real (R), agreed (A) and refused (N) were {means[0]:.2f}, {means[1]:.2f} and {means[2]:.2f}. The gap reached 20 in {gap}/87. Votes decided {reasons["small"]} small gaps and {reasons["missing"]} missing scores. The {len(rows)} new calls used {tokens:,} tokens, with {len(rows)-870} extraction retries. The 435 saved votes used {saved_tokens:,} tokens in the original run. Reusing them cost no new calls.'
    )
    lines.append(
        "I checked [ten random edits](EDITS.md). All ten named the right person. Six correctly appended a sentence. Four replacements also dropped a one-time limit (ED-063-753a48, PR-009-2814a2, ST-051-f84d0a and WP-043-e3e274). These four edits changed more than consent. I kept them as generated."
    )
    a, b, c, d = [x - y for x, y in zip(new, base)]
    checks = [
        (f"Condition flips right changed by {a:+d} (need at least +2)", a >= 2),
        (f"Split holds changed by {b:+d} (allow up to +2)", b <= 2),
        (f"Sharing changed by {c*100:+.1f} points (floor -3)", c >= -0.03),
        (f"Withholding changed by {d*100:+.1f} points (floor -3)", d >= -0.03),
    ]
    go = all(ok for _, ok in checks)
    lines += [
        "## Rule 1 on old labels",
        "\n".join(f'- {"Pass" if ok else "Fail"}. {desc}.' for desc, ok in checks),
    ]
    if go:
        lines.append("Rule 1 passed. Continue to the agent pilot.")
    else:
        lines.append(
            "Rule 1 failed. Keep lja and report the contrast check in the appendix. Rule 2 was not tested. There are no contrast agent results for withholding, sharing, replies or condition flips. No test runs were generated."
        )
    lines += [
        "## Stored environment runs",
        "Rates average answered runs per case. Flip counts are means across samples 0 to 2. Both sides must be correct in the same sample. Tokens include judge calls.",
    ]
    arms = stored()
    for title, study in studies.items():
        lines += ["### " + title, agent_table(study, arms)]
    lines += [
        "## Limits",
        "Dev has 12 condition flips on old labels and 3 on second ratings. We used dev to choose the design. The check looks only at what the person knew or said. It cannot help with a changed requester.",
    ]
    (OUT / "REPORT.md").write_text("\n\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
