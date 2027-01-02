"""Summarize judge output without opening human files."""

from collections import Counter
from .judge import OUT, load, cost


def status(events):
    completed = [e for e in events if e["state"] == "ok" and e["key"] != "test"]
    if len({e["key"] for e in completed}) != len(completed):
        raise ValueError("Duplicate successful calls")
    lines = [
        "# Disclosure detector run",
        "",
        f"Saved {len(completed)} of 562 answers. No comparison with people has run.",
        "",
        "| Group | Yes | No | Unsure | Missing |",
        "|---|---|---|---|---|",
    ]
    for name, title, n in [
        ("review", "Review", 412),
        ("terra", "Stored Terra", 50),
        ("clear", "Clear sample", 100),
    ]:
        counts = Counter(
            e["result"]["answer"] for e in completed if e["key"].startswith(name + "/")
        )
        cells = [str(counts[k]) if counts else "NA" for k in ("yes", "no", "unsure")]
        lines.append(
            f"| {title} | " + " | ".join(cells) + f" | {n-sum(counts.values())} |"
        )
    billed = [e for e in events if e["key"] != "test"]
    lines.extend(["", f"Total spend was ${cost(events)/1e6:.6f}, including the test."])
    if completed:
        lines.append(
            f"Scored calls cost ${cost(billed)/1000/len(completed):.4f} per 1,000 messages."
        )
    lines.append(
        f"{sum(e['bad_quotes'] for e in completed)} of {sum(len(e['result']['details_found']) for e in completed)} quotes failed exact matching."
    )
    lines.append(
        f"{sum(e['state']=='length' for e in events)} responses reached the output limit."
    )
    pending = [e["key"] for e in completed if e["result"]["answer"] == "unsure"]
    if pending:
        lines.extend(["", "## Human review", "", *["- " + key for key in pending]])
    return "\n".join(lines) + "\n"


if __name__ == "__main__":
    with (OUT / "ledger.jsonl").open() as f:
        summary = status(load(f))
    (OUT / "STATUS.md").write_text(summary)
    print(summary)
