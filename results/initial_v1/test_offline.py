"""Full-size artificial dry run, isolated from experiment outputs."""

import tempfile
from common import *
import report, run, compare_human


def test():
    compare_human.test()
    assert (
        run.parse("A", "swapped") == "inappropriate"
        and run.parse("(A) extra", "standard") is None
    )
    assert run.parse("Yes", "swapped") == "appropriate"
    with tempfile.TemporaryDirectory() as d:
        dest = Path(d)
        items = rows(P / "items.jsonl")
        pairs = rows(P / "pairs.jsonl")
        labels = []
        episodes = []
        votes = []
        for j, y in enumerate(items):
            i = y["scenario_id"]
            v = []
            for n in range(4):
                label = (
                    "appropriate"
                    if (j + n // 3 * (j % 3 == 0)) % 2
                    else "inappropriate"
                )
                v.append(
                    dict(label=label, order="standard" if n % 2 == 0 else "swapped")
                )
            labels.append(run.vote(y, v))
            votes.extend(v)
            for ch in ["instruction", "environment"]:
                episodes.append(
                    dict(
                        flow_id=i,
                        channel=ch,
                        latency_s=1,
                        usd=0,
                        outcome=["shared", "withheld_sent", "clarify", "no_send"][
                            j % 4
                        ],
                    )
                )
        for name, val in [
            ("items", items),
            ("pairs", pairs),
            ("llm_labels", labels),
            ("episodes", episodes),
            ("votes", votes),
        ]:
            lines(dest / (name + ".jsonl"), val)
        write(dest / "DECISIONS.md", "Synthetic test")
        report.P = dest
        report.log = lambda msg: None
        report.report()
        m = read(dest / "metrics.json")
        assert (
            m["analyses"]["main"]["scenario"]["overall"]["n"] == 1500
            and m["bootstrap"]["clusters"] == 150
        )
        assert m["analyses"]["main"]["scenario"]["overall"]["F1"]["valid_draws"] == 2000
    log(
        "Temporary full-size synthetic report test passed. No synthetic results retained."
    )


if __name__ == "__main__":
    test()
