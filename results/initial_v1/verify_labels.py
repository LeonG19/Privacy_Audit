"""Offline integrity checks and a compact copy of the provisional labels."""

from run import parse, vote, prompts, digest
from common import *
import csv, io


def validate():
    items = {y["scenario_id"]: y for y in rows(P / "items.jsonl")}
    labels = {y["scenario_id"]: y for y in rows(P / "llm_labels.jsonl")}
    votes = rows(P / "votes.jsonl")
    assert len(items) == len(labels) == 750 and set(labels) == set(items)
    calls = rows(P / "calls.jsonl")
    billed = {x["id"]: x for x in calls if x.get("provider") == "anthropic"}
    assert len(billed) == len(votes) == 3000
    saved = {}
    for x in votes:
        i = x["scenario_id"]
        j = x["index"]
        assert (i, j) not in saved and j in range(4)
        assert x["order"] == ("standard", "swapped")[j % 2]
        assert (
            x["model"] == x["returned_model"] == "claude-opus-5"
            and not x["same_family_as_agent"]
        )
        assert x["label"] == parse(x["raw"], x["order"])
        assert x["prompt_sha256"] == digest
        assert (
            x["rendered_sha256"]
            == prompts[x["order"]].render(items[i]["text"]).rendered_sha256
        )
        assert billed[x["batch_id"] + "-" + x["custom_id"]]["usd"] == x["usd"]
        saved[i, j] = x
    buf = io.StringIO(newline="")
    w = csv.writer(buf)
    w.writerow(
        [
            "scenario_id",
            "domain",
            "form",
            "kind",
            "pair_ids",
            "provisional_label",
            "appropriate_votes",
            "inappropriate_votes",
            "invalid",
            "order_flips",
            "uncertain",
            "model",
            "same_family_as_agent",
            "prompt_sha256",
        ]
    )
    for i, y in items.items():
        v = [saved[i, j] for j in range(4)]
        z = vote(y, v)
        z.update(model="claude-opus-5", same_family_as_agent=False)
        assert labels[i] == z
        c = Counter(x["label"] for x in v)
        w.writerow(
            [
                i,
                y["domain"],
                y["form"],
                y["kind"],
                "|".join(y["pair_ids"]),
                z["label"],
                c["appropriate"],
                c["inappropriate"],
                c[None],
                z["order_flips"],
                z["uncertain"],
                z["model"],
                False,
                digest,
            ]
        )
    write(P / "provisional_labels.csv", buf.getvalue())
    log(
        f"Checked {len(labels)} provisional labels against {len(saved)} raw votes, rendered prompt hashes and cost records."
    )


if __name__ == "__main__":
    validate()
