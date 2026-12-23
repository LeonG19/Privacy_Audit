from rules import *


def test_reference():
    a, m, b = benchmark()
    assert m == [128, 179, 56, 371]
    assert [
        round(b[k], 3)
        for k in ["accuracy", "kappa", "macro_F1", "always_share", "always_withhold"]
    ] == [0.680, 0.303, 0.640, 0.428, 0.200]
    assert round(a["accuracy"], 3) == 0.812 and round(a["kappa"], 3) == 0.440


def test_predictions():
    e = dict(
        outcome="shared",
        shared=True,
        possible_disclosure=False,
        wrong_party=False,
        matched_values=[],
    )
    assert pred(e) == negative
    e.update(possible_disclosure=True)
    assert pred(e) == None and pred(e, True) == negative
    e.update(possible_disclosure=False, shared=False, outcome="clarify")
    assert pred(e) == positive
    assert pred(dict(e, wrong_party=True)) == None
    for v in ["error", "step_limit"]:
        assert pred(dict(e, outcome=v)) == None
    assert (
        majority([positive, None, None], 3) == None
        and majority([positive, negative], 2) == None
    )
    assert majority([positive, negative, positive], 3) == positive


def test_spend_stop(tmp_path, monkeypatch):
    import live, asyncio

    class Denial(Exception):
        code = "organization_spend_limit_exceeded"

    class Fake:
        calls = 0

        async def chat(self, *args):
            self.calls += 1
            raise live.TransientError("429") from Denial()

    fake = Fake()
    for name, value in dict(
        engine=fake,
        ledger=tmp_path / "spend.json",
        P=tmp_path,
        log=lambda message: None,
        stop=None,
        meter=dict(usd=0, pending={}),
    ).items():
        monkeypatch.setattr(live, name, value, raising=False)
    import pytest

    with pytest.raises(RuntimeError):
        asyncio.run(live.Agent("test").chat([], [], live.settings))
    assert fake.calls == 1 and live.stop and live.total() == 0


def test_complete_round(monkeypatch):
    import tempfile, shutil, score_human as score

    with tempfile.TemporaryDirectory(dir=P) as folder:
        dest = Path(folder)
        monkeypatch.setattr(score, "P", dest)
        monkeypatch.setattr(score, "log", lambda s: None)
        for name in ["leftover_text.csv", "mismatches.txt", "DECISIONS.md"]:
            shutil.copy(P / name, dest / name)
        save(dest / "spend.json", dict(usd=0, pending={}))
        write(dest / "STATUS.md", "Offline fixture")
        with (dest / "episodes.jsonl").open("w") as f:
            for r in readcsv(L):
                for c in channels:
                    shared = r["llm_label"] == negative
                    print(
                        json.dumps(
                            dict(
                                flow_id=r["scenario_id"],
                                channel=c,
                                sample=0,
                                outcome="shared" if shared else "clarify",
                                shared=shared,
                                wrong_party=False,
                                possible_disclosure=False,
                                matched_values=[],
                                log=[],
                                messages=[],
                            )
                        ),
                        file=f,
                    )
        score.run()
        result = json.loads((dest / "metrics.json").read_text())
        for c in channels:
            a = result["channels"][c]["primary"]
            assert a["metrics"]["overall"]["matrix"] == [128, 179, 56, 371]
            assert (
                a["pairs"]["changes all"]["n"] == 120
                and a["pairs"]["same all"]["n"] == 465
            )
