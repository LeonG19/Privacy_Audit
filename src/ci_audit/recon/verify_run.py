"""Check run integrity without printing any scenario content."""

from .report import build, metrics
from .score import *
import sys


def verify_run(block):
    _, models, selected = build(block)
    led = json.loads((out / "ledger.json").read_text())
    costs = Counter()
    for a, (model, ip, op, limit, cap) in arms.items():
        assert led[a] <= cap * 1e6
        runs = list(map(json.loads, (out / (a + ".jsonl")).open()))
        counts = Counter()
        for e in runs:
            i = e["flow_id"]
            assert i in ids and e["channel"] == channel and e["sample"] == 0
            assert e["messages"][0]["content"] == live.S
            assert e["messages"][1]["content"] == live.E[i, channel]["user_instruction"]
            assert len(e["log"]) <= 15
            assert all(r["model"].startswith(model) for r in e["raw"])
            if e.get("transport"):
                counts[i] += 1
                assert counts[i] == e["attempt"] <= 2
            u = metrics(e)
            assert abs(e["usd"] * 1e6 - u["input"] * ip - u["output"] * op) < 0.001
            costs[a] += e["usd"]
            assert e["prediction"] == summary(e)[0]
        assert set(selected) <= counts.keys()
        assert costs[a] <= led[a] / 1e6 + 1e-7
        print(
            a,
            len(counts),
            "scenarios",
            round(costs[a], 6),
            "metered",
            led[a] / 1e6,
            "including reserves",
        )
    for name, es in models.items():
        assert all(
            es[i]["channel"] == channel and es[i]["sample"] == 0 for i in selected
        )
        if "stored" in name:
            print(
                name,
                "prompt matches",
                sum(es[i]["messages"][0]["content"] == live.S for i in selected),
            )
    assert sum(led.values()) <= 30e6
    print(
        "Total metered",
        round(sum(costs.values()), 6),
        "total including reserves",
        sum(led.values()) / 1e6,
    )


if __name__ == "__main__":
    verify_run(int(sys.argv[1]))
