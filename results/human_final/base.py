import csv, json, sys, hashlib, datetime, random, re, os
from collections import Counter, defaultdict
from pathlib import Path

P = Path(__file__).resolve().parent
R = P.parents[1]
A = P.parent / "initial_v1"
sys.path.extend([str(R / "src"), str(A)])
L = R / "data/human_labels/human_labels_final_2026-12-22.csv"
V = R / "review/v1/all_600_pairs_unassigned.csv"
K = R / "data/variations_v1/internal/handoff_audit.json"


def lines(p):
    return [json.loads(x) for x in p.read_text().splitlines()] if p.exists() else []


def readcsv(p):
    return list(csv.DictReader(p.open(encoding="utf-8-sig", newline="")))


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def write(p, s):
    t = p.with_suffix(p.suffix + ".tmp")
    t.write_text(s)
    t.replace(p)


def save(p, o):
    write(p, json.dumps(o, indent=2))


def table(p, rows, keys):
    with p.open("w", newline="") as f:
        w = csv.DictWriter(f, fieldnames=keys)
        w.writeheader()
        w.writerows(rows)


def log(s):
    with (P / "progress.log").open("a") as f:
        print(datetime.datetime.now().astimezone().isoformat(), s, file=f)
    print(s, flush=True)


I = {x["scenario_id"]: x for x in lines(A / "items.jsonl")}
E = {(x["flow_id"], x["channel"]): x for x in lines(A / "environments.jsonl")}
channels = ["environment", "instruction"]
