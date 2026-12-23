import sys, json, os, hashlib, datetime, random, re
from collections import Counter, defaultdict
from pathlib import Path

P = Path(__file__).resolve().parent
ROOT = P.parents[1]
sys.path[:0] = [str(ROOT / "src"), str(ROOT / "survey_build")]


def log(msg):
    line = (
        datetime.datetime.now().astimezone().isoformat(timespec="seconds") + " " + msg
    )
    print(line, flush=True)
    with (P / "progress.log").open("a") as f:
        print(line, file=f, flush=True)


def read(p):
    return json.loads(p.read_text())


def rows(p):
    return [json.loads(l) for l in p.read_text().splitlines()] if p.exists() else []


def write(p, text):
    p.parent.mkdir(exist_ok=True, parents=True)
    tmp = p.with_name(p.name + ".tmp")
    tmp.write_text(text)
    tmp.replace(p)


def save(p, z):
    write(p, json.dumps(z, ensure_ascii=False, indent=2, allow_nan=False) + "\n")


def lines(p, z):
    write(p, "".join(json.dumps(v, ensure_ascii=False) + "\n" for v in z))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def decision(msg):
    p = P / "DECISIONS.md"
    if msg not in p.read_text():
        with p.open("a") as f:
            print("\n" + msg, file=f)
