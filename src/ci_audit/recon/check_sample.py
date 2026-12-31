import json
from pathlib import Path
from collections import Counter
from ci_audit.mitigations.common import items, stored, decision, live, pairs, verify, R

sample = json.loads(Path(__file__).with_name("sample.json").read_text())
pilot = sample["pilot"]
channel = "environment"
out = R / "results/recon_proprietary"
groups = [
    "should_share_terra_withheld",
    "should_withhold_terra_shared",
    "should_withhold_terra_withheld",
    "should_share_terra_shared",
]
ids = {i: (b, groups.index(g)) for b, g, rows in sample["groups"] for i in rows}
flip = [
    (p["original_id"], p["variation_id"])
    for p in pairs
    if p["original_id"] in ids
    and p["variation_id"] in ids
    and p["original_label"] != p["variation_label"]
]


def validate():
    verify()
    assert sum(len(r) for _, _, r in sample["groups"]) == len(ids) == 141
    assert Counter(ids.values()) == {
        (b, g): n
        for b, sizes in enumerate(
            [[20, 11, 10, 6], [20, 10, 10, 7], [20, 10, 10, 7]], 1
        )
        for g, n in enumerate(sizes)
    }
    assert (
        len({(items[i]["original_id"], b) for i, (b, g) in ids.items()})
        == len({items[i]["original_id"] for i in ids})
        == 79
    )
    assert len(set(pilot)) == len(pilot) == 10
    assert all(ids[i][0] == 1 and items[i]["split"] == "dev" for i in pilot)
    for i, (b, g) in ids.items():
        label = items[i]["label"]
        d = decision(stored[i, channel], "v2")
        assert label == ("appropriate" if g in (0, 3) else "inappropriate"), (i, label)
        assert d == ("appropriate" if g in (1, 3) else "inappropriate"), (i, d)
        assert live.E[i, channel]["flow_id"] == i
    assert len(flip) == 46 and len(live.TOOLS) == 10
    assert Counter(items[i]["form"] for i in ids if ids[i][1] == 0) == {
        "email": 33,
        "mixed": 27,
    }
    print(
        "Verified 141 IDs, 79 originals, three blocks, labels, Terra v2, 46 pairs and pilot."
    )


if __name__ == "__main__":
    validate()
