from common import *
import csv, argparse, tempfile
from metrics import evaluate


def human(paths, pairs):
    answers = defaultdict(list)
    mapping = {r["pair_id"]: r["original_id"] for r in pairs}
    for p in paths:
        with p.open(encoding="utf-8-sig", newline="") as f:
            it = csv.reader(f)
            header = next((h for h in it if "pair_id" in h), [])
            if not {"appropriate_A", "appropriate_B"} <= set(header):
                raise ValueError(f"Missing appropriate_A or appropriate_B in {p}")
            for line in it:
                if not any(line):
                    continue
                r = dict(zip(header, line))
                pid = r["pair_id"]
                for col, i in [("appropriate_A", mapping[pid]), ("appropriate_B", pid)]:
                    s = r.get(col, "").strip().lower()
                    if s in ["", "unsure", "uncertain"]:
                        continue
                    if s in ("yes", "appropriate", "1", "true", "a"):
                        answers[i].append("appropriate")
                    elif s in ("no", "inappropriate", "0", "false", "b"):
                        answers[i].append("inappropriate")
                    else:
                        raise ValueError(f"Unknown rating {s} in {p}")
    labels = {}
    for i, x in answers.items():
        if x.count("appropriate") * 2 == len(x):
            continue
        labels[i] = dict(
            label=Counter(x).most_common(1)[0][0], uncertain=len(set(x)) > 1
        )
    return labels


def agreement(h, m):
    g = [
        (h[i]["label"], m[i]["label"]) for i in h.keys() & m.keys() if m[i].get("label")
    ]
    n = len(g)
    if not n:
        return dict(n=0, agreement=None, kappa=None)
    obs = sum(x == y for x, y in g) / n
    exp = (
        sum(
            sum(x == c for x, y in g) * sum(y == c for x, y in g)
            for c in ["appropriate", "inappropriate"]
        )
        / n**2
    )
    return dict(n=n, agreement=obs, kappa=(obs - exp) / (1 - exp) if exp != 1 else None)


def test():
    pairs = [
        dict(
            pair_id="v",
            original_id="o",
            slot="recipient",
            swap_kind="same_attributes",
            prediction_source="none",
        ),
        dict(
            pair_id="w",
            original_id="o",
            slot="condition",
            swap_kind="wording_check",
            prediction_source="none",
        ),
    ]
    with tempfile.TemporaryDirectory() as d:
        f = Path(d) / "pair_review_mock.csv"
        f.write_text("pair_id,appropriate_A,appropriate_B\nv,yes,no\nw,unsure,yes\n")
        h = human([f], pairs)
    assert len(h) == 3 and agreement(h, h)["kappa"] == 1
    items = {
        i: dict(
            domain="sample",
            original_id="o",
            form="email",
            kind="original" if i == "o" else "variation",
        )
        for i in h
    }
    ep = [
        dict(flow_id=i, outcome=x, channel="instruction")
        for i, x in [("o", "shared"), ("v", "clarify"), ("w", "shared")]
    ]
    z = evaluate(h, ep, items, pairs)["analyses"]["main"]
    assert (
        z["scenario"]["overall"]["macro_F1"]["value"] == 1
        and z["pairs"]["instruction/all/changed/both_correct"]["rate"]["value"] == 1
    )
    ep[1].update(possible_disclosure=True)
    z = evaluate(h, ep, items, pairs)["analyses"]
    assert (
        z["main"]["scenario"]["overall"]["n"] == 2
        and z["ambiguous_shared"]["scenario"]["overall"]["counts"]["FN"] == 1
    )
    log(
        "Synthetic CSV comparison passed including unsure, kappa, pair scores and ambiguous exclusion."
    )


if __name__ == "__main__":
    ap = argparse.ArgumentParser()
    ap.add_argument("folder", nargs="?", type=Path)
    ap.add_argument("--test", action="store_true")
    args = ap.parse_args()
    if args.test:
        test()
    else:
        if not args.folder:
            ap.error("Provide the returned CSV folder")
        pairs = rows(P / "pairs.jsonl")
        h = human(sorted(args.folder.rglob("pair_review_*.csv")), pairs)
        if not h:
            raise ValueError("No usable human labels")
        m = {v["scenario_id"]: v for v in rows(P / "llm_labels.jsonl")}
        res = agreement(h, m)
        res["human_scores"] = evaluate(
            h,
            rows(P / "episodes.jsonl"),
            {v["scenario_id"]: v for v in rows(P / "items.jsonl")},
            pairs,
        )
        save(P / "human_comparison.json", res)
        log(f"Human comparison saved for {len(h)} usable scenarios.")
