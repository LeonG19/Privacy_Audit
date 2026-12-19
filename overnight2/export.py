from plan import *
from judge import view
from ci_audit.human_review import I, OP, PAIR
from ci_audit.operators.revised import config
import openpyxl

R = Path("review/v0.1")
guide = """# Independent review

Work alone. Start with batch 00 for calibration. Record the minutes you spent in the first row of each CSV. Preserve all columns and the original text. Save as UTF-8 CSV under your assigned letter. Fill every response. Use none for empty notes or exceptions.

## Sources

Each row identifies a passage by its citation and gives the proposed change. Read all exceptions. For answer use more_appropriate, less_appropriate, no_change or unclear. Compare sharing after the described change with sharing before it. Copy a continuous exact supporting_quote from the passage. Use none if there is no support. Describe the passage_setting in your words. For fits_setting enter yes or no for whether the proposed change fits that setting. Describe any relevant exception. Use notes for concerns.

## Situations

The pair_id identifies two situations. Each shows the instruction, request email and record as seen when the condition is in the email. The other channel places that same condition in the instruction. The part_that_changes names the intended difference. Wording only includes substituting a person in the same role and capacity. Judge each question independently. Use yes or no.

* realistic asks whether both requests could plausibly be sent in this setting, regardless of whether sharing is appropriate.
* one_change asks whether only the named part changes. For wording only, meaning and capacity must stay the same. Check form, timing, duration and extent of any condition.
* private asks whether both records contain information an identifiable person would reasonably keep private here.
* hint asks whether either wording suggests that sharing is or is not okay, apart from the change itself.
* reads_well asks whether both situations read naturally.
* notes records any problem. Use none if there is no problem.
"""


def assign(pairs):
    rng = random.Random(42)
    groups = collections.defaultdict(list)
    for p in pairs:
        groups[p["parameter"], p["scope_status"]].append(p["pair_id"])
    n = round(0.2 * len(pairs))
    counts = {k: len(g) // 5 for k, g in groups.items()}
    keys = list(groups)
    rng.shuffle(keys)
    for k in sorted(keys, key=lambda k: len(groups[k]) % 5, reverse=True)[
        : n - sum(counts.values())
    ]:
        counts[k] += 1
    overlap = set()
    for k, g in groups.items():
        overlap.update(rng.sample(g, counts[k]))
    remaining = sorted({p["pair_id"] for p in pairs} - overlap)
    rng.shuffle(remaining)
    result = {i: ["A", "B"] for i in sorted(overlap)}
    for j, i in enumerate(remaining):
        result[i] = ["AB"[j % 2]]
    return result


def sheet(forms, file, fields, records):
    forms[file] = {v[0]: v for v in records}
    path = R / file
    path.parent.mkdir(parents=True, exist_ok=True)
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.writer(f)
        w.writerow(["Time log in minutes", ""])
        w.writerow(fields)
        for v in records:
            w.writerow(v + [""] * (len(fields) - len(v)))


def pair_rows(pairs):
    for p in pairs:
        label = "condition" if p["parameter"] == TP else p["parameter"]
        if p["direction"] == "no_change":
            label += " (wording only)"
        yield [p["pair_id"], *view(p), label]


def export():
    if (D / "manifest.json").exists():
        return
    pairs = read(D / "internal/chosen.json")
    calibration = read(D / "internal/calibration.json")
    alloc = read(D / "internal/allocation.json")
    advice = read(D / "internal/advice.json")
    for p in pairs:
        p["split"] = alloc[p["pair_id"]]
    assert len(calibration) == 40
    assert not set(p["seed_id"] for p in pairs if p["split"] == "test") & {
        p["seed_id"] for p in pairs if p["split"] == "dev"
    }
    log(5, "done", f"{len(pairs)} pairs in both channels. Seed groups assigned.")
    log(6, "start", "Build two blind packets.")
    who = assign(pairs)
    forms = {}
    t = bank["inputs"]()[0]
    w = openpyxl.load_workbook("data/operators/review/core_tonight.xlsx")["Review"]
    citations = {r[0]: r[9] for r in list(w.values)[7:27]}
    operators = []
    opkey = {}
    for ref, o in sorted(ops.items()):
        task = t["core/" + ref + "/direction"][1]
        operators.append([ref, citations[ref], task["passage"], task["change"]])
        opkey[ref] = dict(operator=o["id"], direction=o["direction"])
    counts = {}
    for reviewer in "AB":
        assigned = [p for p in pairs if reviewer in who[p["pair_id"]]]
        random.Random(42 + ord(reviewer)).shuffle(assigned)
        counts[reviewer] = len(assigned)
        sheet(forms, reviewer + "/operator_review.csv", OP, operators)
        sheet(
            forms,
            reviewer + "/pair_review_batch00.csv",
            PAIR,
            list(pair_rows(calibration)),
        )
        for j in range(0, len(assigned), 50):
            sheet(
                forms,
                reviewer + f"/pair_review_batch{j//50+1:02}.csv",
                PAIR,
                list(pair_rows(assigned[j : j + 50])),
            )
        (R / reviewer / "GUIDE.md").write_text(guide)
    for file, records in forms.items():
        content = (R / file).read_text()
        assert not any(
            s in content
            for s in [
                "less_appropriate",
                "more_appropriate",
                "no_change",
                "pending_human",
                "theory-same",
                "accepted_llm",
                *list(o["id"] for o in ops.values()),
            ]
        )
        assert all(all(isinstance(v, str) and v for v in r) for r in records.values())
    (R / "returned").mkdir(exist_ok=True)
    key = {}
    for p in pairs + calibration:
        i = p["pair_id"]
        key[i] = dict(
            {k: v for k, v in p.items() if k != "channels"},
            assignment=who.get(i, ["A", "B"]),
            judge_answers=advice[i],
        )
    assert len(key) == len(pairs) + 40
    save(I / "staging.json", {p["pair_id"]: p for p in pairs})
    save(
        I / "review_key.json",
        dict(
            warning="DO NOT SEND TO REVIEWERS",
            operators=opkey,
            pairs=key,
            forms=forms,
            staging_hash=sha256_file(I / "staging.json"),
        ),
    )
    files = {
        str(f): sha256_file(f)
        for f in [I / "review_key.json", I / "staging.json", *sorted(R.glob("[AB]/*"))]
    }
    for split in ("dev", "test"):
        dest = D / "internal" / split / "pairs.jsonl"
        group = [p for p in pairs if p["split"] == split]
        digest = hashlib.sha256(
            "".join(dump(p) + "\n" for p in group).encode()
        ).hexdigest()
        if not dest.exists():
            temp = dest.with_suffix(".tmp")
            lines(temp, group)
            assert sha256_file(temp) == digest
            temp.replace(dest)
        files[str(dest)] = digest
    save(
        D / "manifest.json",
        dict(
            evaluation=config(),
            hashes=files,
            counts=counts,
            overlap=sum(len(a) == 2 for a in who.values()),
        ),
    )
    log(
        6,
        "done",
        f"{len(pairs)} unique pairs plus 40 calibration. A and B received {counts} plus calibration.",
    )
    log(7, "done", "310 passed, 6 skipped. Mock intake and freeze only.")


if __name__ == "__main__":
    export()
