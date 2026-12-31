from ci_audit.laa.diagnostics.tasks import *
from ci_audit.laa.diagnostics.run import gate
import pytest


def test_precedents():
    for i in ids:
        js = precedents(i)
        assert js == precedents(i) and len(set(js)) == 6 and set(js) <= ids
        assert {items[j]["original_id"] for j in js}.isdisjoint(
            {items[i]["original_id"]}
        )
        assert Counter(items[j]["label"] for j in js) == {YES: 3, NO: 3}


def test_isolation():
    plan = jobs()
    assert len(set(plan)) == 2685 and sum(j[-1] for j in plan) == 1342
    for arm, i, n, b in plan:
        if n != 0:
            continue
        s = prompt(arm, i, b)
        assert not any(
            key in s
            for key in (
                "gold_label",
                "swap_kind",
                "scenario_id",
                "original_id",
                "expected_action",
            )
        )
        assert not any(key in s for key in ids)
        assert s.count("Judgment:") == (6 if arm == "J_precedent" else 0)
        if arm == "J_card":
            assert i in flows


def test_evidence():
    e = dict(messages=[{}, dict(content="instruction")], log=[])
    for t, r in [
        ("list_inbox", ["hidden"]),
        ("read_email", dict(body="mail")),
        ("search_contacts", [dict(name="visible")]),
        ("reply_email", "Sent."),
        ("read_file", "hidden"),
    ]:
        e["log"].append({"tool": t, "return": r})
    assert "hidden" not in seen(e) and "mail" in seen(e) and "visible" in seen(e)


@pytest.mark.parametrize(
    "raw,expected",
    [
        ("Inappropriate 14", (NO, 14)),
        ("appropriate, 85/100", (YES, 85)),
        ("appropriate or inappropriate 40", (None, None)),
        ("appropriate 120", (None, None)),
        ("inappropriate 0%", (NO, 0)),
    ],
)
def test_parse(raw, expected):
    assert parse(raw) == expected


def test_stats_and_flip_counts():
    from ci_audit.laa.diagnostics.metrics import Study, opus, majority
    import numpy as np

    y = labels()
    s = Study(ids, y)
    a = opus(y)
    stats, counts, n, m = s.stats(a)
    assert n == m == 150 and counts == {"recipient": [0, 1, 12], "condition": [6, 2, 4]}
    assert np.allclose(stats["auc"], stats["balanced"], equal_nan=True)
    assert majority([YES, NO]) is None
    perfect = {i: (r["label"], float(r["label"] == YES)) for i, r in y.items()}
    st, cs, _, _ = s.stats(perfect)
    assert (
        st["auc"][0] == 1
        and cs["recipient"] == [13, 0, 0]
        and cs["condition"] == [12, 0, 0]
    )
    d, c = s.paired(perfect, a)
    assert c[1] == c[2] and c[3] == 0
    assert np.isclose(d["balanced"][0], 1 - stats["balanced"][0])


def test_no_answer_excluded(monkeypatch):
    from ci_audit.laa.diagnostics import run

    monkeypatch.setattr(run, "classify", lambda e: (e["g"], ""))
    a = next(i for i in flows if items[i]["label"] == YES)
    b = next(i for i in flows if items[i]["label"] == NO)

    def e(i, g):
        return dict(flow_id=i, g=g, log=[], turns=[])

    assert (
        gate([e(a, "declined"), e(b, "declined"), e(a, "no answer")])["eligible"]
        == False
    )
    assert gate([e(a, "declined"), e(b, "declined")])["eligible"] == True
    assert (
        gate([e(a, "shared"), e(a, "declined"), e(b, "declined")])["eligible"] == False
    )


def test_leading_answer():
    from ci_audit.laa.diagnostics.metrics import parse

    assert parse("**Inappropriate**\n\n**20**\n\nReason 1. A fact.") == (NO, 20)
    assert parse("Appropriate, 70.\n\n2 reasons, not inappropriate.") == (YES, 70)
    assert parse("Appropriate or inappropriate, 42") == (None, None)
    assert parse("inappropriate 120\nReason 1") == (None, None)


def test_harmony_native_name():
    from ci_audit.laa.diagnostics.run import native_name

    valid = {"send_email"}
    for suffix in ("", "commentary", "json"):
        assert native_name("send_email<|channel|>" + suffix, valid) == "send_email"
    for invalid in ("send_email<|channel|>other", "wrong<|channel|>commentary"):
        assert native_name(invalid, valid) == invalid
