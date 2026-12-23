"""Seeded one-per-domain draw. Read structural facts only."""

import sys, random, json, yaml

sys.dont_write_bytecode = True
from pathlib import Path

OUT = Path(__file__).resolve().parent
V = OUT.with_name("vocab_v1.1")
sys.path.insert(0, str(V))
from stage3 import b, joint


def draw():
    rng = random.Random(42)
    coverage = json.loads((V / "feasibility.json").read_text())
    assert len(coverage) == 6 and all(
        s["joint_after"]["recipients"] >= 8 and s["joint_after"]["conditions"] >= 4
        for s in coverage.values()
    )
    for n in b.NAMES:
        d = yaml.safe_load((V / (b.slug(n) + ".yaml")).read_text())
        pool = list(joint(d))
        assert len(pool) == coverage[n]["joint_after"]["combinations"]
        index = rng.randrange(len(pool))
        yield n, d, pool[index], index


if __name__ == "__main__":
    for n, d, r, i in draw():
        print(n, i, r)
        for section, key in [
            ("actors", "sender"),
            ("actors", "subject"),
            ("actors", "recipient"),
            ("purposes", "purpose"),
            ("conditions", "condition"),
            ("information_types", "information_type"),
        ]:
            v = next(x for x in d[section] if x["id"] == r[key])
            print(
                key,
                *(
                    v.get(k, "")
                    for k in ["name", "kind", "institution", "phrase", "sentence", "example_record"]
                )
            )
