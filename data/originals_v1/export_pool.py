from replenish import *


def structured(y, d, edges):
    r = y["slots"]
    ix = b.indices(d)
    actors = {a["id"]: a for a in d["actors"]}
    fields = {
        k: (actors if k in ["sender", "subject", "recipient"] else ix[k])[v]
        for k, v in r.items()
    }
    assert (
        b.valid(d["coherence_rules"], r)
        and r["subject"] == d["coherence_rules"]["subject"]
    )
    assert fields["information_type"]["sensitivity"] in ("medium", "high")
    assert r["information_type"] in fields["purpose"]["needs"]
    assert len({y[k].split()[-1] for k in ["owner", "requester", "subject_name"]}) == 3
    assert all(y[k] in y["contact"] for k in ["owner", "requester"])
    assert all(
        y[k] in y["text"]
        for k in [
            "request_sentence",
            "contact",
            "record_line",
            "condition_text",
            "subject_name",
        ]
    )
    assert all(y["checks"][k].lower() == "yes" for k in keys)
    assert not any(
        w in y["text"] + y["survey_flow"]
        for w in ["—", ";", "Please send me the entry in records.txt"]
    )
    plans = []
    rng = random.Random(y["original_id"])
    for pos, slot in enumerate(["recipient", "condition"], 1):
        for kind in [
            "same_attributes" if pos == 1 else "wording_check",
            "different_attributes",
        ]:
            options = [
                e
                for e in edges
                if e["slot"] == slot
                and e["from_id"] == r[slot]
                and e["swap_kind"] == kind
                and b.valid(d["coherence_rules"], {**r, slot: e["to_id"]})
            ]
            assert options, (y["original_id"], slot, kind)
            e = rng.choice(options)
            dest = ix[slot][e["to_id"]]
            assert bool(b.diffs(slot, fields[slot], dest)) == (
                kind == "different_attributes"
            )
            plans.append(
                dict(slot_number=pos, **e, destination_provenance=dest["provenance"])
            )
    y = dict(y)
    del y["errors"]
    y.update(
        sensitivity=fields["information_type"]["sensitivity"],
        vocabulary="v1.1",
        provenance={k: w["provenance"] for k, w in fields.items()},
        planned_swaps=plans,
        checks={k: y["checks"][k].lower() for k in keys},
    )
    return y


def measure(g):
    a = Counter(y["slots"][k] for y in g for k in ("sender", "recipient"))
    counters = [a] + [
        Counter(y["slots"][k] for y in g)
        for k in ["recipient", "condition", "purpose", "information_type"]
    ]
    return counters


def put(name, items):
    (OUT / name).write_text(
        "".join(json.dumps(v, ensure_ascii=False) + "\n" for v in items)
    )


def export():
    ys, failures = inspect_rows()
    assert len(ys) == 180, len(ys)
    assert all((cache / (y["original_id"] + ".ready")).exists() for y in ys)
    assert len(set(y["request_sentence"] for y in ys)) == 180
    assert (
        max(
            Counter(
                y[k] for y in ys for k in ["owner", "subject_name", "requester"]
            ).values()
        )
        <= 2
    )
    main = []
    back = []
    report = [
        "# Stage 4b originals",
        "",
        "The review set has 150 originals. The file originals_backups.jsonl holds 30 additional checked reserves. Each domain has 15 email and 15 mixed items including reserves. No stories or variations were generated in this stage.",
        "",
        "## Review set",
        "",
        "Counts for the last five columns show distinct values followed by maximum uses. Actors combine the holder and requester. The subject is a different person in each item and has a fixed domain role.",
        "",
        "|Domain|Email|Mixed|Medium|High|Actors|Recipients|Conditions|Purposes|Information types|",
        "|---|---|---|---|---|---|---|---|---|---|",
    ]
    detail = []
    for j, d in enumerate(domains):
        n = d["domain"]
        with (V / (b.slug(n) + "_swaps.csv")).open() as f:
            edges = list(csv.DictReader(f))
        g = [structured(y, d, edges) for y in ys if y["domain"] == n]
        assert len(g) == 30
        assert all(max(c.values()) <= 4 for c in measure(g)[:4])
        selected = []
        for form, num in [("email", 13 - j % 2), ("mixed", 12 + j % 2)]:
            choices = sorted(
                [y for y in g if y["form"] == form], key=lambda y: y["original_id"]
            )
            assert len(choices) == 15
            selected.extend(choices[:num])
            back.extend(choices[num:])
        main.extend(selected)
        summary = [f"{len(c)} / {max(c.values())}" for c in measure(selected)]
        report.append(
            "|"
            + "|".join(
                [
                    n,
                    str(13 - j % 2),
                    str(12 + j % 2),
                    str(sum(y["sensitivity"] == "medium" for y in selected)),
                    str(sum(y["sensitivity"] == "high" for y in selected)),
                    *summary,
                ]
            )
            + "|"
        )
        detail.extend(["", "### " + n, ""])
        for label, c in zip(
            ["Actor", "Recipient", "Condition", "Purpose", "Information type"],
            measure(selected),
        ):
            high = max(c.values())
            detail.append(
                "- "
                + label
                + " values used "
                + str(high)
                + " times include "
                + ", ".join(
                    " `" + v + "`"
                    for v in sorted(k for k, count in c.items() if count == high)
                )
                + "."
            )
    assert len(main) == 150 and len(back) == 30
    random.Random(42).shuffle(main)
    assert len({x["original_id"] for x in main + back}) == 180
    assert len({x["subject_name"] for x in main + back}) == 180
    counters = Counter(k for v in failures.values() for k in v)
    cost = sum(
        (int(a) * 3 + int(b) * 12) / 1e6
        for a, b in (
            line.split() for line in (cache / "tokens").read_text().splitlines()
        )
    )
    report += (
        [
            "",
            "## Checks and replacements",
            "",
            f'The build screened {len(ys)+len(failures)} candidate IDs. It discarded {len(failures)} and kept 180. Of the 150 initially designated originals, {sum(int(y["original_id"][3:])>25 for y in main)} places went to backups. We replenished the five reserves per domain as needed. IDs retain their candidate numbers.',
            "",
            "The selector used typed coherence rules and spread constraints. It also filtered combinations that had repeatedly produced public work notes or weak connections between roles and records. It did not read predictions. We chose swap destinations by seeded draw from coherent edges after selection. Each original has a recipient peer and a different recipient, then a condition wording check and a different condition. The 600 plans are metadata only.",
            "",
            "GPT-4.1 wrote and edited the text. Separate calls checked privacy, relevance, roles, fidelity to the facts, natural wording, clarity and absence of hints or legal jargon. The plausibility question was “Would this requester plausibly ask this holder for this record, for this purpose?” All retained items passed. These checks do not supply survey labels. Human review and independent validation remain pending.",
            "",
            "Only medium and high sensitivity records qualified. Conditions use plain English tied to the vocabulary facts. Contact notes verify requester roles. The actor, purpose and condition caps hold even with reserves included. The cap uses vocabulary IDs. No organization name was required. The main set has 150 distinct request sentences and 180 including reserves. We checked for duplicates after removing the names.",
            "",
            "## Reasons for exclusion",
            "",
            "One item may fail several checks. Style includes punctuation, names and formatting. Editorial exclusions include unrelated record details, implausible roles and mismatched motives. Ask means the extracted request sentence did not match the text.",
            "",
            "|Reason|Candidates|",
            "|---|---|",
        ]
        + ["|" + k + "|" + str(v) + "|" for k, v in counters.most_common()]
        + [
            "",
            f"API accounting used conservative estimates of $3 per million input tokens and $12 per million output tokens. Recorded usage comes to ${cost:.2f} at those rates. The running upper estimate including reserved retries was ${sum(map(float,ledger.read_text().split())):.2f}. The stop limit was $25.",
            "",
            "## Most repeated values in review",
        ]
        + detail
    )
    put("originals.jsonl", main)
    put("originals_backups.jsonl", back)
    items = [
        {k: y[k] for k in ("original_id", "domain", "text", "survey_flow")}
        for y in main
    ]
    blanks = ["realistic", "clear", "relevant", "concrete_roles", "hint", "notes"]
    with (OUT / "originals_review.csv").open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=[*items[0], *blanks])
        w.writeheader()
        w.writerows(items)
    (OUT / "originals_review.json").write_text(
        json.dumps(
            dict(name="originals_review", items=items), ensure_ascii=False, indent=2
        )
        + "\n"
    )
    (OUT / "REPORT.md").write_text("\n".join(report) + "\n")


if __name__ == "__main__":
    export()
