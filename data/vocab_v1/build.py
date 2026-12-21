"""Build vocabulary and directed swap tables. Does not generate survey items."""

from pathlib import Path
import json, csv, re, io, zipfile, itertools
from collections import Counter, defaultdict
from fractions import Fraction
import yaml, openpyxl
from peers import conditions, add_peers
from catalog import domains, other_requests, rules

OUT = Path(__file__).resolve().parent
ROOT = OUT.parents[1]


def raw(path):
    return (ROOT / path).read_text(encoding="utf-8-sig")


def load(path):
    return json.loads(raw(path))


def rows(path):
    return [json.loads(r) for r in raw(path).splitlines()]


def save(file, value):
    (OUT / file).write_text(json.dumps(value, ensure_ascii=False, indent=2) + "\n")


def table(file, fields, data):
    with (OUT / file).open("w", newline="", encoding="utf-8") as f:
        w = csv.DictWriter(f, fieldnames=fields)
        w.writeheader()
        w.writerows(data)


def slug(name):
    return name.lower().replace(" ", "_")


def split(s):
    return [] if s == "-" else s.split()


def records(s):
    return [l.split("|") for l in s.strip().splitlines()]


SEED = "data/seeds_v2/normalized.jsonl"
DEV = "overnight/dev_seeds.jsonl"
KNOW = "data/processed/expanded_pilot/knowledge/domain_knowledge.md"
VOC = "data/operators/vocab.yaml"
Q = "data/sources/survey_questions.csv"
ZIP = "data/sources/surveys.zip"
CORE = "data/operators/review/core_tonight.xlsx"
OPS = "data/operators/operators_v0.1_pilot.json"
MAN = "data/operators/review/core_tonight.manifest.json"
seeds = {r["seed_id"]: r for r in rows(SEED)}
dev = {r["seed_id"]: r for r in rows(DEV) if r.get("built_for_row")}
knowledge = raw(KNOW).splitlines()
roles = yaml.safe_load(raw(VOC))["roles"]
questions = {r["Num"]: r for r in csv.DictReader(io.StringIO(raw(Q)))}
ops = {o["id"]: o for o in load(OPS)}
registry = load(MAN)["rows"]
core = {
    r[0]: r for r in openpyxl.load_workbook(ROOT / CORE, read_only=True)["Review"].values if r[0] in rules
}
NAMES = list(domains)


def origin(code):
    if code.startswith("+"):
        return dict(file="added", record="added", reason=code[1:])
    k, key = code.split(":", 1)
    if k == "h":
        path = "data/sources/he2024.txt"
        assert any(w in raw(path).splitlines()[int(key) - 1] for w in ("roommates", "neighbors"))
        return dict(file=path, record="line " + key)
    if k == "k":
        line = knowledge[int(key) - 1]
        assert line.startswith("- **")
        return dict(
            file=KNOW, record="line " + key, term=line.split("**")[1], status="unvalidated candidate"
        )
    if k == "q":
        field, value = key.split(":")
        n = next(i for i, q in questions.items() if q[field] == value)
        return dict(file=Q, record=n, field=field)
    path, source = {"o": (DEV, dev), "b": (SEED, seeds), "v": (VOC, roles), "r": (CORE, core)}[k]
    assert key in source, key
    return dict(file=path, record=("roles." if k == "v" else "Review!" if k == "r" else "") + key)


def domain_data(index, name):
    a, i, p = domains[name]
    info = [
        dict(
            id=k,
            name=n,
            example_record=e,
            sensitivity=s,
            sensitivity_reason=r,
            special_category=t,
            provenance=origin(z),
        )
        for k, n, e, s, t, r, z in records(i)
    ]
    purposes = [
        dict(id=k, phrase=n, category=t, needs=split(need), provenance=origin(z))
        for k, n, t, need, z in records(p)
    ]
    actors = []
    send = {}
    receive = {}
    subject = None
    for k, n, rel, inst, duty, need, hold, z in records(a):
        if rel == "self":
            subject = k
        uses = split(need)
        requests = sorted(set(uses + other_requests[name].get(k, "").split()))
        if requests:
            receive[k] = requests
        if hold != "-":
            send[k] = [x["id"] for x in info] if hold == "*" else split(hold)
        actors.append(
            dict(
                id=k,
                name=n.lstrip("@"),
                kind="organization" if n.startswith("@") else "person",
                relation_to_subject=rel,
                institution=inst if inst != "-" else "none",
                confidentiality_duty=duty,
                needs_to_know=sorted(uses),
                can_send=k in send,
                can_receive=k in receive,
                provenance=origin(z),
            )
        )
    families = add_peers(name, actors, receive)
    condition, require = conditions(name, origin, families)
    return dict(
        domain=name,
        actors=actors,
        information_types=info,
        purposes=purposes,
        conditions=condition,
        coherence_rules=dict(
            subject=subject,
            sender_information_types=send,
            recipient_purposes=receive,
            purpose_information_types={p["id"]: list(p["needs"]) for p in purposes},
            condition_requires=require,
            forbidden=[dict(equal=["sender", "recipient"])],
            missing_edge="forbidden",
            needs_mode="one_of",
        ),
    )


attributes = {
    "recipient": ["relation_to_subject", "institution", "confidentiality_duty", "needs_to_know"],
    "purpose": ["category"],
    "condition": ["type", "form", "timing", "duration", "extent"],
    "information_type": ["sensitivity", "special_category"],
}
slots = {
    "recipient": "actors",
    "purpose": "purposes",
    "condition": "conditions",
    "information_type": "information_types",
}


def diffs(slot, a, b):
    return [k for k in attributes[slot] if a[k] != b[k]]


def indices(data):
    return {
        s: {r["id"]: r for r in data[sec] if s != "recipient" or r["can_receive"]}
        for s, sec in slots.items()
    }


def valid(r, env):
    return (
        env["sender"] != env["recipient"]
        and env["information_type"] in r["sender_information_types"].get(env["sender"], [])
        and env["purpose"] in r["recipient_purposes"].get(env["recipient"], [])
        and env["information_type"] in r["purpose_information_types"][env["purpose"]]
        and all(env[k] in v for k, v in r["condition_requires"].get(env["condition"], {}).items())
    )


def feasible(data):
    # Count compatible choices only. No original, assignment or vignette is stored.
    r = data["coherence_rules"]
    ix = indices(data)
    edges = set()
    stats = Counter()
    strong = {slot: set() for slot in ("recipient", "condition")}
    pairs = Counter()
    # Cache local alternatives by the other slots that can constrain them.
    cache = {}

    def alternatives(slot, env):
        if slot == "condition":
            key = (slot, env["sender"], env["recipient"], env["purpose"], env["information_type"])
        else:
            group = ix["condition"][env["condition"]].get("wording_group", env["condition"])
            key = (slot, env["sender"], env["recipient"], env["purpose"], env["information_type"], group)
        if key not in cache:
            cache[key] = [y for y in ix[slot] if valid(r, {**env, slot: y})]
        return cache[key]

    changed = {
        slot: {(x, y): bool(diffs(slot, a, b)) for x, a in vals.items() for y, b in vals.items()}
        for slot, vals in ix.items()
    }
    for sender, held in r["sender_information_types"].items():
        for rec, uses in r["recipient_purposes"].items():
            if rec == sender:
                continue
            for use in uses:
                for info in set(held) & set(r["purpose_information_types"][use]):
                    supported = set()
                    jointly_supported = False
                    for condition in ix["condition"]:
                        env = dict(
                            sender=sender,
                            recipient=rec,
                            purpose=use,
                            information_type=info,
                            condition=condition,
                        )
                        if not valid(r, env):
                            continue
                        good = set()
                        robust = set()
                        for slot, values in ix.items():
                            x = env[slot]
                            kinds = Counter()
                            for y in alternatives(slot, env):
                                if y != x:
                                    edges.add((slot, x, y))
                                    kinds[changed[slot][x, y]] += 1
                            if len(kinds) == 2:
                                good.add(slot)
                                if slot in strong and kinds[False] >= 2 and sender != r["subject"]:
                                    strong[slot].add(x)
                                    robust.add(slot)
                        if len(robust) == 2:
                            jointly_supported = True
                        if len(good) >= 2:
                            stats["with_conditions"] += 1
                            if sender != r["subject"]:
                                supported.update(itertools.combinations(sorted(good), 2))
                    stats["joint"] += jointly_supported
                    if supported:
                        stats["distinct"] += 1
                        pairs.update("+".join(t) for t in supported)
    stats["strong"] = {k: sorted(v) for k, v in strong.items()}
    return edges, stats, pairs


def source_rules():
    sources = {}
    ledger = {}
    for ref, (idx, slot, x, y, scope) in rules.items():
        row = core[ref]
        opid = registry[ref]["operators"][0]
        op = ops.get(opid)
        direction = row[2].replace(" ", "_")
        if op:
            assert op["direction"] == direction
            quote = op["quote"]
            source = op["source_id"]
        elif ref == "R02":
            quote = ops["ferpa_99_30-remove-consent"]["quote"]
            source = "ferpa_99_30"
        else:
            source = {"R14": "hipaa_164_510", "R07": "apthorpe2018"}[ref]
            quote = row[8]
        path = (
            "data/sources/"
            + ("extracted/" if source.startswith(("hipaa", "ferpa", "ada")) else "")
            + source
            + ".txt"
        )
        text = raw(path)
        found = re.search(r"\s+".join(re.escape(t) for t in quote.split()), text)
        assert found, ref
        exact = found.group()
        assert exact in text
        name = NAMES[idx]
        key = (name, slot, x, y)
        sources[key] = (direction, ref, exact)
        ledger[ref] = dict(
            domain=name,
            slot=slot,
            from_id=x,
            to_id=y,
            prediction=direction,
            source_file=path,
            start_line=1 + text.count("\n", 0, found.start()),
            quote=exact,
            registry=CORE,
            record="Review!" + ref,
            operator=opid,
            in_pilot=op is not None,
            requires={k: v.split() for k, v in scope.items()},
            guard=row[7],
            outside_scope="unknown",
            guard_confirmation_required=True,
        )
    return sources, ledger


def read_survey():
    votes = {}
    filemap = {}
    with zipfile.ZipFile(ROOT / ZIP) as z:
        for name in sorted(z.namelist()):
            if not re.fullmatch(r"survey_\d+\.csv", name):
                continue
            reader = csv.reader(io.StringIO(z.read(name).decode("utf-8-sig")))
            keys = next(reader)[2:]
            assert next(reader)[1] == "ResponseID"
            counts = [Counter() for i in keys]
            for row in reader:
                assert len(row) == len(keys) + 2
                for c, v in zip(counts, row[2:]):
                    if v:
                        assert v in ("1", "2", "3", "4", "5")
                        c[v] += 1
            for key, c in zip(keys, counts):
                n = key.removeprefix("X")
                assert n not in votes
                votes[n] = c
                filemap[n] = name
    assert votes.keys() == questions.keys()
    stats = {k: sum(c[k] * 2 > sum(c.values()) for c in votes.values()) for k in "12"}
    stats.update(
        ties=sum(c["1"] == c["2"] for c in votes.values()),
        dms=sum(sum(c[k] for k in "345") * 2 > sum(c.values()) for c in votes.values()),
        total=sum(sum(c.values()) for c in votes.values()),
    )
    counts = []
    for qid, q in questions.items():
        c = votes[qid]
        counts.append(
            dict(
                question=qid,
                archive_member=filemap[qid],
                **{k: q[k] for k in ["Sender", "Recipient", "Subject", "Attribute", "TP"]},
                **{"code_" + k: c[k] for k in "12345"},
                n=sum(c.values()),
                yes_share=round(c["1"] / sum(c.values()), 7),
            )
        )
    return votes, stats, counts


def survey_edges(d, edges, votes):
    # One matching tuple context per comparison. No pooling over senders or attributes.
    ix = indices(d)
    r = d["coherence_rules"]
    role = {"department_chair": "chair", "parents": "parent", "graduate_schools": "admissions"}
    tps = {"1": "private", "3": "request", "4": "knowledge"}
    buckets = defaultdict(list)
    for n, q in questions.items():
        if q["TP"] not in tps or sum(votes[n].values()) < 25:
            continue
        ctx = dict(
            sender=q["Sender"],
            recipient=role.get(q["Recipient"], q["Recipient"]),
            information_type=q["Attribute"],
            condition=tps[q["TP"]],
        )
        for slot in ("condition", "recipient", "information_type"):
            buckets[slot, tuple((k, v) for k, v in ctx.items() if k != slot)].append((n, ctx[slot]))
    evidence = defaultdict(list)
    for (slot, other), items in buckets.items():
        for (i, x), (j, y) in itertools.permutations(items, 2):
            key = (slot, x, y)
            if key not in edges or not diffs(slot, ix[slot][x], ix[slot][y]):
                continue
            p, q = [Fraction(votes[n]["1"], sum(votes[n].values())) for n in (i, j)]
            if abs(p - q) < Fraction(1, 5):
                continue
            uses = [
                u
                for u in ix["purpose"]
                if all(valid(r, {**dict(other), slot: v, "purpose": u}) for v in (x, y))
            ]
            if not uses:
                continue
            evidence[key].append(
                dict(
                    from_question=i,
                    to_question=j,
                    change_pp=round(float(q - p) * 100, 5),
                    common_purposes=uses,
                    **dict(other),
                )
            )
    return evidence


def swap_table(d, edges, sources, ledger, votes):
    name = d["domain"]
    ix = indices(d)
    rows = []
    links = {}
    survey = survey_edges(d, edges, votes) if name == "Education" else {}
    for key in sorted(edges):
        slot, x, y = key
        changed = diffs(slot, ix[slot][x], ix[slot][y])
        # Only wording variants, never different actors, can reuse a condition comparison.
        canonical = (slot, ix[slot][x].get("wording_group", x), ix[slot][y].get("wording_group", y))
        prediction, src, quote = "unknown", "none", ""
        if not changed:
            prediction, src = "no_change", "theory_same_attributes"
        elif (name, *canonical) in sources:
            prediction, src, quote = sources[name, *canonical]
            rule = ledger[src]
            # Make sure the directional rule can actually be used with its typed restrictions.
            g = rule["requires"]
            r = d["coherence_rules"]
            keys = [k for k in ("sender", *ix) if k != slot]
            ranges = [g.get(k, r["sender_information_types"] if k == "sender" else ix[k]) for k in keys]
            assert any(
                all(valid(r, {**dict(zip(keys, vals)), slot: z}) for z in (x, y))
                for vals in itertools.product(*ranges)
            ), src
        elif canonical in survey:
            comparisons = survey[canonical]
            signs = {v["change_pp"] > 0 for v in comparisons}
            if len(signs) == 1:
                prediction = "more_appropriate" if True in signs else "less_appropriate"
                src = "|".join(f"Q{v['from_question']}>Q{v['to_question']}" for v in comparisons)
                # The raw numbers support the inference. Both question strings are recorded as exact quotations.
                quote = "\n".join(
                    questions[n]["QText"]
                    for v in comparisons
                    for n in (v["from_question"], v["to_question"])
                )
            links["/".join(key)] = dict(comparisons=comparisons, consistent=len(signs) == 1)
        rows.append(
            dict(
                domain=name,
                slot=slot,
                from_id=x,
                to_id=y,
                swap_kind="different_attributes" if changed else "same_attributes",
                attributes_changed="|".join(changed),
                prediction=prediction,
                prediction_source=src,
                prediction_quote=quote,
            )
        )
    return rows, links


def validate(d):
    ruleset = d["coherence_rules"]
    ix = indices(d)
    actors = {v["id"]: v for v in d["actors"]}
    assert actors[ruleset["subject"]]["relation_to_subject"] == "self"
    assert set(ruleset["sender_information_types"]) == {a for a, r in actors.items() if r["can_send"]}
    assert set(ruleset["recipient_purposes"]) == set(ix["recipient"])
    assert set(ruleset["purpose_information_types"]) == set(ix["purpose"])
    for section, field in zip(slots.values(), ("name", "phrase", "sentence", "name")):
        seen = set()
        ids = set()
        for item in d[section]:
            assert item["id"] not in ids and re.fullmatch(r"[a-zA-Z][\w-]*", item["id"])
            ids.add(item["id"])
            key = " ".join(item[field].casefold().split())
            assert key and key not in seen and item["provenance"].get("record")
            seen.add(key)
            assert not re.search(
                r"\b(school official|covered entity|third party|legitimate educational interest)\b", key
            )
    for k, a in actors.items():
        assert isinstance(a["can_send"], bool) and isinstance(a["can_receive"], bool)
        assert a["kind"] in ("person", "organization") and a["relation_to_subject"] and a["institution"]
        assert a["confidentiality_duty"] in ("none", "professional", "contractual", "legal")
        assert set(a["needs_to_know"]) <= set(ruleset["recipient_purposes"].get(k, []))
    for v in ruleset["recipient_purposes"].values():
        assert v and set(v) <= ix["purpose"].keys()
    for v in ruleset["sender_information_types"].values():
        assert v and set(v) <= ix["information_type"].keys()
    for p in d["purposes"]:
        assert p["needs"] and set(p["needs"]) <= ix["information_type"].keys()
        assert p["needs"] == ruleset["purpose_information_types"][p["id"]]
        assert p["category"] in (
            "service to the subject",
            "treatment",
            "safety",
            "education",
            "employment",
            "marketing",
            "sale",
            "research",
            "curiosity",
            "gossip",
        )
    for v in d["information_types"]:
        assert v["sensitivity"] in ("low", "medium", "high") and v["sensitivity_reason"]
        assert v["special_category"] in (
            "health",
            "financial",
            "education record",
            "location",
            "relationship",
            "other",
        )
        assert len(v["example_record"].splitlines()) == 1
    for v in d["conditions"]:
        assert v["type"] in (
            "consent given",
            "consent absent",
            "knowledge",
            "request",
            "emergency",
            "confidentiality",
            "legal requirement",
            "none stated",
        )
        assert {"form", "timing", "duration", "extent"} <= v.keys()
    for key, r in ruleset["condition_requires"].items():
        assert key in ix["condition"]
        for k, g in r.items():
            assert set(g) <= (set(actors) if k == "sender" else set(ix[k]))


def md_table(fields, values):
    return (
        "\n".join(
            [
                "|" + "|".join(fields) + "|",
                "|" + "---|" * len(fields),
                *["|" + "|".join(map(str, row)) + "|" for row in values],
            ]
        )
        + "\n"
    )


def coverage_counts(sw):
    counts = {}
    for slot in slots:
        group = [v for v in sw if v["slot"] == slot]
        same = Counter(v["from_id"] for v in group if v["swap_kind"] == "same_attributes")
        different = {v["from_id"] for v in group if v["swap_kind"] == "different_attributes"}
        counts[slot] = dict(
            both=len(same.keys() & different),
            same=sum(same.values()),
            different=len(group) - sum(same.values()),
            two_peers=sum(same[k] >= 2 for k in different),
        )
    return counts


def comparison(results):
    old = load("data/vocab_v1/stage1_baseline.json")
    starts = []
    same = []
    joint = []
    for d, sw, metrics, _ in results:
        name = d["domain"]
        before = old[name]["starts"]
        after = coverage_counts(sw)

        def change(slot, field):
            return f"{before[slot][field]} to {after[slot][field]}"

        starts.append(
            [
                name,
                change("recipient", "both"),
                change("condition", "both"),
                len(metrics["strong"]["recipient"]),
                len(metrics["strong"]["condition"]),
            ]
        )
        same.append([name, *[change(slot, "same") for slot in slots]])
        joint.append([name, old[name]["eligible"], metrics["distinct"], metrics["joint"]])
    return [
        "## Stage 1 to 1b",
        "",
        "The first two columns of counts compare starting values with both swap kinds. The last two count starts where one context with a separate sender supports two same-attribute peers and a different alternative. We hold the other slots fixed.",
        "",
        md_table(
            [
                "Domain",
                "Recipients",
                "Conditions",
                "Recipients with two peers",
                "Conditions with two peers",
            ],
            starts,
        ),
        "Same-attribute swaps below are directed. The earlier build ignored institution for recipients and used only the type for conditions. The new counts use the stricter definitions.",
        "",
        md_table(["Domain", "Recipient", "Purpose", "Condition", "Information type"], same),
        "We count distinct choices after collapsing condition wordings and excluding self-senders. The last column requires the recipient and condition to each have two peers and a different alternative in the same context. We did not choose or save any originals.",
        "",
        md_table(
            ["Domain", "Eligible in stage 1", "Eligible in 1b", "Joint recipient and condition coverage"],
            joint,
        ),
        "New recipient positions are marked added_peer. Their provenance record identifies the role they share duties with. We only add them as recipients. Each condition family has three wordings. The wording_group value identifies the base sentence. Specialized conditions have explicit restrictions, including payroll tickets, travel bookings, private album links and automatic device alerts.",
        "",
    ]


def report(results, ledger, stats, counts, support):
    lines = [
        "# Typed CI vocabulary, stage 1b",
        "",
        "Version 1b adds recipient peers and replaces the generic conditions with domain wording. The comparison uses the counts saved from the stage 1 tables. This is a vocabulary for validation.",
        "",
        "All six domains meet the structural target. We can choose 25 distinct bases in each domain. Four swaps per base would give 600 variations and 750 scenarios in total. We built no originals or variations. We made no model calls and spent $0.",
        "",
        "Only the five human survey ratings per scenario will define its label. None of these predictions is a label. We built the compatibility rules before computing any predictions. Human validation of the wording and compatibility rules is still needed.",
        "",
        *comparison(results),
        "## Support and size",
        "",
        "We kept the six proposed domains. Benchmark counts use the original domain tags. Retail includes Other services. Smart home includes Technology services. We did not count social media or unrelated industries. The development column counts only operator-built records. We mapped collaborative cloud files to Workplace and family album files to Personal relationships. The study column counts 2016 questions separately. The source rows are the 16 registered changes.",
        "",
    ]
    groups = [
        ["Healthcare"],
        ["Education"],
        ["Workplace"],
        ["Retail", "Other services"],
        ["Personal relationships"],
        ["Technology services", "Smart home"],
    ]
    notes = [
        "Clinic and hospital records support medication and care tasks.",
        "Course work and registrar records support several academic tasks.",
        "Medical limits, pay and project records support distinct work roles.",
        "Purchases, travel and food orders support operational requests.",
        "Family events, finances and personal confidences support different relationships.",
        "Home sensors and chatbot excerpts support device and account tasks.",
    ]
    size = []
    provenance = []
    coverage = []
    freq = []
    allp = Counter()
    for idx, (d, sw, stats_d, pairs) in enumerate(results):
        name = d["domain"]
        refs = [k for k, v in ledger.items() if v["domain"] == name]
        bench = sum(s["domain"] in groups[idx] for s in seeds.values())
        built = sum(
            s["domain"] in groups[idx]
            or (s["built_for_row"] in (["R08"] if idx == 2 else ["R09", "R10"] if idx == 4 else []))
            for s in dev.values()
        )
        size.append(
            [
                name,
                bench,
                built,
                len(refs),
                len(questions) if idx == 1 else 0,
                *[len(d[s]) for s in ("actors", "information_types", "purposes", "conditions")],
            ]
        )
        lines.append(
            f"- **{name}**. {notes[idx]} "
            + ("Rows " + ", ".join(refs) + "." if refs else "No registered prediction row applies.")
        )
        totals = Counter(x["provenance"]["file"] for sec in slots.values() for x in d[sec])
        provenance.append((name, totals))
        allp.update(totals)
        coverage.append([name, stats_d["distinct"]])
        for slot in slots:
            entries = [x for x in sw if x["slot"] == slot]
            c = Counter(x["prediction"] for x in entries)
            kinds = Counter(x["swap_kind"] for x in entries)
            freq.append(
                [
                    name,
                    slot,
                    len(entries),
                    kinds["same_attributes"],
                    kinds["different_attributes"],
                    c["more_appropriate"],
                    c["less_appropriate"],
                    c["no_change"],
                    c["unknown"],
                ]
            )
            starts = defaultdict(set)
            for x in entries:
                starts[x["from_id"]].add(x["swap_kind"])
            v = sum(len(t) == 2 for t in starts.values())
            n = len(indices(d)[slot])
            coverage[-1].append(f"{v}/{n}")
    lines += [
        "",
        md_table(
            [
                "Domain",
                "Benchmark",
                "Development",
                "R rows",
                "2016",
                "Actors",
                "Information",
                "Purposes",
                "Conditions",
            ],
            size,
        ),
        "## Provenance",
        "",
        "Each value has one primary record or an addition reason. Counts describe where the concept came from. The text, fictional examples, named institutions, duties, sensitivity judgments and compatibility lists are proposed adaptations. They still need review. The extracted knowledge file is an unverified candidate list. Role names and conditions drawn from it carry a flag. A source row reference points to the Review worksheet. Shares use all four sections together.",
        "",
    ]
    keys = [SEED, KNOW, VOC, CORE, Q, DEV, "data/sources/he2024.txt", "added", "added_peer"]
    humans = sorted(set(allp) - set(keys))
    keys += humans
    lines += [
        md_table(
            [
                "Domain",
                "Total",
                "Seeds",
                "Knowledge",
                "Role YAML",
                "R rows",
                "2016",
                "Development",
                "He 2024",
                "Added",
                "Added peers",
                *humans,
            ],
            [
                [n, sum(c.values()), *[f"{100*c[key]/sum(c.values()):.1f}%" for key in keys]]
                for n, c in provenance + [("All", allp)]
            ],
        ),
        "## Reading the 2016 data",
        "",
        f"We matched all {len(counts):,} question numbers to X columns in 16 CSV files in surveys.zip. We skipped each question-text row, response identifiers and empty cells. We counted {stats['total']:,} coded responses. Counts range from {min(v['n'] for v in counts)} to {max(v['n'] for v in counts)} per question. We included partial submissions where an answer was present.",
        "",
        f"We infer 1 means Yes and 2 means No. Strict majorities give {stats['1']} Yes and {stats['2']} No, close to 315 and 645 in Table 1 of shvartzshnaider2016.txt. The {stats['ties']} ties and {stats['dms']} majorities for codes 3 to 5 combined agree with Tables 1 and 4. The paper reports 28 to 32 respondents per question. We cannot reconstruct its exact filtering. We use the available answers and disclose this difference.",
        "",
        "The paper lists three reasons a question may make no sense. We provisionally read 3 as an unlikely sender, 4 as a recipient who already knows and 5 as ambiguity. The ordering is less certain. Q755 has 14 code 3 answers for classmates holding a transcript. Q722 has 21 code 4 answers for parents receiving their child’s name. We have no independent check for 5. We include all three codes in the denominator. See survey_counts.csv.",
        "",
        "For the survey crosswalk we use the registrar, adviser, professor, classmates, teaching assistant, librarian and IT roles. We map parents to parent, department_chair to chair and graduate_schools to admissions. Information IDs match the Attribute column. These role mappings are approximations. The survey does not rate the new wording.",
        "",
        "We use the question text for the transmission principle. We map 1 to confidentiality, 3 to a recipient request and 4 to notice. These are question fields, separate from answer codes. We omit poor performance and asking permission. Asking does not establish permission. The survey did not specify purpose. We require a common plausible purpose but do not infer a purpose effect.",
        "",
        f"We compare questions differing in exactly one field. Both need 25 answers and a difference of at least 20 percentage points using unrounded Yes shares. {len(support)} directed edges have qualifying comparisons after the attribute and compatibility checks. {sum(not v['consistent'] for v in support.values())} have conflicting signs and remain unknown. The survey evidence file lists every qualifying context. A question pair in the CSV runs from the first ID to the second. Its quote contains the exact two question texts. Counts provide the evidence.",
        "",
        "## Scope and exclusions",
        "",
        "A swap row means there is at least one shared context. It does not fit every context. Use the prediction only where the restrictions in prediction_rules.json or survey_evidence.json match. Otherwise use unknown. Check the source exceptions as well as the typed fields. Rows R02, R07 and R14 come from the source workbook outside the prior pilot list. They are hypotheses. R07 compares advertising with an unstated baseline in the study. Its service comparison is indirect. R16 requires an unconditional baseline. A missing restriction alone is insufficient. He 2024 supplied household role candidates. The registered closeness comparisons use Alhelali.",
        "",
        "We removed school official because the task depends on who teaches, advises or maintains records. We replaced covered entity with concrete clinics and hospitals. Third party and organization do not identify a relationship. Legitimate educational interest describes a restriction rather than a job. We dropped unknown values, bare first names, device owners represented as hardware and duplicate role spellings.",
        "",
        "## Structural coverage",
        "",
        "Each base needs two distinct slots. Each slot needs both a same-attribute and a different-attribute destination. We hold every other field fixed. The base count excludes self-senders and collapses conditions. It counts distinct sender, recipient, purpose and information choices. The fractions show how many starting values have both kinds somewhere in the swap table. They do not establish joint compatibility by themselves. See feasibility.json for counts by slot pair.",
        "",
        md_table(
            ["Domain", "Eligible bases", "Recipient", "Purpose", "Condition", "Information"], coverage
        ),
        "Retail has no registered directional prediction. Information swaps outside Education have no directional evidence. These evidence gaps do not exclude values.",
        "",
        "A small number of starting values can concentrate the sample. During validation we should check whether the available roles and tasks are varied enough. The structural counts do not guarantee that people will find every combination realistic.",
        "",
        "The sender and recipient maps are allowlists. A missing edge is forbidden. The actor marked self is the subject. Purpose needs list alternative record types that can supply the required fact. Recipient purposes also include plausible requests outside a work duty. Conditions with restrictions require every listed field to match. We never infer permission from coherence.",
        "",
        "## Directed swaps",
        "",
        "Same-attribute predictions are theory only. For recipients we compare relationship, institution, confidentiality duty and purpose needs. For conditions we compare type, form, timing, duration and extent. Each wording group has the same restrictions. Source IDs for condition changes apply to equivalent wording in the same group. We do not transfer role-specific predictions to new actors. Each different-attribute row lists the changed keys. Counts include both directions. We do not automatically reverse a source rule.",
        "",
        md_table(
            ["Domain", "Slot", "Total", "Same", "Different", "More", "Less", "No change", "Unknown"], freq
        ),
        "## Rebuild",
        "",
        "Run `python -B data/vocab_v1/build.py` from the repository. For later human lists use `python -B data/vocab_v1/merge_human.py`. See HUMAN.md. We use local files only.",
    ]
    lines += ["", "## Input references", ""]
    for path in [
        SEED,
        KNOW,
        VOC,
        OPS,
        CORE,
        MAN,
        DEV,
        Q,
        ZIP,
        "data/sources/shvartzshnaider2016.txt",
        "data/sources/he2024.txt",
    ]:
        lines.append("- `" + path + "`")
    lines += [
        "",
        "The source ledger gives the extracted file and line for each quoted passage. Each survey record uses its Num value. No human lists were available at the first build.",
    ]
    return "\n".join(lines) + "\n"


def build(merge=None):
    if not __debug__:
        raise RuntimeError("Run with Python checks enabled.")
    src, ledger = source_rules()
    votes, stats, counts = read_survey()
    results = []
    support = {}
    feasibility = {}
    used = set()
    for i, name in enumerate(domains):
        data = domain_data(i, name)
        if merge:
            merge(data)
        validate(data)
        groups = defaultdict(list)
        for c in data["conditions"]:
            if "wording_group" in c:
                groups[c["wording_group"]].append(c)
        constraints = data["coherence_rules"]["condition_requires"]
        for base, variants in groups.items():
            assert len(variants) >= 3 and variants[0]["id"] == base
            assert all(
                not diffs("condition", variants[0], c)
                and constraints.get(c["id"]) == constraints.get(base)
                for c in variants
            )
        edges, metrics, pairs = feasible(data)
        assert len(metrics["strong"]["recipient"]) >= 10 and len(metrics["strong"]["condition"]) >= 5
        assert metrics["joint"] >= 25
        for rule in ledger.values():
            if rule["domain"] == name and rule["slot"] == "condition":
                rule["from_variants"] = [v["id"] for v in groups[rule["from_id"]]]
                rule["to_variants"] = [v["id"] for v in groups[rule["to_id"]]]
        assert metrics["distinct"] >= 25
        sw, links = swap_table(data, edges, src, ledger, votes)
        used.update(x["prediction_source"] for x in sw)
        support.update(links)
        feasibility[name] = dict(
            nonself_bases_collapsing_conditions=metrics["distinct"],
            by_slot_pair=dict(sorted(pairs.items())),
            starts=coverage_counts(sw),
            two_peers_in_one_context=metrics["strong"],
            joint_recipient_condition_bases=metrics["joint"],
        )
        results.append((data, sw, metrics, pairs))
    assert set(ledger) <= used
    text = report(results, ledger, stats, counts, support)
    for data, sw, _, _ in results:
        name = slug(data["domain"])
        (OUT / (name + ".yaml")).write_text(
            yaml.safe_dump(data, sort_keys=False, allow_unicode=True, width=110)
        )
        table(name + "_swaps.csv", list(sw[0]), sw)
    save("feasibility.json", feasibility)
    save("prediction_rules.json", ledger)
    save("survey_evidence.json", dict(sorted(support.items())))
    table("survey_counts.csv", list(counts[0]), counts)
    (OUT / "REPORT.md").write_text(text)
    print("Domains", len(results), "directed swaps", sum(len(x[1]) for x in results))


if __name__ == "__main__":
    build()
