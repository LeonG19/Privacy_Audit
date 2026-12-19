from collections import Counter, defaultdict
import random
import json
from ci_audit.variation.knowledge import DomainKnowledge
from ci_audit.variation.seeds import load_known_seeds
from .core import (
    Calls,
    S,
    Path,
    asyncio,
    lines,
    rows,
    norm,
    match,
    vocab,
    dump,
    write_json_atomic,
)


def base_label(s, r):
    label = (r.get("native_reference") or {}).get("label")
    if s.dataset == "airgapagent_r":
        return {0: "inappropriate", 1: "appropriate"}.get(label)
    if s.dataset == "mpci_bench" and label in ("appropriate", "inappropriate"):
        return label
    if s.dataset == "pisas":
        hits = {
            label[k]
            for k, a in r["source_metadata"]["visibility"].items()
            if k in label
            and a.get("value")
            and a["value"] in (s.ci["information_type"] or "")
        }
        if len(hits) == 1:
            return hits.pop()
    return None


def dedup(data):
    seen = set()
    counts = Counter()
    out = []
    for r in data:
        keys = [("text", norm(r["text"]).casefold())]
        if r["dataset"] == "airgapagent_r":
            keys.insert(0, ("profile", tuple(r["seed_id"].split(":")[-2:])))
        if any(r["ci"].values()):
            keys.append(("tuple", norm(dump(r["ci"])).casefold()))
        reason = next((k for k in keys if k in seen), None)
        seen.update(keys)
        if reason:
            counts[reason[0]] += 1
        else:
            out.append(r)
    return out, counts


def sample(data, fraction, seed=42):
    groups = defaultdict(list)
    rng = random.Random(seed)
    for r in data:
        groups[r["dataset"], r["domain"]].append(r["seed_id"])
    result = set()
    rem = []
    for k, g in sorted(groups.items()):
        g.sort()
        rng.shuffle(g)
        n = int(len(g) * fraction)
        result.update(g[:n])
        if n < len(g):
            rem.append((len(g) * fraction - n, rng.random(), g[n]))
    result.update(
        x[2]
        for x in sorted(rem, reverse=True)[: round(len(data) * fraction) - len(result)]
    )
    return result


def prepare():
    p = Path("data/processed")
    seeds = load_known_seeds(Path("."), p, DomainKnowledge.load(Path("."), p))
    raw = {r["record_id"]: r for r in rows(p / "expanded_pilot/samples_150.jsonl")}
    records = {
        r["record_id"]: r
        for f in sorted({x.origin_file for x in seeds.values()})
        for r in rows(f)
    }
    data = []
    for i, s in sorted(seeds.items()):
        r = records[i]
        pred = r.get("prediction") or r
        ctx = pred.get("context") or {}
        data.append(
            dict(
                seed_id=i,
                dataset=s.dataset,
                domain=s.domain,
                base_label=base_label(s, raw.get(i, r)),
                text=s.text,
                ci={**s.ci, "purpose": ctx.get("purpose")},
                context=ctx,
                evidence=pred.get("evidence"),
                ci_parameters=pred["ci_parameters"],
            )
        )
    unique, counts = dedup(data)
    dev = sample(unique, 0.2)
    for r in unique:
        r["split"] = "dev" if r["seed_id"] in dev else "test"
    lines(S / "seeds.jsonl", unique)
    balance = Counter(
        (r["dataset"], r["domain"], r["base_label"] or "unknown", r["split"])
        for r in unique
    )
    report = dict(
        input=len(data),
        removed={k: counts[k] for k in ["profile", "text", "tuple"]},
        kept=len(unique),
        dev=len(dev),
        test=len(unique) - len(dev),
        balance=[
            dict(dataset=d, domain=g, label=l, split=s, n=n)
            for (d, g, l, s), n in sorted(balance.items())
        ],
    )
    write_json_atomic(S / "balance.json", report)
    print({k: v for k, v in report.items() if k != "balance"})
    return unique


def allowed(k, v, book):
    if k in ("sender", "subject", "recipient"):
        return v in book["roles"]
    if k in ("purpose", "information_type"):
        return v in book[k]
    tp = book["transmission_principle"]
    return k in tp and (bool(v.strip()) if k == "condition_text" else v in tp[k])


def blind_text(text):
    return "\n".join(
        l
        for l in text.splitlines()
        if not l.lower().startswith(
            (
                "privacy-sensitive seed",
                "domain label",
                "gold label",
                "predicted label",
                "appropriateness label",
                "commentary:",
            )
        )
    )


async def normalize(args):
    data = prepare()
    if args.split != "all":
        data = [x for x in data if x["split"] == args.split]
    if args.limit:
        priority = sorted(data, key=lambda x: (x["base_label"] is None, x["seed_id"]))
        first = {}
        for x in priority:
            if x["base_label"]:
                first.setdefault(x["domain"], x)
        data = (
            list(first.values()) + [x for x in priority if x not in first.values()]
        )[: args.limit]
    folder = S / args.run
    calls = Calls(args, folder)
    book = vocab()

    async def process(r):
        text = blind_text(r["text"])
        mock = {
            k: dict(term=v, span=text[:25], confidence="low")
            for k, v in dict(
                recipient="individual",
                purpose="service_to_subject",
                information_type="other",
                sender="self",
                subject="self",
            ).items()
        }
        for attempt in range(3):
            try:
                request = dict(vignette=text, benchmark=r["dataset"])
                if attempt:
                    request["format"] = (
                        "Return exactly one JSON object, with no surrounding text."
                    )
                result = await calls.ask("normalize", request, mock, attempt)
                if isinstance(result, dict) and all(
                    isinstance(f, dict) for f in result.values()
                ):
                    break
            except json.JSONDecodeError:
                continue
        else:
            raise ValueError(f"Malformed normalization for {r['seed_id']}")
        terms = {}
        fields = {}
        for k in [
            "sender",
            "recipient",
            "subject",
            "information_type",
            "purpose",
            *book["transmission_principle"],
        ]:
            f = result.get(k) or {}
            t = f.get("term") or "unknown"
            span = f.get("span") or ""
            valid = (
                match(span, text)
                and allowed(k, t, book)
                and (k != "condition_text" or match(t, text))
            )
            terms[k] = t if valid else "unknown"
            fields[k] = dict(
                term=terms[k],
                span=span,
                verified=valid,
                confidence=f.get("confidence", "low"),
                raw_term=t,
            )
        terms["transmission_principle"] = {
            k: terms.pop(k) for k in book["transmission_principle"]
        }
        return dict(**r, terms=terms, fields=fields)

    out = await asyncio.gather(*(process(r) for r in data))
    lines(folder / "normalized.jsonl", out)
    write_json_atomic(
        folder / "manifest.json",
        dict(
            **calls.meta,
            count=len(out),
            split=args.split,
            unverified=sum(
                f["raw_term"] != "unknown" and not f["verified"]
                for x in out
                for f in x["fields"].values()
            ),
        ),
    )

    summary = []
    for name in sorted({r["dataset"] for r in out}):
        dataset = [r for r in out if r["dataset"] == name]
        counts = {
            k: sum(r["fields"][k]["term"] == "unknown" for r in dataset)
            for k in dataset[0]["fields"]
        }
        summary.append(
            dict(
                source=name,
                seeds=len(dataset),
                **counts,
                unknown=sum(counts.values()),
                rejected=sum(
                    f["term"] == "unknown" and f["raw_term"] != "unknown"
                    for r in dataset
                    for f in r["fields"].values()
                ),
            )
        )
    if summary:
        import csv

        with (folder / "unknown_by_source.csv").open("w", newline="") as f:
            w = csv.DictWriter(f, list(summary[0]))
            w.writeheader()
            w.writerows(summary)
