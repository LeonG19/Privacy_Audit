"""Trace changed votes on the common dev scenarios, with no inference."""

from .metrics import *


def plan(study, judges, agent):
    records = []
    for i in sorted(flows):
        row = dict(
            scenario_id=i,
            family=items[i]["original_id"],
            label=study.y[i],
            requester_found=lookup(baseline()[i]),
            none=agent["none"][i][0],
        )
        for k, values in judges.items():
            row[k] = values[i][0]
        a, b = row["J_full"], row["J_precedent"]
        row["examples"] = (
            "unchanged"
            if a == b
            else ("fixed " if b == row["label"] else "introduced ")
            + ("missed share" if row["label"] == YES else "false share")
        )
        records.append(row)
    writecsv(OUT / "case_review.csv", records)
    contrasts = []
    for pair in pairs:
        i, v = pair["original_id"], pair["variation_id"]
        if i not in study.y or v not in study.y or study.y[i] == study.y[v]:
            continue
        entry = dict(
            original=i,
            variation=v,
            change=pair["swap"],
            original_label=study.y[i],
            variation_label=study.y[v],
        )
        for arm, pred in {**judges, **agent}.items():
            a, b = pred[i][0], pred[v][0]
            entry[arm] = (
                "missing"
                if not a or not b
                else "same" if a == b else "right" if a == study.y[i] else "reversed"
            )
        contrasts.append(entry)
    writecsv(OUT / "contrasts.csv", contrasts)
    counts = Counter(r["examples"] for r in records)
    d = study.paired(judges["J_full"], judges["J_agent"])[0]
    effects = []
    for found in [True, False]:
        group = [r for r in records if r["requester_found"] == found]
        changed = [r for r in group if r["J_agent"] != r["J_full"]]
        better = sum(r["J_full"] == r["label"] for r in changed)
        effects.append(
            f"Among {len(group)} cases where the baseline {'found' if found else 'did not find'} the requester in contacts before sending, full text corrected {better} votes and introduced {len(changed)-better} errors compared with the evidence judge."
        )
    return [
        "## What to do next",
        "1. **Review recipient changes first.** Have two reviewers independently mark the sentence that justifies changing the decision on each recipient pair. Include the wording-only changes. Use the [contrast results](contrasts.csv) only after blind review. Hide model answers. Check the four decision and detector disagreements in the [round 2 review](ROUND2_REVIEW.pdf) separately. Preserve the original labels and rerun scoring when new labels arrive.",
        f"2. **Test which facts matter.** Full text versus agent evidence changed balanced accuracy by {fmt(d['balanced'])} points. "
        + " ".join(effects)
        + " This is descriptive. The cases differ. Compare the same request with and without the exact recipient role, purpose and permission sentence, changing one fact at a time. A lookup alone cannot show whether the agent understood a restriction.",
        f"3. **Check the cost of examples.** Against full text, examples corrected {counts['fixed false share']} false shares and {counts['fixed missed share']} missed shares. They introduced {counts['introduced false share']} false shares and {counts['introduced missed share']} missed shares. These are judge votes, not deliveries. Review the [case list](case_review.csv) and [paired contrasts](contrasts.csv) before testing examples with a fixed evidence set. Track both error directions, recipient pairs, AUC and reply rate. Require evidence of better separation before adopting a change.",
        "4. **Keep the comparison fair.** Compare against none and symmetric_only on the same items and seeds. Keep the card until a matched test shows information loss. Delay adding a separate judge unless its advantage survives rescoring. Do not use the held-out split to tune choices.",
    ]
