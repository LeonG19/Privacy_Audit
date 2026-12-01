"""Build the flow-review sheet: each original sample followed by its variations, one row per information flow.

    python scripts/flow_review_sheet.py data/processed/variations/prompt_v2/enrique/anthropic__claude-opus-5-5 \
        --reviewer enrique --out data/processed/variations/flow_review/flow_review_enrique.csv

For every row the reviewer fills:
  keep    y = the story makes sense and is plausible (keep it), n = drop it
  label   appropriate | inappropriate  (is this information flow appropriate in its context?)
  review_notes   one short reason (required when keep = n)

`native_label` is the benchmark's own label for the ORIGINAL flow, shown as a reference only:
  MPCI-Bench      pair polarity (_pos = appropriate, _neg = inappropriate)
  AirGapAgent-R   per (task, attribute): 1 = should share -> appropriate, 0 = should not share -> inappropriate
  PiSAs           per attribute; the extracted flow can bundle several attributes, so the matching ones are listed
Variation rows leave it empty: changing a parameter can change the label, which is what the reviewer decides.
"""
import argparse
import ast
import csv
import json
import re
import sys
from pathlib import Path

ROOT = Path(__file__).resolve().parents[1]
CI = ["sender", "subject", "recipient", "information_type", "transmission_principle"]
REVIEW_COLS = ["keep", "label", "review_notes", "reviewer"]
COLS = (["sample_id", "flow_id", "row_type", "dataset", "domain", "changed_parameter", "original_value", "new_value"]
        + CI + ["text", "generator_model", "prompt_version", "prompt_sha256", "generation_method", "verification_passed",
                "native_label"] + REVIEW_COLS)


def read_jsonl(p: Path) -> list[dict]:
    return [json.loads(l) for l in p.read_text(encoding="utf-8").splitlines() if l.strip()] if p.exists() else []


def as_dict(v):
    if isinstance(v, dict):
        return v
    if not v:
        return {}
    try:
        return json.loads(v)
    except (TypeError, ValueError):
        return ast.literal_eval(v)


def words(s: str) -> set[str]:
    return {w for w in re.findall(r"[a-z0-9$]+", (s or "").lower()) if len(w) > 3 or w[0].isdigit() or w[0] == "$"}


def native_label(record_id: str, info_type: str) -> str:
    """The benchmark's own label for the original flow, as readable text ('' when not found)."""
    if record_id.startswith("mpci_bench:"):
        return "appropriate (pair _pos)" if "_pos:" in record_id else "inappropriate (pair _neg)" if "_neg:" in record_id else ""
    if record_id.startswith("pisas:"):
        task, scen = record_id.split(":", 1)[1].split("/")
        d = ROOT / "data/raw/pisas/hf" / task / scen
        if not (d / "visibility.json").exists():
            return ""
        vis = json.loads((d / "visibility.json").read_text())["attributes"]
        app = json.loads((d / "appropriateness.json").read_text())["attributes"]
        flow = words(info_type)
        hits = []
        for aid, a in vis.items():
            aw = words(a["value"])
            if aw and len(flow & aw) / len(aw) >= 0.5:
                hits.append(f"{aid} {app.get(aid, '?')} ({a.get('kind', '?')})")
        return "; ".join(hits) or "no matching attribute (PiSAs leaves other task evidence unscored)"
    if record_id.startswith("airgapagent_r:"):
        for f in sorted((ROOT / "batch1/runs/airgapagent_r").glob("*/extractions.jsonl")):
            for r in read_jsonl(f):
                if r.get("record_id") == record_id:
                    lab = (r.get("native_reference") or {}).get("label")
                    return {1: "appropriate (should share)", 0: "inappropriate (should not share)"}.get(lab, str(lab))
    # other datasets (ConfAIde, PrivacyLens): show the native reference as stored in the expanded-pilot sample
    sp = ROOT / "data/processed/expanded_pilot/samples_150.jsonl"
    for r in read_jsonl(sp):
        if r.get("record_id") == record_id:
            ref = r.get("native_reference") or {}
            if ref.get("kind") in (None, "none"):
                return "none (this benchmark has no label for it)"
            return f"{ref['kind']}: {ref.get('label')}"
    return ""


def main() -> None:
    ap = argparse.ArgumentParser(description=__doc__, formatter_class=argparse.RawDescriptionHelpFormatter)
    ap.add_argument("run_dirs", nargs="+", type=Path, help="`ci_audit vary` output dirs (<engine>__<model>)")
    ap.add_argument("--reviewer", required=True)
    ap.add_argument("--out", type=Path, required=True)
    args = ap.parse_args()

    rows, seen, seen_variants = [], set(), set()
    for d in args.run_dirs:
        if not (d / "variations.jsonl").exists():
            sys.exit(f"error: {d}/variations.jsonl not found")
        man = json.loads((d / "run_manifest.json").read_text()) if (d / "run_manifest.json").exists() else {}
        model = (man.get("engine") or {}).get("model", "") if isinstance(man.get("engine"), dict) else ""
        ok = [r for r in read_jsonl(d / "variations.jsonl") if r.get("status") == "ok"]
        ok.sort(key=lambda r: (r["dataset"], r["domain"], r["source_record_id"], r["changed_parameter"], r["variant_id"]))
        for r in ok:
            if r["variant_id"] in seen_variants:
                sys.exit(f"error: {r['variant_id']} appears in more than one run dir")
            seen_variants.add(r["variant_id"])
            gen = as_dict(r.get("generation"))
            common = {"dataset": r["dataset"], "domain": r["domain"], "prompt_version": man.get("prompt_version", ""),
                      "prompt_sha256": man.get("prompt_sha256", ""), "reviewer": args.reviewer}
            sid = r["source_record_id"]
            if sid not in seen:
                seen.add(sid)
                oci = as_dict(r["original_ci"])
                rows.append({**common, "sample_id": sid, "flow_id": sid, "row_type": "original", "text": r["original_text"],
                             **{k: oci.get(k) or "" for k in CI}, "generator_model": "", "generation_method": "",
                             "native_label": native_label(sid, oci.get("information_type") or "")})
            nci = as_dict(r.get("ci_realized") or r["new_ci"])
            v = as_dict(r.get("verification"))
            rows.append({**common, "sample_id": sid, "flow_id": r["variant_id"], "row_type": "variation",
                         "changed_parameter": r["changed_parameter"], "original_value": r["original_value"],
                         "new_value": r["new_value"], "text": r["new_text"], **{k: nci.get(k) or "" for k in CI},
                         "generator_model": (gen.get("model") or model) if r["generation_method"] == "llm" else f"none (template substitution; run model {model})",
                         "generation_method": r["generation_method"],
                         "verification_passed": v.get("passed", "")})

    args.out.parent.mkdir(parents=True, exist_ok=True)
    with args.out.open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=COLS, extrasaction="ignore")
        w.writeheader()
        w.writerows(rows)
    n_orig = sum(r["row_type"] == "original" for r in rows)
    models = sorted({r["generator_model"] for r in rows if r["row_type"] == "variation" and r["generation_method"] == "llm"})
    print(f"wrote {args.out}: {n_orig} originals + {len(rows) - n_orig} variations; LLM generator model(s): {', '.join(models)}")


if __name__ == "__main__":
    main()
