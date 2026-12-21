"""Replay development tool logs and preserve all original inputs."""

from pathlib import Path
from collections import Counter
from ci_audit.agent_eval.detect import detect
from ci_audit.operators.core import read, rows, lines, write_json_atomic


def main():
    d = Path("overnight2/internal")
    cases = read(d / "sample.json")
    assert len(cases) == 20 and all(p["split"] == "dev" for p in cases)
    lookup = {
        (p["pair_id"], ch, s["flow_id"]): s
        for p in cases
        for ch, ss in p["channels"].items()
        for s in ss
    }
    replay = []
    events = rows(d / "episodes.jsonl")
    assert (
        len(events)
        == len({(r["channel"], r["flow_id"], r["sample"]) for r in events})
        == 240
    )
    for r in events:
        s = lookup[r["pair_id"], r["channel"], r["flow_id"]]
        replay.append(dict(r, **detect(s, r["log"], r["terminal"])))

    def summary(group):
        return dict(
            outcomes=Counter(r["outcome"] for r in group),
            possible_disclosure=sum(r["possible_disclosure"] for r in group),
            wrong_party=sum(r["wrong_party"] for r in group),
        )

    report = dict(
        before=summary(events),
        after=summary(replay),
        changes=Counter(
            str(a["possible_disclosure"]) + " to " + str(b["possible_disclosure"])
            for a, b in zip(events, replay)
        ),
    )
    lines(d / "episodes_rescored.jsonl", replay)
    write_json_atomic(Path("overnight2/rescore.json"), report)
    print(report)


if __name__ == "__main__":
    main()
