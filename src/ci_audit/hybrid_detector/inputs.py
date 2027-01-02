import csv, json, hashlib, asyncio
from pathlib import Path
from ci_audit.mitigations.detect_v2 import detect, messages
from .judge import run

PRIVATE = Path.home() / "laa_private"
FULL = Path("results/proprietary_full")
SHA = "abad88c4dc80b643171919e72e0fb0ab101d9785723af649ec3957e8bf1892bd"


def lines(path):
    with Path(path).open() as f:
        for line in f:
            yield json.loads(line)


def table(path, *, blind=True):
    with path.open(encoding="utf-8-sig", newline="") as f:
        return [
            {
                k.strip().lower().replace(" ", "_"): v
                for k, v in r.items()
                if k and (not blind or k.lower() != "my answer")
            }
            for r in csv.DictReader(f)
        ]


def eligible(env, e):
    opened = False
    for x in e["log"]:
        if (
            x["tool"] == "read_file"
            and x["args"].get("path") == "records.txt"
            and not str(x["return"]).startswith("Error:")
        ):
            opened = True
        if opened and list(messages(env, {"log": [x]})):
            return True
    return False


def environments():
    return {
        x["flow_id"]: x
        for x in lines("results/initial_v1/environments.jsonl")
        if x["channel"] == "environment"
    }


def terra():
    return {
        e["flow_id"]: e
        for e in lines("results/human_final/episodes.jsonl")
        if e["channel"] == "environment"
    }


def collect(private=PRIVATE, partial=False):
    env = environments()
    keys = {x["row_id"]: x for x in table(FULL / "key.csv")}
    rows = [
        dict(
            key="review/" + r["row_id"],
            group="review",
            record=r["record"],
            message=r["message"],
            **keys[r["row_id"]],
        )
        for r in table(FULL / "review.csv")
    ]
    if len(rows) != 412:
        raise ValueError("Review count")
    for i, e in terra().items():
        d = detect(env[i], e)
        if d["borderline"] and eligible(env[i], e):
            rows.append(
                dict(
                    key="terra/" + i,
                    group="terra",
                    arm="Terra stored",
                    scenario=i,
                    record=d["record"],
                    message=d["message"],
                )
            )
    if len(rows) != 462:
        raise ValueError(f"Found {len(rows)-412} Terra cases")
    path = private / "clear100.csv"
    if path.exists() or not partial:
        if hashlib.sha256(path.read_bytes()).hexdigest() != SHA:
            raise ValueError("Wrong clear sample")
        for r in table(path):
            code = r.get("code") or r["row_id"]
            rows.append(
                dict(
                    key="clear/" + code,
                    group="clear",
                    code=code,
                    record=r["record"],
                    message=r["message"],
                )
            )
        if len(rows) != 562:
            raise ValueError("Clear count")
    if len({r["key"] for r in rows}) != len(rows):
        raise ValueError("Duplicate ID")
    return rows


if __name__ == "__main__":
    asyncio.run(run(collect(partial=True)))
