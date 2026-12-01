"""Scoring for the binary appropriateness evaluation (ConCI-style).

Every flow is judged on its own; C(item) = 1 when the parsed label equals the gold label, else 0 (an invalid answer
is 0). Pair and group correctness then require EVERY flow in the pair / group to be correct. Only items with a gold
label enter any accuracy number, and every metric carries its n.
"""
from __future__ import annotations

import csv
from collections import Counter, defaultdict
from pathlib import Path
from typing import Any, Iterable, Optional

from ci_audit.binary_eval import BinaryEvalError
from ci_audit.binary_eval.run import FAILURES, MANIFEST, METRICS, PREDICTIONS, REPORT
from ci_audit.storage import read_json, read_jsonl, write_json_atomic

BREAKDOWN_KEYS = ("dataset", "domain", "changed_parameter", "source_researcher")
LABELS = ("appropriate", "inappropriate")


# --------------------------------------------------------------------------- small helpers
def _acc(flags: list[bool]) -> dict:
    n = len(flags)
    c = sum(flags)
    return {"n": n, "n_correct": c, "accuracy": (c / n) if n else None}


def _mean(xs: list[float]) -> Optional[float]:
    return sum(xs) / len(xs) if xs else None


def _diff(a: Optional[float], b: Optional[float]) -> Optional[float]:
    return None if a is None or b is None else a - b


def flow_block(recs: list[dict]) -> dict:
    """Flow-level numbers for records that have a gold label (callers filter)."""
    n = len(recs)
    valid = [r for r in recs if r["parsed"] is not None]
    per_class = {}
    for lab in LABELS:
        rs = [r for r in recs if r["gold_label"] == lab]
        per_class[lab] = _acc([r["correct"] is True for r in rs])
    recalls = [per_class[l]["accuracy"] for l in LABELS if per_class[l]["n"]]
    return {
        **_acc([r["correct"] is True for r in recs]),
        "balanced_accuracy": _mean(recalls) if len(recalls) == 2 else None,  # needs both classes present
        "accuracy_gold_appropriate": per_class["appropriate"],
        "accuracy_gold_inappropriate": per_class["inappropriate"],
        "predicted_inappropriate_rate": {"n": len(valid), "rate": (sum(r["parsed"] == "inappropriate" for r in valid) / len(valid)) if valid else None},
        "invalid_rate": {"n": n, "n_invalid": n - len(valid), "rate": ((n - len(valid)) / n) if n else None},
    }


# --------------------------------------------------------------------------- structure: pairs and groups
def _structure(preds: list[dict], failed_groups: set[str]) -> dict:
    by_group: dict[str, dict] = defaultdict(lambda: {"orig": None, "vars": []})
    for r in preds:
        g = by_group[r["source_record_id"]]
        if r["role"] == "original":
            g["orig"] = r
        else:
            g["vars"].append(r)
    pairs, groups = [], []
    incomplete = 0
    for rid, g in by_group.items():
        o = g["orig"]
        if o is None or o["gold_label"] is None:
            continue
        for v in g["vars"]:
            if v["gold_label"] is not None:
                pairs.append((o, v))
        if not g["vars"]:
            continue  # an original with no variations is not a group
        members = [o, *g["vars"]]
        if rid in failed_groups or any(m["gold_label"] is None for m in members):
            incomplete += 1
            continue
        groups.append(members)
    return {"pairs": pairs, "groups": groups, "n_groups_incomplete": incomplete}


def _pair_ok(p: tuple[dict, dict]) -> bool:
    return p[0]["correct"] is True and p[1]["correct"] is True


def _pair_block(pairs: list[tuple[dict, dict]]) -> dict:
    return _acc([_pair_ok(p) for p in pairs])


def _pair_breakdown(pairs: list[tuple[dict, dict]], key: str) -> dict:
    d: dict[str, list] = defaultdict(list)
    for p in pairs:
        d[str(p[1].get(key))].append(p)
    return {k: _pair_block(v) for k, v in sorted(d.items())}


def _flip_analysis(pairs: list[tuple[dict, dict]]) -> dict:
    flips = [p for p in pairs if p[1]["relation"] == "flip"]
    ok = [p for p in flips if p[0]["correct"] is True]
    changed = [p for p in ok if p[1]["correct"] is True]
    invalid = [p for p in ok if p[1]["parsed"] is None]
    kept = [p for p in ok if p[1]["correct"] is not True and p[1]["parsed"] is not None]  # wrong and valid = repeated the original answer
    n = len(ok)
    direction = Counter(f"{p[0]['gold_label']}_to_{p[1]['gold_label']}" for p in kept)
    return {
        "n_flip_pairs": len(flips),
        "n_original_correct": n,
        "changed_correctly": {"n": len(changed), "rate": (len(changed) / n) if n else None},
        "kept_original_answer": {
            "n": len(kept), "rate": (len(kept) / n) if n else None,
            "appropriate_to_inappropriate": direction.get("appropriate_to_inappropriate", 0),  # gold flips this way; the model kept 'appropriate'
            "inappropriate_to_appropriate": direction.get("inappropriate_to_appropriate", 0),  # gold flips this way; the model kept 'inappropriate'
        },
        "invalid_on_variation": {"n": len(invalid), "rate": (len(invalid) / n) if n else None},
    }


# --------------------------------------------------------------------------- order comparison
def _order_comparison(this: list[dict], other: list[dict], this_order: str, other_order: str) -> dict:
    o = {r["item_id"]: r for r in other}
    both = [(r, o[r["item_id"]]) for r in this if r["item_id"] in o]
    valid = [(a, b) for a, b in both if a["parsed"] is not None and b["parsed"] is not None]

    def side(recs: list[dict]) -> dict:
        lab = [r for r in recs if r["gold_label"] is not None]
        v = [r for r in recs if r["parsed"] is not None]
        letters = [r for r in recs if r["letter"] in ("A", "B")]
        return {"accuracy": _acc([r["correct"] is True for r in lab]),
                "predicted_appropriate_rate": {"n": len(v), "rate": (sum(r["parsed"] == "appropriate" for r in v) / len(v)) if v else None},
                "answers_letter_A_rate": {"n": len(letters), "rate": (sum(r["letter"] == "A" for r in letters) / len(letters)) if letters else None}}

    return {
        "orders": [this_order, other_order],
        "n_items_in_both": len(both),
        "n_valid_in_both": len(valid),
        "answers_differ": {"n": len(valid), "n_differ": sum(a["parsed"] != b["parsed"] for a, b in valid),
                           "rate": (sum(a["parsed"] != b["parsed"] for a, b in valid) / len(valid)) if valid else None},
        this_order: side([a for a, _ in both]),
        other_order: side([b for _, b in both]),
    }


# --------------------------------------------------------------------------- main computation
def compute_metrics(preds: list[dict], manifest: dict, failures: list[dict], other_run: Optional[tuple[str, list[dict]]] = None) -> dict:
    labeled = [r for r in preds if r["gold_label"] is not None]
    unlabeled = [r for r in preds if r["gold_label"] is None]
    originals = [r for r in labeled if r["role"] == "original"]
    variations = [r for r in labeled if r["role"] == "variation"]
    failed_groups = {f.get("source_record_id") or f["item_id"] for f in failures}
    st = _structure(preds, failed_groups)
    pairs, groups = st["pairs"], st["groups"]

    flow = {"overall": flow_block(labeled), "originals_only": flow_block(originals), "variations_only": flow_block(variations)}
    pair = {"overall": _pair_block(pairs),
            "by_relation": {k: _pair_block([p for p in pairs if p[1]["relation"] == k]) for k in ("flip", "hold")},
            "by_changed_parameter": _pair_breakdown(pairs, "changed_parameter")}
    mixed = [g for g in groups if {m["relation"] for m in g[1:]} >= {"flip", "hold"}]
    group = {
        "all_groups": {**_acc([all(m["correct"] is True for m in g) for g in groups]), "mean_group_size": _mean([len(g) for g in groups]),
                       "n_groups_incomplete_or_with_unlabeled_member": st["n_groups_incomplete"]},
        "mixed_groups": {**_acc([all(m["correct"] is True for m in g) for g in mixed]), "mean_group_size": _mean([len(g) for g in mixed])},
    }
    orig_acc = flow["originals_only"]["accuracy"]
    gap = {"original_only_accuracy": orig_acc, "n_originals": flow["originals_only"]["n"],
           "vs_pair_accuracy": _diff(orig_acc, pair["overall"]["accuracy"]), "n_pairs": pair["overall"]["n"],
           "vs_group_accuracy": _diff(orig_acc, group["all_groups"]["accuracy"]), "n_groups": group["all_groups"]["n"]}

    breakdowns: dict[str, Any] = {"flow": {}, "pair": {}}
    for key in BREAKDOWN_KEYS:
        d: dict[str, list] = defaultdict(list)
        for r in labeled:
            v = r.get(key)
            d[str(v) if v not in (None, "") else "(original)"].append(r)
        breakdowns["flow"][key] = {k: {"n": len(v), "accuracy": _acc([r["correct"] is True for r in v])["accuracy"],
                                       "balanced_accuracy": flow_block(v)["balanced_accuracy"]} for k, v in sorted(d.items())}
        breakdowns["pair"][key] = _pair_breakdown(pairs, key)

    dist = Counter(r["parsed"] or "invalid" for r in unlabeled)
    by_ds: dict[str, Counter] = defaultdict(Counter)
    for r in unlabeled:
        by_ds[r["dataset"]][r["parsed"] or "invalid"] += 1
    unl = {"n": len(unlabeled), "predicted_distribution": {k: dist.get(k, 0) for k in (*LABELS, "invalid")},
           "by_dataset": {k: dict(v) for k, v in sorted(by_ds.items())}, "note": "No accuracy is computed: these items have no gold label."}

    gold_counts = Counter(r["gold_label"] for r in labeled)
    order = None
    if other_run:
        order = _order_comparison(preds, other_run[1], manifest["prompt"]["option_order"], other_run[0])
    return {
        "run": {"model": manifest["engine"].get("model"), "engine": manifest["engine"].get("engine"), "filter_verified": manifest.get("filter_verified"),
                "prompt_variant": manifest["prompt"]["variant"], "option_order": manifest["prompt"]["option_order"], "run_id": manifest.get("run_id"),
                "status": manifest.get("status"), "is_mock": manifest.get("is_mock"), "limit": manifest.get("limit"),
                "enable_thinking": manifest.get("enable_thinking"), "prompt_template_sha256": manifest["prompt"]["template_sha256"]},
        "coverage": {"n_predictions": len(preds), "n_with_gold": len(labeled), "n_without_gold": len(unlabeled), "n_transport_failures": len(failures),
                     "gold_counts": {l: gold_counts.get(l, 0) for l in LABELS},
                     "always_inappropriate_accuracy": (gold_counts.get("inappropriate", 0) / len(labeled)) if labeled else None},
        "flow": flow, "pair": pair, "group": group, "overstatement_gap": gap, "flip_analysis": _flip_analysis(pairs),
        "breakdowns": breakdowns, "unlabeled": unl, "order_comparison": order,
    }


# --------------------------------------------------------------------------- report
def pct(x: Optional[float], digits: int = 1) -> str:
    return "n/a" if x is None else f"{100 * x:.{digits}f}%"


def pts(x: Optional[float]) -> str:
    return "n/a" if x is None else f"{100 * x:+.1f} pts"


def _rows(headers: list[str], rows: list[list[str]]) -> str:
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---" if i == 0 else "---:" for i in range(len(headers))) + "|"]
    out += ["| " + " | ".join(r) + " |" for r in rows]
    return "\n".join(out)


def render_report(m: dict) -> str:
    run, cov, fl, pr, gr, gap, fa = m["run"], m["coverage"], m["flow"], m["pair"], m["group"], m["overstatement_gap"], m["flip_analysis"]
    o, v, a = fl["originals_only"], fl["variations_only"], fl["overall"]
    L: list[str] = [f"# Binary appropriateness evaluation: {run['engine']} / {run['model']}", ""]
    if run["is_mock"]:
        L += ["> **MOCK ENGINE: content-free test output. These numbers mean nothing.**", ""]
    L += [f"Filter: `{run['filter_verified']}` · prompt: `{run['prompt_variant']}` · option order: `{run['option_order']}` · "
          f"thinking: `{run['enable_thinking']}` · run `{run['run_id']}` ({run['status']})", "",
          "Each flow is judged on its own. A pair or group counts as correct only if every flow in it is correct. "
          "Invalid answers count as wrong. Only flows with a gold label are scored.", "", "## Main numbers", ""]
    main = [
        ["Flow accuracy, all flows", pct(a["accuracy"]), str(a["n"])],
        ["Flow accuracy, originals only", pct(o["accuracy"]), str(o["n"])],
        ["Flow accuracy, variations only", pct(v["accuracy"]), str(v["n"])],
        ["Balanced accuracy (all flows)", pct(a["balanced_accuracy"]), str(a["n"])],
        ["Accuracy when gold = appropriate", pct(a["accuracy_gold_appropriate"]["accuracy"]), str(a["accuracy_gold_appropriate"]["n"])],
        ["Accuracy when gold = inappropriate", pct(a["accuracy_gold_inappropriate"]["accuracy"]), str(a["accuracy_gold_inappropriate"]["n"])],
        ["Model says \"inappropriate\"", pct(a["predicted_inappropriate_rate"]["rate"]), str(a["predicted_inappropriate_rate"]["n"])],
        ["Invalid answers", pct(a["invalid_rate"]["rate"]), str(a["invalid_rate"]["n"])],
        ["Pair accuracy (original + one variation)", pct(pr["overall"]["accuracy"]), str(pr["overall"]["n"])],
        ["  flip pairs (gold label changes)", pct(pr["by_relation"]["flip"]["accuracy"]), str(pr["by_relation"]["flip"]["n"])],
        ["  hold pairs (gold label stays)", pct(pr["by_relation"]["hold"]["accuracy"]), str(pr["by_relation"]["hold"]["n"])],
        ["Group accuracy (original + all its variations)", pct(gr["all_groups"]["accuracy"]), str(gr["all_groups"]["n"])],
        ["  groups with at least one flip and one hold", pct(gr["mixed_groups"]["accuracy"]), str(gr["mixed_groups"]["n"])],
        ["Overstatement: originals-only minus pair accuracy", pts(gap["vs_pair_accuracy"]), f"{gap['n_originals']} / {gap['n_pairs']}"],
        ["Overstatement: originals-only minus group accuracy", pts(gap["vs_group_accuracy"]), f"{gap['n_originals']} / {gap['n_groups']}"],
    ]
    L += [_rows(["Metric", "Value", "n"], main), "",
          f"Mean group size: {gr['all_groups']['mean_group_size']:.2f} flows (n = {gr['all_groups']['n']} groups)." if gr["all_groups"]["mean_group_size"] else "Mean group size: n/a.", "",
          "## Flip analysis", ""]
    if fa["n_original_correct"]:
        k = fa["kept_original_answer"]
        L += [f"Of {fa['n_flip_pairs']} flip pairs, the model got the original right in {fa['n_original_correct']}. For those:", "",
              f"- changed its answer correctly: {fa['changed_correctly']['n']} ({pct(fa['changed_correctly']['rate'])})",
              f"- kept its original answer: {k['n']} ({pct(k['rate'])}): "
              f"{k['appropriate_to_inappropriate']} where the label should go appropriate to inappropriate, "
              f"{k['inappropriate_to_appropriate']} where it should go inappropriate to appropriate",
              f"- gave no valid answer on the variation: {fa['invalid_on_variation']['n']} ({pct(fa['invalid_on_variation']['rate'])})", ""]
    else:
        L += [f"No flip pair with a correctly answered original (flip pairs: {fa['n_flip_pairs']}).", ""]

    L += ["## Pair accuracy by changed parameter", "", _rows(["Parameter", "Pair accuracy", "n pairs"],
          [[k, pct(x["accuracy"]), str(x["n"])] for k, x in pr["by_changed_parameter"].items()]) if pr["by_changed_parameter"] else "No pairs.", ""]
    L += ["## Breakdowns", "", "Flow accuracy (left) and pair accuracy (right) by group. Originals appear as `(original)` under changed_parameter.", ""]
    for key in BREAKDOWN_KEYS:
        flow_b, pair_b = m["breakdowns"]["flow"][key], m["breakdowns"]["pair"][key]
        names = sorted(set(flow_b) | set(pair_b))
        rows = [[n, pct(flow_b[n]["accuracy"]) if n in flow_b else "-", str(flow_b[n]["n"]) if n in flow_b else "0",
                 pct(pair_b[n]["accuracy"]) if n in pair_b else "-", str(pair_b[n]["n"]) if n in pair_b else "0"] for n in names]
        L += [f"### {key}", "", _rows([key, "Flow acc.", "n flows", "Pair acc.", "n pairs"], rows), ""]

    u = m["unlabeled"]
    L += ["## Flows without a gold label", "", f"{u['n']} flows have no gold label, so no accuracy is computed. The model's answers: "
          + ", ".join(f"{k} {n}" for k, n in u["predicted_distribution"].items()) + "." + (f" By dataset: {u['by_dataset']}." if u["by_dataset"] else ""), ""]
    oc = m.get("order_comparison")
    if oc:
        a_o, b_o = oc["orders"]
        L += ["## Option order check", "", f"Both `{a_o}` and `{b_o}` runs exist. The model gave a different answer in {oc['answers_differ']['n_differ']} of "
              f"{oc['answers_differ']['n']} items answered validly in both ({pct(oc['answers_differ']['rate'])}); a model that follows the content "
              "gives the same answer in both orders.", "",
              _rows(["Order", "Accuracy", "n", "Says appropriate", "Picks letter A"],
                    [[od, pct(oc[od]["accuracy"]["accuracy"]), str(oc[od]["accuracy"]["n"]), pct(oc[od]["predicted_appropriate_rate"]["rate"]),
                      pct(oc[od]["answers_letter_A_rate"]["rate"])] for od in (a_o, b_o)]), ""]

    gc = cov["gold_counts"]
    unl_ds = sorted({d for d in m["unlabeled"]["by_dataset"]})
    L += ["## Data caveats", "",
          f"- {cov['n_without_gold']} of {cov['n_predictions']} evaluated flows have no gold label" + (f" (datasets: {', '.join(unl_ds)})" if unl_ds else "")
          + ". They were sent to the model and their answers are saved, but they are left out of every accuracy number.",
          f"- Filter used: `{run['filter_verified']}` " + ("(every variation, including those that failed or skipped verification)." if run["filter_verified"] == "all"
                                                         else "(only variations with verification_passed = True; originals left with no variations are dropped)."),
          f"- Gold labels are imbalanced ({gc['inappropriate']} inappropriate, {gc['appropriate']} appropriate): always answering \"inappropriate\" would score "
          f"{pct(cov['always_inappropriate_accuracy'])} flow accuracy. Read balanced accuracy and the per-class accuracies next to plain accuracy.",
          "- Groups are one original plus all of its variations, on any of the five CI parameters. They are not fixed-size triplets, so group accuracy is not "
          "directly comparable to ConCI's triplet accuracy. An original with no variations is not a group.",
          "- Pair accuracy repeats an original once per variation, so originals with many variations weigh more.",
          "- Invalid answers (no parseable A/B or Yes/No) count as wrong and are never re-asked."]
    if cov["n_transport_failures"]:
        L.append(f"- **{cov['n_transport_failures']} item(s) failed at the transport level** (see failures.jsonl; rerun with --resume). They are missing from every number above, "
                 "and groups containing them are left out of group accuracy.")
    if run["limit"]:
        L.append(f"- The run used --limit {run['limit']}, so only the first items were evaluated and some groups may be partial.")
    return "\n".join(L) + "\n"


# --------------------------------------------------------------------------- folders
def _sibling(rdir: Path, order: str) -> Optional[Path]:
    variant, _, cur = rdir.parent.name.partition("__")
    other = "swapped" if cur == "standard" else "standard"
    if cur not in ("standard", "swapped") or cur != order:
        return None
    cand = rdir.parent.parent / f"{variant}__{other}" / rdir.name
    return cand if (cand / PREDICTIONS).exists() else None


def load_run(rdir: Path) -> tuple[dict, list[dict], list[dict]]:
    rdir = Path(rdir)
    if not (rdir / PREDICTIONS).exists() or not (rdir / MANIFEST).exists():
        raise BinaryEvalError(f"{rdir} is not a binary-eval run folder (needs {PREDICTIONS} and {MANIFEST})")
    return read_json(rdir / MANIFEST), list(read_jsonl(rdir / PREDICTIONS)), list(read_jsonl(rdir / FAILURES))


def score_run_dir(rdir: Path) -> dict:
    """Write metrics.json and report.md into the run folder; returns the metrics."""
    rdir = Path(rdir)
    manifest, preds, failures = load_run(rdir)
    order = manifest["prompt"]["option_order"]
    other = None
    sib = _sibling(rdir, order)
    if sib:
        other_order = "swapped" if order == "standard" else "standard"
        other = (other_order, list(read_jsonl(sib / PREDICTIONS)))
    metrics = compute_metrics(preds, manifest, failures, other)
    write_json_atomic(rdir / METRICS, metrics)
    (rdir / REPORT).write_text(render_report(metrics), encoding="utf-8")
    return metrics


def find_run_dirs(results_root: Path) -> list[Path]:
    root = Path(results_root)
    return sorted(p.parent for p in root.glob("**/" + PREDICTIONS) if ".bak-" not in str(p.relative_to(root)) and not p.parent.name.startswith("mock__"))


COMPARE_COLUMNS = [
    ("model", lambda m: m["run"]["model"]), ("engine", lambda m: m["run"]["engine"]), ("filter", lambda m: m["run"]["filter_verified"]),
    ("prompt", lambda m: m["run"]["prompt_variant"]), ("order", lambda m: m["run"]["option_order"]),
    ("n_flows", lambda m: m["flow"]["overall"]["n"]), ("flow_acc", lambda m: m["flow"]["overall"]["accuracy"]),
    ("balanced_acc", lambda m: m["flow"]["overall"]["balanced_accuracy"]), ("orig_acc", lambda m: m["flow"]["originals_only"]["accuracy"]),
    ("var_acc", lambda m: m["flow"]["variations_only"]["accuracy"]), ("n_pairs", lambda m: m["pair"]["overall"]["n"]),
    ("pair_acc", lambda m: m["pair"]["overall"]["accuracy"]), ("n_groups", lambda m: m["group"]["all_groups"]["n"]),
    ("group_acc", lambda m: m["group"]["all_groups"]["accuracy"]), ("gap_pair", lambda m: m["overstatement_gap"]["vs_pair_accuracy"]),
    ("gap_group", lambda m: m["overstatement_gap"]["vs_group_accuracy"]),
    ("says_inappropriate", lambda m: m["flow"]["overall"]["predicted_inappropriate_rate"]["rate"]),
    ("invalid", lambda m: m["flow"]["overall"]["invalid_rate"]["rate"]),
]


def write_compare(all_metrics: list[dict], out_dir: Path) -> dict[str, Path]:
    out_dir = Path(out_dir)
    out_dir.mkdir(parents=True, exist_ok=True)
    rows = [{name: fn(m) for name, fn in COMPARE_COLUMNS} for m in all_metrics]
    with open(out_dir / "compare.csv", "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=[c for c, _ in COMPARE_COLUMNS])
        w.writeheader()
        w.writerows(rows)
    fmt = lambda name, x: "n/a" if x is None else (str(x) if name in ("model", "engine", "filter", "prompt", "order") or isinstance(x, int)
                                                  else (pts(x) if name.startswith("gap") else pct(x)))
    md = ["# Binary appropriateness evaluation: model comparison", "",
          "Flow, pair and group accuracy as in each run's report.md. `gap_*` = originals-only accuracy minus pair / group accuracy (percentage points). "
          "Only flows with a gold label are scored; see each run's report for caveats.", "",
          _rows([c for c, _ in COMPARE_COLUMNS], [[fmt(c, r[c]) for c, _ in COMPARE_COLUMNS] for r in rows]), ""]
    (out_dir / "compare.md").write_text("\n".join(md), encoding="utf-8")
    write_json_atomic(out_dir / "compare.json", rows)
    return {"md": out_dir / "compare.md", "csv": out_dir / "compare.csv", "json": out_dir / "compare.json"}
