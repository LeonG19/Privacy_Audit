from base import *
import ast, shutil

sys.path.append(str(R / "survey_build"))
from plan import pool, docs

tree = ast.parse((R / "survey_build/export.py").read_text())
exec(
    ast.unparse(
        next(
            node
            for node in tree.body
            if isinstance(node, ast.FunctionDef) and node.name == "split"
        )
    )
)
active = {x["original_id"] for x in I.values()}
splits = split(active, sorted(set(pool) - active))
dst = R / "data/human_final"
dst.mkdir(exist_ok=True)
labels = {x["scenario_id"]: x for x in readcsv(L)}
audit = {x["pair_id"]: x for x in json.loads(K.read_text())}
review = {x["pair_id"]: x for x in readcsv(V)}
bad = {x["scenario_id"] for x in readcsv(P / "leftover_text.csv")}
scenarios = {}
pairs = []
for i, r in labels.items():
    o = r["original_id"]
    s = {
        k: r[k]
        for k in "scenario_id original_id role domain form swap label labeler realistic one_change private hint reads_well clear relevant concrete_roles text_error_in_notes notes".split()
    }
    s.update(
        text=I[i]["text"],
        split=splits[o],
        swap_kind=audit[i]["swap_kind"] if i != o else "",
        clean="yes" if r["clean"] == "yes" and i not in bad else "no",
        leftover_text=i in bad,
    )
    assert s["text"] and s["label"]
    scenarios[i] = s
    if i != o:
        y = review[i]
        pairs.append(
            dict(
                pair_id=i,
                original_id=o,
                variation_id=i,
                original_text=y["situation_A"],
                variation_text=y["situation_B"],
                part_that_changes=y["part_that_changes"],
                swap=r["swap"],
                swap_kind=s["swap_kind"],
                split=splits[o],
                original_label=labels[o]["label"],
                variation_label=r["label"],
                label_change=r["label_change"],
            )
        )
assert len(scenarios) == 750 and len(pairs) == len(review) == 600
for p in pairs:
    for role in ["original", "variation"]:
        s = scenarios[p[role + "_id"]]
        assert (
            s["text"] == p[role + "_text"]
            and s["label"] == p[role + "_label"]
            and s["split"] == p["split"]
        )
a, b, c = [dst / x for x in ["scenarios.jsonl", "pairs.jsonl", "labels.csv"]]
for path, rows in [(a, list(scenarios.values())), (b, pairs)]:
    write(path, "".join(json.dumps(x, ensure_ascii=False) + "\n" for x in rows))
    assert lines(path) == rows
if not c.exists():
    shutil.copyfile(L, c)
assert sha(c) == sha(L)
clean = sum(x["clean"] == "yes" for x in scenarios.values())
write(
    dst / "README.md",
    f"""# Human review of information sharing

Internal research only. These files must not go to survey participants. The labels are provisional until the survey replaces them.

The six domains each contain 25 originals and 100 variations. Each original has four variations. The survey export split keeps families together, with 150 scenarios in development and 600 in test. The text matches the packet, including wording issues.

Each pair was reviewed by one person. Leon reviewed 300 pairs, Samantha 150 and Enrique 150. The original uses the pair review label. WP-042 had two reviewers across its four pairs. Count its original in totals only. Assignments differ, so comparisons between reviewers can reflect item differences.

## Files

* scenarios.jsonl contains one scenario per line. scenario_id identifies the text and original_id links its family. role distinguishes originals from variations. domain and form describe setting and message format. swap and swap_kind describe what changed. split comes from the survey export. text is the complete reviewed scenario. label and labeler give the human judgment and reviewer. realistic, one_change, private, hint, reads_well, clear, relevant and concrete_roles are review answers. Blank means unavailable or inapplicable. notes contains reviewer comments. text_error_in_notes flags wording concerns. leftover_text flags possible surviving roles or conditions. clean requires the CSV quality flag and no leftover hit. The phrase search can miss paraphrases or flag valid repetitions.
* pairs.jsonl links both IDs, both texts and both labels. pair_id equals variation_id. part_that_changes names the reviewed change. label_change is changes or same. It is blank if either label is unsure.
* labels.csv is a byte copy of the final review table. expected_action maps appropriate to share and inappropriate to withhold. Unsure is excluded from accuracy. original_label gives the family label. first_pass_label and first_pass_labeler describe the earlier review. label_was_replaced and label_in_first_file track revisions. needs_agent_run marks the 150 additions to the first file, independent of execution status. llm_label and llm_uncertain are earlier comparison fields. The original clean column precedes the leftover check.

## Counts

Originals have 112 appropriate, 37 inappropriate and 1 unsure label. Variations have 438 appropriate, 147 inappropriate and 15 unsure labels. Labels change on 120 pairs, stay the same on 465 and are uncertain on 15. There are 459 initial clean rows. The screen flagged {len(bad)} variations and left {clean} clean rows.

## SHA256

"""
    + "".join(f"- {f.name} `{sha(f)}`\n" for f in [a, b, c]),
)
log(f"Dataset verified. 750 scenarios, 600 pairs, {clean} clean rows.")
