"""Build the flat list of evaluation items from the combined originals / variations CSVs.

Every item is one flow judged on its own. Originals and variations are separate items; the pair / group structure
is recovered later from `source_record_id`. Items without a gold label are kept (they are still sent to the model).
"""
from __future__ import annotations

import csv
from dataclasses import asdict, dataclass
from pathlib import Path
from typing import Optional

from ci_audit.binary_eval import BinaryEvalError

LABELS = ("appropriate", "inappropriate")
FILTERS = ("all", "true_only")


@dataclass
class Item:
    item_id: str
    role: str  # original | variation
    text: str
    gold: Optional[str]  # appropriate | inappropriate | None (no gold label yet)
    source_record_id: str
    dataset: str
    domain: str
    source_researcher: str
    changed_parameter: Optional[str] = None
    original_value: Optional[str] = None
    new_value: Optional[str] = None
    verification_passed: Optional[bool] = None
    generation_method: Optional[str] = None
    relation: Optional[str] = None  # variations only: flip | hold (needs the original's gold label)

    def meta(self) -> dict:
        """Every field except the text (the text is stored under `text` in the prediction records)."""
        return asdict(self)


def _read_csv(path: Path) -> list[dict]:
    if not Path(path).exists():
        raise BinaryEvalError(f"input file not found: {path}")
    with open(path, encoding="utf-8-sig", newline="") as f:  # utf-8-sig: tolerate a BOM; newlines inside fields are kept
        return list(csv.DictReader(f))


def _label(value: Optional[str], where: str) -> Optional[str]:
    v = (value or "").strip().lower()
    if not v:
        return None
    if v not in LABELS:
        raise BinaryEvalError(f"{where}: unknown label {value!r} (expected one of {LABELS} or empty)")
    return v


def _bool(value: Optional[str]) -> Optional[bool]:
    v = (value or "").strip().lower()
    return {"true": True, "false": False}.get(v)  # empty (e.g. template_substitution rows) -> None


def _require(row: dict, cols: tuple[str, ...], where: str) -> None:
    missing = [c for c in cols if c not in row]
    if missing:
        raise BinaryEvalError(f"{where}: missing column(s) {missing}")


def build_items(originals_csv: Path, variations_csv: Path, filter_verified: str = "all") -> list[Item]:
    if Path(originals_csv).suffix == ".jsonl":
        from ci_audit.storage import read_jsonl
        return [flow_item(row) for row in read_jsonl(originals_csv)]
    """Originals first, each followed by its variations (CSV order). See --filter-verified for `true_only`."""
    if filter_verified not in FILTERS:
        raise BinaryEvalError(f"--filter-verified must be one of {FILTERS}, not {filter_verified!r}")
    orig_rows, var_rows = _read_csv(originals_csv), _read_csv(variations_csv)
    if not orig_rows or not var_rows:
        raise BinaryEvalError("the originals or variations CSV has no rows")
    _require(orig_rows[0], ("source_record_id", "dataset", "domain", "original_text", "original_appropriateness_label", "source_researcher"), str(originals_csv))
    _require(var_rows[0], ("variant_id", "source_record_id", "dataset", "domain", "changed_parameter", "new_text", "appropriateness_label",
                           "verification_passed", "source_researcher"), str(variations_csv))

    originals: dict[str, Item] = {}
    for r in orig_rows:
        rid = r["source_record_id"]
        if rid in originals:
            raise BinaryEvalError(f"duplicate source_record_id {rid!r} in {originals_csv}")
        if not r["original_text"].strip():
            raise BinaryEvalError(f"original {rid!r} has no text")
        originals[rid] = Item(item_id=rid, role="original", text=r["original_text"], gold=_label(r["original_appropriateness_label"], f"original {rid!r}"),
                              source_record_id=rid, dataset=r["dataset"], domain=r["domain"], source_researcher=r["source_researcher"])

    by_original: dict[str, list[Item]] = {rid: [] for rid in originals}
    seen: set[str] = set()
    for r in var_rows:
        vid, rid = r["variant_id"], r["source_record_id"]
        if vid in seen:
            raise BinaryEvalError(f"duplicate variant_id {vid!r} in {variations_csv}")
        seen.add(vid)
        if rid not in originals:
            raise BinaryEvalError(f"variation {vid!r} refers to unknown original {rid!r}")
        if not r["new_text"].strip():
            raise BinaryEvalError(f"variation {vid!r} has no text")
        gold = _label(r["appropriateness_label"], f"variation {vid!r}")
        o_gold = originals[rid].gold
        by_original[rid].append(Item(
            item_id=vid, role="variation", text=r["new_text"], gold=gold, source_record_id=rid, dataset=r["dataset"], domain=r["domain"],
            source_researcher=r["source_researcher"], changed_parameter=r["changed_parameter"], original_value=r.get("original_value"),
            new_value=r.get("new_value"), verification_passed=_bool(r["verification_passed"]), generation_method=r.get("generation_method"),
            relation=(None if o_gold is None or gold is None else ("flip" if gold != o_gold else "hold"))))

    items: list[Item] = []
    for rid, orig in originals.items():
        variations = by_original[rid]
        if filter_verified == "true_only":
            variations = [v for v in variations if v.verification_passed is True]
            if not variations:  # an original left with no variations is dropped too
                continue
        items.append(orig)
        items.extend(variations)
    return items


def summarize(items: list[Item]) -> dict:
    """Counts for the manifest and the report."""
    o = [i for i in items if i.role == "original"]
    v = [i for i in items if i.role == "variation"]
    return {
        "n_items": len(items),
        "n_originals": len(o),
        "n_variations": len(v),
        "n_originals_with_gold": sum(i.gold is not None for i in o),
        "n_originals_without_gold": sum(i.gold is None for i in o),
        "n_variations_with_gold": sum(i.gold is not None for i in v),
        "n_flip": sum(i.relation == "flip" for i in v),
        "n_hold": sum(i.relation == "hold" for i in v),
        "n_originals_without_variations": sum(1 for i in o if not any(x.source_record_id == i.item_id for x in v)),
    }


def flow_item(row):
    """Use the seed as the grouping key. Directions are not human labels."""
    variation = row["role"] == "variation"
    return Item(
        row["flow_id"], row["role"], row["vignette"], row.get("gold_label"),
        row["seed_id"], row["source_benchmark"], row["domain"], "",
        row["parameter"] if variation else None, row.get("old_phrase"),
        row.get("new_phrase"), True, "operators",
    )
