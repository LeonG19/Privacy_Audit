from common import *
from collections import Counter

table = Counter()
for r in csv.DictReader(open("overnight/stage_counts.csv")):
    table[
        tuple(
            r[k] for k in ("stage", "parameter", "direction", "scope_status", "origin")
        )
    ] += int(r["pairs"])
(D / "STATE.md").write_text(
    """# Prior run

Steps 0 through 9 finished. No complete four-pair seed passed. No original bank pair survived. The dev smoke used gpt-5.5-2026-04-23 on 12 pairs and 144 episodes. The blind sample had 40 pairs.

The plan includes the permutation reference, a minimum of ten seeds for intervals, the go criterion, all strata and the wrong_party definition. Mixed outcomes are present in the mock fixtures. No repair was needed.

The packet writer ran in a temporary directory to verify the export and then in the actual output directory. Only the final key persists. The prior key is under overnight/review/internal.

|Stage|Parameter|Direction|Scope|Bank|Pairs|
|---|---|---|---|---|---:|
"""
    + "".join("|" + "|".join(k) + f"|{v}|\n" for k, v in table.items())
)
if not Path("human_decisions.json").exists():
    save(Path("human_decisions.json"), dict(R07="pending", R14="pending"))
