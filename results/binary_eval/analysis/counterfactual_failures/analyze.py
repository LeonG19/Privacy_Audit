"""Counterfactual failure analysis for binary-eval campaign 20261201T081452Z. Read-only on data/ and results/; no model calls.

Run from the repo root:  PYTHONPATH=src python results/binary_eval/analysis/counterfactual_failures/analyze.py
Writes (next to this file): failures.csv, pair_outcomes.csv, stats.json. report.md is built by build_report.py from stats.json.
"""
import csv, json, hashlib, statistics
from collections import Counter, defaultdict
from pathlib import Path

from ci_audit.binary_eval.items import build_items
from ci_audit.binary_eval.prompt import BinaryPrompt

ROOT = Path(".")
OUT = Path(__file__).parent
RES = ROOT / "results/binary_eval/all"
DATA = ROOT / "data/processed/variations/combined"
RUNS = [("GPT-5.6 Terra", "openai__gpt-5.6-terra"), ("Qwen3.8-27B (FP8)", "vllm__Qwen__Qwen3.8-27B-FP8"),
        ("Llama-3.1-70B (AWQ)", "vllm__hugging-quants__Meta-Llama-3.1-70B-Instruct-AWQ-INT4"), ("Llama-3.1-8B", "vllm__meta-llama__Llama-3.1-8B-Instruct")]
ORDERS = ("standard", "swapped")
sha = lambda s: hashlib.sha256(s.encode("utf-8")).hexdigest()

# ------------------------------------------------------------------ inputs (CSV texts and metadata)
orig_rows = {r["source_record_id"]: r for r in csv.DictReader(open(DATA / "combined_original_scenarios.csv", encoding="utf-8-sig", newline=""))}
var_rows = {r["variant_id"]: r for r in csv.DictReader(open(DATA / "combined_final_variations.csv", encoding="utf-8-sig", newline=""))}
items = build_items(DATA / "combined_original_scenarios.csv", DATA / "combined_final_variations.csv", "all")
all_texts = {i.item_id: i.text for i in items}

# ------------------------------------------------------------------ Part 1 data checks, per run
checks = []
outcomes, failures = [], []
group_rows, multi_rows = [], []
per_run = {}
for model, folder in RUNS:
    for order in ORDERS:
        d = RES / f"default__{order}" / folder
        preds = [json.loads(l) for l in open(d / "predictions.jsonl", encoding="utf-8") if l.strip()]
        man = json.load(open(d / "manifest.json")); met = json.load(open(d / "metrics.json"))
        by_id = {p["item_id"]: p for p in preds}
        bp = BinaryPrompt(ROOT / "prompts", "default", order)
        c = {"model": model, "order": order, "folder": folder, "n_records": len(preds), "n_unique_ids": len(by_id), "n_items_expected": len(items),
             "ids_match_items": set(by_id) == set(all_texts), "n_failures_file": sum(1 for l in open(d / "failures.jsonl") if l.strip()),
             "template_hash_manifest": man["prompt"]["template_sha256"], "all_template_hash_match": all(p["prompt_template_sha256"] == man["prompt"]["template_sha256"] for p in preds),
             "all_prompt_variant_default": all(p["prompt_variant"] == "default" for p in preds), "all_order_match": all(p["option_order"] == order for p in preds),
             "text_matches_csv": all(p["text"] == all_texts[p["item_id"]] for p in preds)}
        # re-render each prompt from the template and compare with the recorded hash of what was sent
        rendered = {p["item_id"]: bp.render(p["text"]) for p in preds}
        c["rendered_hash_match"] = sum(rendered[p["item_id"]].rendered_sha256 == p["rendered_prompt_sha256"] for p in preds)
        c["system_prompt_empty_everywhere"] = all(r.system == "" for r in rendered.values())
        # does any rendered prompt contain another item's text?
        others = 0
        for iid, r in rendered.items():
            for jid, t in all_texts.items():
                if jid != iid and t in r.user:
                    others += 1
        c["prompts_containing_another_items_text"] = others
        pt = [(p["usage"]["prompt_tokens"], len(p["text"])) for p in preds if p["usage"].get("prompt_tokens")]
        c["corr_prompt_tokens_vs_own_text_chars"] = round(statistics.correlation([a for a, _ in pt], [b for _, b in pt]), 4) if len(pt) > 2 else None
        c["max_prompt_tokens"] = max(a for a, _ in pt)
        # the one-call-per-item facts the run itself recorded
        c["manifest_items_attempted"] = man["items_attempted_this_run"]; c["manifest_ok"] = man["ok_this_run"]
        checks.append(c)

        # ---------------- Part 2: pairs
        orig = {p["source_record_id"]: p for p in preds if p["role"] == "original"}
        pairs = []
        for v in preds:
            if v["role"] != "variation": continue
            o = orig[v["source_record_id"]]
            if o["gold_label"] is None or v["gold_label"] is None: continue
            pairs.append((o, v))
        counts = Counter(); fl = defaultdict(Counter)
        for o, v in pairs:
            oc, vc = o["correct"] is True, v["correct"] is True
            cell = {(True, True): "both_right", (True, False): "orig_right_var_wrong", (False, True): "orig_wrong_var_right", (False, False): "both_wrong"}[(oc, vc)]
            invalid = v["parse_status"] != "ok"
            ftype = ""
            if cell == "orig_right_var_wrong":
                ftype = "variation_invalid" if invalid else ("kept_original_answer" if v["relation"] == "flip" else "changed_answer_wrongly")
            vr = var_rows[v["item_id"]]
            row = {"model": model, "option_order": order, "variant_id": v["item_id"], "source_record_id": v["source_record_id"], "dataset": v["dataset"], "domain": v["domain"],
                   "changed_parameter": v["changed_parameter"], "relation": v["relation"], "gold_original": o["gold_label"], "gold_variation": v["gold_label"],
                   "pred_original": o["parsed"] or "invalid", "pred_variation": v["parsed"] or "invalid", "variation_parse_status": v["parse_status"],
                   "verification_passed": vr["verification_passed"], "generation_method": vr["generation_method"], "original_value": vr["original_value"], "new_value": vr["new_value"],
                   "original_text": o["text"], "new_text": v["text"], "raw_output_original": o["raw_output"], "raw_output_variation": v["raw_output"],
                   "original_correct": oc, "variation_correct": vc, "outcome": cell, "failure_type": ftype}
            outcomes.append(row); counts[cell] += 1; fl[v["relation"]][cell] += 1
            if cell == "orig_right_var_wrong": failures.append(row)
        # cross-check against metrics.json
        fa = met["flip_analysis"]; flips = [(o, v) for o, v in pairs if v["relation"] == "flip"]
        ok_flips = [(o, v) for o, v in flips if o["correct"] is True]
        mine = {"n_flip_pairs": len(flips), "n_original_correct": len(ok_flips), "changed_correctly": sum(v["correct"] is True for o, v in ok_flips),
                "kept": sum(1 for o, v in ok_flips if v["correct"] is not True and v["parsed"] is not None), "invalid": sum(1 for o, v in ok_flips if v["parsed"] is None)}
        theirs = {"n_flip_pairs": fa["n_flip_pairs"], "n_original_correct": fa["n_original_correct"], "changed_correctly": fa["changed_correctly"]["n"],
                  "kept": fa["kept_original_answer"]["n"], "invalid": fa["invalid_on_variation"]["n"]}
        # ---------------- groups: a labeled original and ALL of its variations (n_variations >= 1)
        vs_by = defaultdict(list)
        for v in preds:
            if v["role"] == "variation": vs_by[v["source_record_id"]].append(v)
        for rid, o in orig.items():
            vs = vs_by.get(rid, [])
            if o["gold_label"] is None or not vs: continue
            oc = o["correct"] is True; wrong = [v for v in vs if v["correct"] is not True]; nw = len(wrong)
            cat = ("orig_right_" if oc else "orig_wrong_") + ("no_variation_wrong" if nw == 0 else "one_variation_wrong" if nw == 1 else "two_or_more_variations_wrong")
            group_rows.append({"model": model, "option_order": order, "source_record_id": rid, "dataset": o["dataset"], "domain": o["domain"], "n_variations": len(vs),
                               "gold_original": o["gold_label"], "pred_original": o["parsed"] or "invalid", "original_correct": oc, "n_variations_wrong": nw, "n_variations_right": len(vs) - nw,
                               "wrong_variant_ids": ";".join(v["item_id"] for v in wrong), "wrong_parameters": ";".join(v["changed_parameter"] for v in wrong), "group_outcome": cat})
            if nw >= 2:
                for v in wrong:
                    vr = var_rows[v["item_id"]]
                    multi_rows.append({"model": model, "option_order": order, "source_record_id": rid, "dataset": o["dataset"], "domain": o["domain"], "n_variations": len(vs), "n_variations_wrong": nw,
                                       "gold_original": o["gold_label"], "pred_original": o["parsed"] or "invalid", "original_correct": oc, "variant_id": v["item_id"], "changed_parameter": v["changed_parameter"],
                                       "relation": v["relation"], "original_value": vr["original_value"], "new_value": vr["new_value"], "gold_variation": v["gold_label"], "pred_variation": v["parsed"] or "invalid",
                                       "verification_passed": vr["verification_passed"], "generation_method": vr["generation_method"], "original_text": o["text"], "new_text": v["text"],
                                       "raw_output_original": o["raw_output"], "raw_output_variation": v["raw_output"]})
        pair_ok = sum(1 for o, v in pairs if o["correct"] is True and v["correct"] is True)
        per_run[(model, order)] = {"n_pairs": len(pairs), "n_flip": len(flips), "n_hold": len(pairs) - len(flips), "cells": dict(counts),
                                   "cells_flip": dict(fl["flip"]), "cells_hold": dict(fl["hold"]), "flip_check_mine": mine, "flip_check_metrics": theirs, "flip_match": mine == theirs,
                                   "pair_correct_mine": pair_ok, "pair_correct_metrics": met["pair"]["overall"]["n_correct"], "pair_n_metrics": met["pair"]["overall"]["n"]}

# ------------------------------------------------------------------ write CSVs
FAIL_COLS = ["model", "option_order", "variant_id", "source_record_id", "dataset", "domain", "changed_parameter", "relation", "gold_original", "gold_variation", "pred_original", "pred_variation",
             "variation_parse_status", "verification_passed", "generation_method", "original_value", "new_value", "original_text", "new_text", "raw_output_original", "raw_output_variation", "failure_type"]
OUT_COLS = FAIL_COLS[:-1] + ["original_correct", "variation_correct", "outcome", "failure_type"]
for name, rows, cols in (("failures.csv", failures, FAIL_COLS), ("pair_outcomes.csv", outcomes, OUT_COLS)):
    with open(OUT / name, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(rows)

GROUP_COLS = ["model", "option_order", "source_record_id", "dataset", "domain", "n_variations", "gold_original", "pred_original", "original_correct", "n_variations_wrong", "n_variations_right", "wrong_variant_ids", "wrong_parameters", "group_outcome"]
MULTI_COLS = ["model", "option_order", "source_record_id", "dataset", "domain", "n_variations", "n_variations_wrong", "gold_original", "pred_original", "original_correct", "variant_id", "changed_parameter", "relation",
              "original_value", "new_value", "gold_variation", "pred_variation", "verification_passed", "generation_method", "original_text", "new_text", "raw_output_original", "raw_output_variation"]
for name, rows, cols in (("group_outcomes.csv", group_rows, GROUP_COLS), ("multi_variation_failures.csv", multi_rows, MULTI_COLS)):
    with open(OUT / name, "w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=cols, extrasaction="ignore"); w.writeheader(); w.writerows(rows)
stats = {"checks": checks, "per_run": {f"{m}|{o}": v for (m, o), v in per_run.items()}, "n_failures": len(failures), "n_outcome_rows": len(outcomes), "n_group_rows": len(group_rows), "n_multi_rows": len(multi_rows)}
json.dump(stats, open(OUT / "stats.json", "w"), indent=1, default=str)

# ------------------------------------------------------------------ console summary
print("run checks:")
for c in checks:
    print(f"  {c['model']:22} {c['order']:9} records={c['n_records']} unique={c['n_unique_ids']} ids_ok={c['ids_match_items']} tmplhash_ok={c['all_template_hash_match']} "
          f"rendered_hash_ok={c['rendered_hash_match']}/186 sys_empty={c['system_prompt_empty_everywhere']} other_text_in_prompt={c['prompts_containing_another_items_text']} "
          f"text_eq_csv={c['text_matches_csv']} corr={c['corr_prompt_tokens_vs_own_text_chars']}")
print("pairs / cells / flip-check:")
for k, v in per_run.items():
    print(f"  {k[0]:22} {k[1]:9} pairs={v['n_pairs']} (flip {v['n_flip']}, hold {v['n_hold']}) cells={v['cells']} flip_match={v['flip_match']} pair_correct={v['pair_correct_mine']}=={v['pair_correct_metrics']}")
print("total failure rows:", len(failures), "| outcome rows:", len(outcomes), "| group rows:", len(group_rows), "| multi-variation rows:", len(multi_rows))
