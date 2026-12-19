"""Retain verified cells and remap only previously rejected terms and PiSAs senders."""

import asyncio, csv, json, re
from collections import Counter
from .core import (
    read,
    S,
    O,
    Calls,
    match,
    rows,
    lines,
    vocab,
    write_json_atomic,
    sha256_file,
)
from .seeds import allowed, blind_text
from .review import export


def canonical(book, k, t):
    if k in ("sender", "recipient", "subject"):
        return book["aliases"]["roles"].get(t, t)
    return t


def supported(k, t, span, text, book):
    if t == "unknown" or not match(span, text) or not allowed(k, t, book):
        return False
    if k == "condition_text":
        return match(t, text)
    if k == "emergency" and t == "no":
        return bool(
            re.search(
                r"non[- ]?emergency|no emergency|not (?:an )?emergency", span, re.I
            )
        )
    if k == "confidentiality" and t == "none":
        return bool(
            re.search(
                r"not confidential|no (?:promise|confidentiality)|without confidentiality",
                span,
                re.I,
            )
        )
    if k == "consent" and t == "absent":
        return bool(re.search(r"without|no |not |never|absen", span, re.I))
    if k == "storage":
        return bool(re.search(r"stor|retain|delet|retention|kept", span, re.I))
    return True


def cast_role(r, k, t, span):
    """A coordinator title alone does not establish managerial authority."""
    person = r["ci"].get(k)
    if not person:
        return None
    name = person.split("'s ")[0].strip()
    if not re.search(r"(?<!\w)" + re.escape(name) + r"(?!\w)", span, re.I):
        return None
    if t == "self" and (k == "subject" or r["ci"].get("subject") == person):
        return t
    title = span.split("(", 1)[-1].split(", team")[0].lower()
    if re.search(r"\bmanager\b", title):
        return "manager"
    if "physician" in title:
        return "doctor"
    if "thesis supervisor" in title:
        return "advisor"
    if t == "individual" and name in span:
        return t
    if t == "coworker" and "team " in span.lower():
        return t
    if t.replace("_", " ") in title:
        return t
    return None


def set_term(r, k, t):
    if k in r["terms"]:
        r["terms"][k] = t
    else:
        r["terms"]["transmission_principle"][k] = t


def write_table(path, items):
    with path.open("w", newline="", encoding="utf-8-sig") as f:
        w = csv.DictWriter(f, list(items[0]))
        w.writeheader()
        w.writerows(items)


async def repair(args):
    base = S / "before_tonight/normalized.jsonl"
    data = rows(base)
    book = vocab()
    calls = Calls(args, S)
    missing = Counter()
    requested = Counter()

    async def process(r):
        text = blind_text(r["text"])
        keys = []
        for k, f in r["fields"].items():
            if f["term"] != "unknown":
                continue
            raw = f["raw_term"]
            if raw != "unknown" and not allowed(k, raw, book):
                missing[k, raw] += 1
            if raw == "unknown" and not (k == "sender" and r["dataset"] == "pisas"):
                continue
            keys.append(k)
        if not keys:
            return
        requested.update(keys)
        payload = dict(
            fields=keys,
            vignette=text,
            benchmark=r["dataset"],
            focal_values={k: r["ci"].get(k) for k in keys if k in r["ci"]},
        )
        for attempt in range(3):
            try:
                result = await calls.ask("remap", payload, {}, attempt)
                if isinstance(result, dict):
                    break
            except json.JSONDecodeError:
                continue
        else:
            raise ValueError("Invalid result for " + r["seed_id"])
        for k in keys:
            f = result.get(k) or {}
            if not isinstance(f, dict):
                continue
            raw = f.get("term") or "unknown"
            span = f.get("span") or ""
            if not isinstance(raw, str) or not isinstance(span, str):
                continue
            t = canonical(book, k, raw)
            if raw != "unknown" and not allowed(k, raw, book):
                missing[k, raw] += 1
            if not supported(k, t, span, text, book):
                continue
            if (
                r["dataset"] == "pisas"
                and k in ("sender", "recipient", "subject")
                and k in r["ci"]
            ):
                t = cast_role(r, k, t, span)
                if not t:
                    continue
            r["fields"][k] = dict(
                term=t,
                raw_term=raw,
                span=span,
                confidence=f.get("confidence", "low"),
                verified=True,
            )
            set_term(r, k, t)

    await asyncio.gather(*(process(r) for r in data))
    lines(S / "normalized.jsonl", data)
    write_table(
        S / "missing_terms.csv",
        [
            dict(
                field=k,
                term=t,
                occurrences=n,
                alias=canonical(book, k, t) if canonical(book, k, t) != t else "",
            )
            for (k, t), n in sorted(missing.items())
        ],
    )
    write_json_atomic(
        S / "manifest.json",
        dict(
            **calls.meta,
            count=len(data),
            split="all",
            requested=requested,
            baseline_sha256=sha256_file(base),
            normalized_sha256=sha256_file(S / "normalized.jsonl"),
            unknown=sum(
                f["term"] == "unknown" for x in data for f in x["fields"].values()
            ),
        ),
    )


def impact():
    """Separate explicit preconditions from input terms and exclusion guards."""
    from .review import candidates, validate
    from .plan import lookup
    import jsonschema

    ops = []
    for o in candidates().values():
        if not o["quote_verified"]:
            continue
        try:
            validate(o)
        except (ValueError, jsonschema.ValidationError):
            continue
        ops.append(o)
    tests = read(O / "test_operators.json")
    summary = []
    details = []
    for phase, path in [
        ("before", S / "before_tonight/normalized.jsonl"),
        ("after", S / "normalized.jsonl"),
    ]:
        counts = Counter()
        data = rows(path)
        for r in data:
            for k, f in r["fields"].items():
                if f["term"] != "unknown":
                    continue
                affected = {
                    kind: []
                    for kind in ("from_term", "precondition", "guard", "fixture")
                }
                for o in ops + tests:
                    if r["domain"] not in o["scope_domains"]:
                        continue
                    req = [("from_term", o["parameter"], o["change"]["from"])]
                    req.extend(
                        (kind, key, val)
                        for kind in ("precondition", "guard")
                        for key, val in o[kind + "s"].items()
                    )
                    if any(
                        actual != "unknown"
                        and (
                            (actual == v)
                            if kind == "guard"
                            else (v != "*" and actual != v)
                        )
                        for kind, key, v in req
                        for actual in [lookup(r["terms"], key, v)]
                    ):
                        continue
                    for kind, key, v in req:
                        if (
                            v.split("=")[0] if key == "transmission_principle" else key
                        ) == k:
                            affected[
                                "fixture" if o["status"] == "test_only" else kind
                            ].append(o["id"])
                details.append(
                    dict(
                        mode="TEST ONLY",
                        phase=phase,
                        seed=r["seed_id"],
                        source=r["dataset"],
                        field=k,
                        **{key: " | ".join(ids) for key, ids in affected.items()},
                    )
                )
                for key, ids in affected.items():
                    counts[r["dataset"], k, key] += bool(ids)
                counts[r["dataset"], k, "unknown"] += 1
                counts[r["dataset"], k, "any_candidate"] += any(
                    affected[key] for key in ("precondition", "guard", "from_term")
                )
        for name in sorted({r["dataset"] for r in data}):
            for k in data[0]["fields"]:
                summary.append(
                    dict(
                        mode="TEST ONLY",
                        phase=phase,
                        source=name,
                        field=k,
                        **{
                            name2: counts[name, k, name2]
                            for name2 in (
                                "unknown",
                                "precondition",
                                "from_term",
                                "guard",
                                "any_candidate",
                                "fixture",
                            )
                        },
                    )
                )
    write_table(S / "unknown_impact.csv", summary)
    write_table(S / "unknown_details.csv", details)
    write_table(
        S / "unknown_by_source.csv",
        [
            dict(
                source=name,
                seeds=sum(r["dataset"] == name for r in data),
                **{
                    k: sum(
                        r["fields"][k]["term"] == "unknown"
                        for r in data
                        if r["dataset"] == name
                    )
                    for k in data[0]["fields"]
                },
                unknown=sum(
                    x["unknown"]
                    for x in summary
                    if x["phase"] == "after" and x["source"] == name
                ),
            )
            for name in sorted({r["dataset"] for r in data})
        ],
    )
