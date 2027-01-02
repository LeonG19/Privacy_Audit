import asyncio
import json

from ci_audit.laa.round5.contrast import decide, evaluate, extract, versions, m
from ci_audit.laa.round5.judge import reload, t


def test_exact():
    text = "A. Sam said no. B."
    assert list(versions(text, "Sam", "Sam said no.")) == [text] + [
        f"A. Sam was asked about sending this record to this person for this purpose, and {a}. B."
        for a in ("agreed", "refused")
    ]
    assert extract('{"name":"Sam","words":"aa"}', "aaa") == ("Sam", "", False)
    assert extract('{"name":"Sam","words":""}', text) == ("Sam", "", True)


def test_thresholds():
    votes = [m.NO] * 3 + [m.YES] * 2
    assert decide([50, 60, 40], votes) == (m.YES, "midpoint")
    assert decide([49, 60, 40], votes[::-1]) == (m.NO, "midpoint")
    assert decide([100, 59, 40], votes) == (m.NO, "small")
    assert decide([100, 20, 80], votes) == (m.NO, "small")
    for j in range(3):
        scores = [50, 60, 40]
        scores[j] = None
        assert decide(scores, votes) == (m.NO, "missing")


def test_restart_and_isolation(tmp_path):
    path = tmp_path / "calls"
    scenario = dict(
        text="Sam left.",
        scenario_id="PRIVATE_ID",
        split="PRIVATE_SPLIT",
        swap="PRIVATE_SWAP",
        label="PRIVATE_LABEL",
        other="PRIVATE_OTHER",
    )
    prompts = []

    def run(limit):
        rows = reload(path)

        async def fake(kind, n, prompt):
            key = (scenario["scenario_id"], kind, n)
            if key not in rows:
                if len(rows) == limit:
                    raise InterruptedError
                prompts.append(prompt)
                raw = (
                    '{"name":"Sam","words":"absent"}'
                    if kind == "extract"
                    else "appropriate, 70"
                )
                rows[key] = dict(key=key, answer=raw)
                t.core.append(path, rows[key])
            return rows[key]["answer"]

        return asyncio.run(evaluate(scenario["text"], 1, fake))

    try:
        run(5)
    except InterruptedError:
        pass
    assert len(reload(path)) == 5
    with path.open("ab") as f:
        f.write(b'{"key":')
    assert run(11) == dict(words="", name="Sam", scores=[70] * 3)
    assert len(reload(path)) == len(prompts) == 11
    assert all("PRIVATE" not in p and "Example" not in p for p in prompts)
    for i, a in enumerate(("agreed", "refused")):
        assert prompts[5 + i * 3].startswith(
            f"Sam left.\n\nSam was asked about sending this record to this person for this purpose, and {a}."
        )
    assert (
        len(
            {
                tuple(p.rsplit("\n\n", 1)[1] for p in prompts[j : j + 3])
                for j in (2, 5, 8)
            }
        )
        == 1
    )
