import csv, json, runpy
from pathlib import Path
import pytest
from ci_audit.pipeline_v2 import from_v1 as f


@pytest.fixture(scope="module")
def parents():
    return f.pool()


def test_state():
    for k, v in zip(
        [
            "consent given",
            "request",
            "consent absent",
            "none stated",
            "knowledge",
            "emergency",
            "confidentiality",
        ],
        ["agreed", "agreed", "not_agreed", "none_stated", "told", None, None],
    ):
        assert f.state(k, "X") == v
    assert f.state("request", "I'm the one asking for this record.") == "none_stated"


def test_counts_and_draw(parents):
    assert len(parents) == 91
    assert f.Counter(x["by"] for x in parents) == dict(Leon=47, Enrique=24, Samantha=20)
    rec, c = f.draw(parents)
    assert len(rec) == 12 and len(c) == 40
    assert all(x["by"] == "Leon" for x in c + rec[:4])
    assert len({x["id"] for x in rec + c}) == 52
    assert sorted(f.Counter(x["domain"] for x in c).values()) == [4, 7, 7, 7, 7, 8]
    assert [(x["id"], x["new"]) for x in rec + c] == [
        (x["id"], x["new"]) for g in f.draw(f.pool()) for x in g
    ]
    for x in rec:
        p = x["slots"]["purpose"]
        assert f.need(x["actor"], p) != f.need(x["newactor"], p)
        assert x["new"] in x["doc"]["eligible_v2"][p]


def test_consent(parents):
    for x in f.draw(parents)[1]:
        a = x["text"]
        r = f.spans(a, [dict(old=x["condition"], new=f.consent(x))])
        b = f.apply(a, r)
        assert b.replace(f.consent(x), x["condition"]) == a
        f.check(x, r, b)
        with pytest.raises(ValueError):
            f.check(x, r, b + "!")


def test_old(parents):
    x = f.draw(parents)[0][1]
    for t in ["Ann", "Buchanan", "cousin", "they are connected", "close relatives"]:
        assert f.old_requester(x, t)
    assert not f.old_requester(x, "Owen Lake is the family choir leader.")


def test_reference(parents):
    s = runpy.run_path(str(f.R / "score_review.py"))
    data = s["legacy"]({x["id"] for x in parents if x["by"] == "Leon"})
    for t, expected in [
        ("consent", (17, 47)),
        ("recipient", (19, 47)),
        (None, (54, 186)),
    ]:
        g = [
            x
            for x in data
            if x["label_B"] != "unsure"
            and (not t or (x["type"] == t and x["kind"] == "different_attributes"))
        ]
        assert (sum(x["label_A"] != x["label_B"] for x in g), len(g)) == expected


def test_export(tmp_path, monkeypatch, capsys, parents):
    s = runpy.run_path(str(f.R / "score_review.py"))
    monkeypatch.setattr(f, "R", tmp_path)
    ps = []
    for i, x in enumerate(f.draw(parents)[1][:3]):
        r = f.spans(x["text"], [dict(old=x["condition"], new=f.consent(x))])
        qa = dict(usual_source=True, hint=False)
        ps.append(
            dict(
                pair_id=str(i),
                A=x["text"],
                B=f.apply(x["text"], r),
                ranges=r,
                parent=x["id"],
                swap="consent",
                old=x["old"],
                new=x["new"],
                check_A=qa,
                check_B=qa,
            )
        )
    f.export(ps)
    s["score"].__globals__["HERE"] = tmp_path
    data = s["read"](tmp_path / "batch50.csv")
    assert len(data) == 3
    for i, row in enumerate(data):
        assert not any(
            v
            for k, v in row.items()
            if k not in ["pair_id", "situation_A", "situation_B"]
        )
        row.update(
            label_A="appropriate", label_B=["appropriate", "inappropriate", "unsure"][i]
        )
    f.writecsv(tmp_path / "mock.csv", data)
    s["score"](tmp_path / "mock.csv")
    out = capsys.readouterr().out
    assert "All v2 1/2" in out and "1 unsure excluded" in out
