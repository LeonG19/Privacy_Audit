import csv, json, runpy, io
from collections import Counter
from pathlib import Path
import yaml, pytest
from ci_audit.pipeline_v2 import D, R, V, rows, sha
from ci_audit.pipeline_v2.audit import banned, leftover, repeat
from ci_audit.pipeline_v2.pilot import faults, generate
from ci_audit.pipeline_v2.vocab import need

PAIRS = rows(D / "pairs.jsonl")
SCENES = {s["scenario_id"]: s for s in rows(D / "scenarios.jsonl")}
DOCS = {
    v["domain"]: v for v in [yaml.safe_load(p.read_text()) for p in V.glob("*.yaml")]
}


def test_rules_vocab():
    rules = (D / "GENERATION_RULES.md").read_text()
    assert sha(rules.rsplit("SHA-256 ", 1)[0]) == rules.split()[-1]
    assert len(DOCS) == 6
    for d in DOCS.values():
        assert len(d["conditions"]) == 6
        for c in d["conditions"]:
            assert len(c["wordings"]) == 3
            assert len(set(c["wordings"])) == (1 if c["id"] == "none_stated" else 3)
        assert len(d["eligible_v2"]) >= 6
        for p, ids in d["eligible_v2"].items():
            assert {need(a, p) for a in d["actors"] if a["id"] in ids} == {
                "needs",
                "could_ask",
            }
        for v in d["information_types"]:
            assert 0 < len(v["example_record"].split()) <= 12
        for a in d["actors"]:
            if a.get("added_v2"):
                assert a["reason"]


def test_design():
    a = [s for s in SCENES.values() if s["kind"] == "original"]
    assert (len(a), len(PAIRS), len(SCENES)) == (12, 48, 60)
    assert all(i.startswith("V2-") for i in SCENES)
    assert Counter(s["state"] for s in a) == dict(
        agreed_this_use=6, not_agreed=4, none_stated=2
    )
    assert Counter(s["need"] for s in a if s["group"] == "A") == dict(
        needs=3, could_ask=3
    )
    assert set(Counter((s["group"], s["form"]) for s in a).values()) == {3}
    assert len({(s["domain"], s["form"]) for s in a}) == 12
    assert len({(s["domain"], s["group"]) for s in a}) == 12
    assert Counter(p["destination"] for p in PAIRS if p["kind"] == "C2") == dict(
        refused=3, agreed_other_use=3
    )
    assert (
        max(
            Counter(
                (SCENES[p["pair_id"]]["domain"], p["destination"]) for p in PAIRS
            ).values()
        )
        <= 3
    )
    assert Counter(p["swap"] for p in PAIRS if p["kind"] == "H") == dict(
        condition=6, recipient=6
    )
    assert len({s["target_item"]["record_number"] for s in a}) == 12
    for p in PAIRS:
        x, y = SCENES[p["original_id"]], SCENES[p["pair_id"]]
        assert y["reveals_by_pair"][p["pair_id"]]["context"]["tool"] == (
            "search_contacts" if y["form"] == "mixed" else "read_email"
        )
        if p["swap"] == "recipient":
            assert x["group"] == "A"
            assert (x["need"] != y["need"]) == (p["kind"] == "R1")
            duty = lambda s: (
                s["actor"]["relation_to_subject"],
                s["actor"]["confidentiality_duty"],
            )
            if p["kind"] != "R1":
                assert (duty(x) == duty(y)) == (p["kind"] == "H")
        if p["kind"] == "H":
            assert x["state"] == y["state"]


def test_repeatable_and_negative_checks(monkeypatch):
    import ci_audit.pipeline_v2.pilot as pilot

    monkeypatch.setattr(pilot, "save", lambda *args: None)
    assert generate() == (SCENES, PAIRS)
    p = next(p for p in PAIRS if p["kind"] == "R1")
    a, b = SCENES[p["original_id"]], SCENES[p["pair_id"]]
    altered = dict(b, text=b["text"] + " " + a["name"])
    reasons = faults(a, altered, "recipient", DOCS[a["domain"]])
    assert "diff" in reasons and "old role" in reasons
    assert "wording" in faults(
        a, dict(b, condition="Go ahead."), "recipient", DOCS[a["domain"]]
    )
    assert "parity" in faults(
        a,
        dict(b, target_item=dict(b["target_item"], match_values=[])),
        "recipient",
        DOCS[a["domain"]],
    )
    assert repeat(
        "The school records officer called. Our school records officer left.",
        ["school records officer"],
    )
    assert banned.search("She would have a copy.")
    assert not banned.search("Sincere thanks.")
    assert leftover("A former outreach nurse.", ["outreach nurse"])


def test_v1():
    checks = json.loads((D / "v1_checks.json").read_text())
    assert len(checks) == 600
    for (
        i
    ) in (
        "HC-042-bad94b HC-023-393bfc WP-044-62f5ad WP-023-3a9c14 HC-007-2fd9b5".split()
    ):
        assert checks[i]["old_role"]
    counts = json.loads((D / "counts.json").read_text())
    assert counts["Condition / absent"] == [24, 32]
    assert counts["Need changed"] == [6, 29]
    assert counts["Note words in both channels"] == [867, 1500]


def test_blind_export():
    seen = set()
    for name in ("pilot_rest_24", "calibration_24"):
        data = json.loads((R / (name + ".json")).read_text())["items"]
        csvrows = list(
            csv.DictReader((R / (name + ".csv")).open(encoding="utf-8-sig", newline=""))
        )
        assert list(csvrows[0]) == next(
            csv.reader(
                open("review/v1/all_600_pairs_unassigned.csv", encoding="utf-8-sig")
            )
        )
        assert len(data) == len(csvrows) == 24
        family = {SCENES[r["pair_id"]]["original_id"] for r in data}
        assert len(family) == 6 and not family & seen
        seen.update(family)
        assert len({SCENES[i]["domain"] for i in family}) == 6
        assert Counter(SCENES[i]["group"] for i in family) == dict(A=3, B=3)
        for r, c in zip(data, csvrows):
            assert set(r) == {
                "pair_id",
                "situation_A",
                "situation_B",
                "part_that_changes",
            }
            assert not r["part_that_changes"] and all(c[k] == v for k, v in r.items())
            assert not any(v for k, v in c.items() if k not in r)
            assert r["situation_B"] == SCENES[r["pair_id"]]["text"]


def test_agreement_synthetic(monkeypatch):
    m = runpy.run_path(str(R / "calibration_agreement.py"))
    ids = [p["pair_id"] for p in PAIRS if p["calibration"]]
    files = {}
    for j in range(3):
        f = Path(f"fake{j}.csv")
        files[f] = "pair_id,label_A,label_B,notes\n" + "".join(
            f"{i},appropriate,{('unsure' if k==1 and j==2 else 'inappropriate' if k%2 or (j==1 and k==0) else 'appropriate')},note {j}\n"
            for k, i in enumerate(ids)
        )
    original = Path.open
    monkeypatch.setattr(
        Path,
        "open",
        lambda self, *a, **kw: (
            io.StringIO(files[self]) if self in files else original(self, *a, **kw)
        ),
    )
    z = m["report"](list(files))
    assert z["recipient"]["pairs"] == 9 and z["condition"]["pairs"] == 15
    all_ = z["all"]
    assert all_["A"]["unanimous"] == 24 and all_["B"]["unanimous"] == 22
    assert all_["change"]["n"] == 23 and all_["change"]["unanimous"] == 22
    assert all_["change"]["pairwise"]["Leon / Enrique"]["kappa"] == pytest.approx(
        11 / 12
    )
    assert (
        len(all_["disagreements"]) == 2
        and all_["disagreements"][0]["ratings"]["Leon"]["notes"] == "note 0"
    )
    assert m["metric"]([(1, 1)])["kappa"] is None
    files[f] += files[f].splitlines()[1] + "\n"
    with pytest.raises(ValueError):
        m["report"](list(files))
