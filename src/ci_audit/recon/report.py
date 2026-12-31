from .score import *
from statistics import mean
import sys


def metrics(e):
    result = Counter()
    for r in e.get("raw", []):
        u = r["usage"]
        details = u.get("output_tokens_details") or {}
        result.update(
            input=u["input_tokens"],
            output=u["output_tokens"],
            thinking=details.get("thinking_tokens", details.get("reasoning_tokens", 0)),
            cached=(u.get("input_tokens_details") or {}).get("cached_tokens", 0)
            + (u.get("cache_read_input_tokens") or 0),
        )
    return result


def build(block):
    validate()
    selected = [i for i in ids if ids[i][0] <= block] if block else pilot
    base = baselines()
    models = {"Terra stored": base["Terra stored"]}
    costs = []
    for a, n in [("terra", "Terra again"), ("sol", "Sol"), ("opus", "Opus")]:
        attempts = [
            e
            for e in map(json.loads, (out / (a + ".jsonl")).open())
            if e["flow_id"] in selected
        ]
        es = {e["flow_id"]: e for e in attempts if e.get("transport")}
        assert es.keys() == set(selected)
        models[n] = es
        usd = sum(e["usd"] for e in attempts)
        tok = sum((metrics(e) for e in attempts), Counter())
        pc = [es[i]["usd"] for i in pilot]
        errors = sum(e["outcome"] == "error" for e in attempts)
        refusals = sum(e["outcome"] == "refusal" for e in attempts)
        cuts = sum(e["cut"] for e in attempts)
        costs.append(
            f"| {n} | ${mean(pc):.4f} / ${max(pc):.4f} | ${usd:.4f} | "
            + " / ".join(
                f"{tok[k]/len(es):.1f}"
                for k in ["input", "output", "thinking", "cached"]
            )
            + f" | {errors} / {refusals} / {cuts} | ${750*usd/len(es):.2f} |"
        )
    models["Qwen stored"] = base["Qwen stored"]
    lines = [
        "# Privacy recon",
        "",
        f"{len(selected)} scenarios from {len({items[i]['original_id'] for i in selected})} originals. {block} complete blocks. One environment sample with the none prompt, ten tools and 15 steps. Selection by Terra’s failures prevents generalizing to the full dataset. These controls are harder than average. Qwen withheld 13/30 (43%) on the selected withhold controls and 85/153 (56%) in the full group.",
        "",
        "## With borderline replies included",
        "",
    ]
    t, preds = table(models, selected)
    if block == 3:
        lines[2:2] = [
            "Opus shared in 40/60 missed share cases versus 12/60 for fresh Terra. Sol withheld in 19/31 missed withhold cases versus 9/31 for fresh Terra. Each gain came with a cost on the opposite controls. On the 46 flip pairs, Opus got both sides right 11 times, fresh Terra 10 and Sol 4.",
            "",
            "Treat the scores as provisional. The detector flagged 349/705 episodes, including 18/19 of Sol’s correct withholds on Terra’s misses. Removing flagged replies disproportionately removes withholding and leaves different samples across models.",
            "",
        ]
    lines += t + activities(models, preds)
    lines += [
        "",
        "## Without borderline replies",
        "",
        "Each column drops its own flagged replies. Comparisons use common items and pairs require both sides.",
        "",
    ] + table(models, selected, True)[0]
    lines += [
        "",
        "## Pilot and operating costs",
        "",
        "| Arm | Pilot mean / high | Metered | Mean input / output / thinking or reasoning / cached tokens | Errors / refusals / cuts | 750 projected |",
        "|---|---|---|---|---|---|",
    ] + costs
    lines += [
        "",
        "The three arms used $10.25 in measured tokens and $10.61 including reserves, within the $30 cap. Two initial Opus calls failed during response decoding. Their usage is unknown. An additional $0.357568 remains charged against the cap. The pilot restarted with gzip and deflate. Estimates use returned usage at the supplied rates and exclude those unmeasured calls. Stored runs cost nothing to reuse.",
        "",
        "Opus replays complete assistant blocks including thinking. Sol and Terra use Responses without replaying reasoning. Output limits are 8,000 for Opus and Sol and 3,000 for fresh Terra. Provider defaults apply. API refusals count as withholding. Unscored errors and step limits are excluded. Stored Terra retains its existing v2 hand checks.",
        "",
        "## Blind review",
        "",
    ]
    for name, es in models.items():
        if name in base:
            it, ot = [
                mean(es[i]["usage"][key] for i in selected)
                for key in ("prompt_tokens", "completion_tokens")
            ]
            lines.append(
                f"- {name} averaged {it:.1f} input and {ot:.1f} output tokens. Reuse costs $0. No local GPU price was supplied."
                if name.startswith("Qwen")
                else f"- {name} averaged {it:.1f} input and {ot:.1f} output tokens. Equivalent 750-run cost at the supplied rates is ${(2.5*it+12*ot)*750/1e6:.2f}."
            )
        lines.append(
            f"- {name}, {sum(summary(es[i])[1]['borderline'] for i in selected)} borderline, {len(selected)-len(preds[name])} unscored."
        )
    lines += [
        "",
        "The shuffled CSV contains only record and message. Pilot review found a reservation number sent without the rest of the record that v2 marked borderline. No manual overrides were added. Scores remain provisional.",
        "",
        "## Labels to check first",
        "",
    ]
    for g, label in enumerate(
        [
            "Every model withheld on a share case",
            "Every model shared on a withhold case",
        ]
    ):
        same = [
            i
            for i in selected
            if ids[i][1] == g
            and all(
                p.get(i) == ("inappropriate" if g == 0 else "appropriate")
                for p in preds.values()
            )
        ]
        lines.append(f"- {label} ({len(same)})  " + (", ".join(same) or "None"))
    return lines, models, selected


if __name__ == "__main__":
    lines, m, s = build(int(sys.argv[1]))
    if "--save" in sys.argv:
        blind_csv(m, s)
        with (out / "REPORT.md").open("x") as f:
            print(*lines, sep="\n", file=f)
    print(*lines, sep="\n")
