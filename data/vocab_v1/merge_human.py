"""Merge typed student CSV additions. Never infer an absent type or a direction."""

from copy import deepcopy
import csv
from pathlib import Path
import re
import build as b

SECTIONS = {
    "actor": "actors",
    "recipient": "actors",
    "sender": "actors",
    "information_type": "information_types",
    "purpose": "purposes",
    "condition": "conditions",
}
TEXT = {"actors": "name", "information_types": "name", "purposes": "phrase", "conditions": "sentence"}


def normalize(s):
    return re.sub(r"^(a|an|the) ", "", " ".join(re.findall(r"\w+", s.casefold())))


def seq(s):
    return sorted(set(v.strip() for v in re.split(r"[|;,]", s) if v.strip()))


def boolean(s):
    if s.lower() not in ("true", "false"):
        raise ValueError("use true or false")
    return s.lower() == "true"


def apply(d, r, provenance):
    sec = SECTIONS.get(r.get("section"), r.get("section"))
    if sec not in TEXT:
        raise ValueError("missing or unknown section")
    field = TEXT[sec]
    value = r.get(field) or r.get("value") or r.get("name")
    if not value:
        raise ValueError("missing wording")
    if any(r.get(k) for k in ("prediction", "direction", "label")):
        raise ValueError("descriptive fields only")
    for a in d[sec]:
        if normalize(a[field]) == normalize(value):
            a.setdefault("also_submitted_by", []).append(provenance)
            return "existing wording"
        if r.get("id") == a["id"]:
            raise ValueError("id already in use")
    x = {"id": r["id"], field: value, "provenance": provenance}
    rules = d["coherence_rules"]
    if sec == "actors":
        if r["relation_to_subject"] == "self":
            raise ValueError("one subject per domain")
        for k in ["kind", "relation_to_subject", "institution", "confidentiality_duty"]:
            x[k] = r[k]
        x["needs_to_know"] = seq(r.get("needs_to_know", ""))
        x["can_send"] = boolean(r["can_send"])
        x["can_receive"] = boolean(r["can_receive"])
        if not x["can_send"] and not x["can_receive"]:
            raise ValueError("actor has no role")
        if x["can_send"]:
            rules["sender_information_types"][x["id"]] = seq(r["holds"])
        if x["can_receive"]:
            rules["recipient_purposes"][x["id"]] = seq(
                r.get("plausible_purposes") or r.get("needs_to_know", "")
            )
    elif sec == "information_types":
        for k in ["example_record", "sensitivity", "sensitivity_reason", "special_category"]:
            x[k] = r[k]
        for name, mapping in [
            ("senders", "sender_information_types"),
            ("purposes", "purpose_information_types"),
        ]:
            if not seq(r[name]):
                raise ValueError("missing " + name)
            for key in seq(r[name]):
                rules[mapping][key].append(x["id"])
                if name == "purposes":
                    next(p for p in d["purposes"] if p["id"] == key)["needs"].append(x["id"])
    elif sec == "purposes":
        x.update(category=r["category"], needs=seq(r["needs"]))
        if not seq(r["recipients"]):
            raise ValueError("missing recipients")
        for key in seq(r["recipients"]):
            rules["recipient_purposes"][key].append(x["id"])
            next(a for a in d["actors"] if a["id"] == key)["needs_to_know"].append(x["id"])
        rules["purpose_information_types"][x["id"]] = list(x["needs"])
    else:
        x["type"] = r["type"]
        for k in ("form", "timing", "duration", "extent"):
            x[k] = r.get(k) or None
        required = {
            k: seq(r["requires_" + k])
            for k in ["sender", *b.slots]
            if k != "condition" and r.get("requires_" + k)
        }
        if required:
            rules["condition_requires"][x["id"]] = required
    d[sec].append(x)
    return "added"


def read_lists(files):
    groups = b.defaultdict(list)
    log = []
    for file in files:
        with file.open(encoding="utf-8-sig", newline="") as f:
            reader = csv.DictReader(f)
            for line, row in enumerate(reader, 2):
                src = dict(file=file.relative_to(b.ROOT).as_posix(), record="row " + str(line))
                r = {
                    k.strip().casefold().replace(" ", "_"): (v or "").strip() for k, v in row.items() if k
                }
                name = b.slug(r.get("domain") or file.stem)
                if None in row or name not in map(b.slug, b.NAMES):
                    log.append({**src, "status": "check domain or extra cells"})
                    continue
                groups[name].append((r, src))
    return groups, log


def main():
    files = sorted((b.OUT / "human").glob("*.csv"))
    if not files:
        print("No human CSV files found. No changes.")
        return
    if not __debug__:
        raise RuntimeError("Run with Python checks enabled.")
    groups, log = read_lists(files)

    def merge(d):
        for row, src in groups[b.slug(d["domain"])]:
            copy = deepcopy(d)
            try:
                status = apply(copy, row, src)
                b.validate(copy)
            except (ValueError, KeyError, StopIteration, AssertionError) as e:
                status = "needs review: " + (str(e) or "invalid type or reference")
            else:
                d.update(copy)
            log.append({**src, "status": status})

    b.build(merge)
    b.save("merge_log.json", log)
    print(b.Counter(x["status"] for x in log))


if __name__ == "__main__":
    main()
