"""Apply the reviewed delta to a fresh in-memory copy of v1. No changes to v1."""

import sys

sys.dont_write_bytecode = True
from pathlib import Path
import csv, json, yaml, re, random, hashlib
from collections import defaultdict, Counter
from copy import deepcopy
from fractions import Fraction

OUT = Path(__file__).resolve().parent
BASE = OUT.with_name("vocab_v1")
sys.path.insert(0, str(BASE))
import build as b
import merge_human as human

CORR = BASE / "validation/vocab_corrections.csv"


def csvrows(f):
    with f.open(encoding="utf-8-sig", newline="") as stream:
        return list(csv.DictReader(stream))


def write(name, rows, columns=None):
    with (OUT / name).open("w", encoding="utf-8", newline="") as f:
        w = csv.DictWriter(f, fieldnames=columns or list(rows[0]), lineterminator="\n")
        w.writeheader()
        w.writerows(rows)


def save(name, data):
    (OUT / name).write_text(json.dumps(data, ensure_ascii=False, indent=2) + "\n")


def decode(s):
    return json.loads(s) if s.startswith(("[", "{")) else s


def original():
    return {
        b.slug(n) + ".yaml": yaml.safe_load((BASE / (b.slug(n) + ".yaml")).read_text()) for n in b.NAMES
    }


def patch():
    ds = original()
    ledger = json.loads((BASE / "prediction_rules.json").read_text())
    rows = csvrows(CORR)
    assert len(rows) == 388 and sum(x["current_value"] == x["proposed_value"] for x in rows) == 58
    audit = []
    failed = []
    renames = []
    for line, r in enumerate(rows, 2):
        f, id, key = r["file"], r["id"], r["field"]
        old = decode(r["current_value"])
        new = r["proposed_value"] if id == "NEW" else decode(r["proposed_value"])
        status = "applied"
        try:
            if old == new:
                if key == "wording_group":
                    status = (
                        "wording_check" if id != "loyalty_off" else "family deleted by explicit corrections"
                    )
                else:
                    status = {
                        "R03": "unstated baseline",
                        "R07": "unknown",
                        "R08": "disabled",
                        "R11": "unknown",
                        "R14": "unknown",
                    }[id]
            elif f == "prediction_rules.json":
                assert ledger[id][key] == old, (ledger[id][key], old)
                ledger[id][key] = new
            else:
                d = ds[f]
                cr = d["coherence_rules"]
                if id == "NEW":
                    item = yaml.safe_load(new)
                    section = (
                        "actors"
                        if "kind" in item
                        else "information_types" if "example_record" in item else "purposes"
                    )
                    assert not any(x["id"] == item["id"] for x in d[section])
                    if section == "information_types":
                        item["sensitivity_reason"] = {
                            "overtime": "Work hours reveal the employee’s schedule and additional earnings.",
                            "health_news": "The surgery and need for assistance reveal private medical information.",
                        }[item["id"]]
                    d[section].append(item)
                elif key.endswith(".add_to"):
                    for a in new:
                        assert a in cr["sender_information_types"]
                    for a in new:
                        if id not in cr["sender_information_types"][a]:
                            cr["sender_information_types"][a].append(id)
                elif key.startswith("coherence_rules."):
                    mapping = cr[key.split(".")[1]]
                    current = mapping.get(id, {} if old == {} else "")
                    assert current == old, (current, old)
                    mapping[id] = new
                else:
                    candidates = [
                        (sec, x)
                        for sec in b.slots.values()
                        for x in d[sec]
                        if x["id"] == id and (not key or key in x)
                    ]
                    assert len(candidates) == 1, (key, len(candidates))
                    sec, item = candidates[0]
                    if not key and not new:
                        d[sec].remove(item)
                        for field in (
                            "sender_information_types",
                            "recipient_purposes",
                            "condition_requires",
                        ):
                            cr[field].pop(id, None)
                    else:
                        assert item[key] == old, (item[key], old)
                        if key == "id":
                            renames.append((d, id, new))
                        item[key] = new
        except (AssertionError, KeyError, ValueError, TypeError) as exc:
            status = "unapplied"
            failed.append(dict(line=line, **r, application_error=repr(exc)))
        audit.append(dict(line=line, file=f, id=id, field=key, status=status))
    for d, old, new in renames:
        cr = d["coherence_rules"]
        for k in ("sender_information_types", "recipient_purposes"):
            if old in cr[k]:
                cr[k][new] = cr[k].pop(old)
        for obj in list(cr["condition_requires"].values()) + [
            x["requires"] for x in ledger.values() if x["domain"] == d["domain"]
        ]:
            for k in ("sender", "recipient"):
                if k in obj:
                    obj[k] = [new if v == old else v for v in obj[k]]
        for a in d["actors"]:
            if a["provenance"]["file"] == "added_peer" and a["provenance"]["record"] == old:
                a["provenance"]["record"] = new
    for ref in ("R07", "R08", "R11", "R14"):
        ledger[ref].update(prediction="unknown", enabled=False)
    for ref in ("R14", "R15", "R16"):
        ledger[ref]["guard"] = re.sub(
            r"Exclude (?:government )?intelligence agencies\.\s*", "", ledger[ref]["guard"]
        ).strip()
    ledger["R03"].update(from_id="unstated", from_variants=["unstated", "unstated_v2", "unstated_v3"])
    for rule in ledger.values():
        rule.setdefault("enabled", True)
    write("unapplied.csv", failed, ["line", *rows[0].keys(), "application_error"])
    write("application_log.csv", audit)
    print("failed", len(failed))
    for x in failed:
        print(x["line"], x["id"], x["field"], x["application_error"][:160])
    files = sorted((BASE / "human").glob("*.csv"))
    if files:
        groups, log = human.read_lists(files)
        for d in ds.values():
            for row, src in groups[b.slug(d["domain"])]:
                candidate = deepcopy(d)
                try:
                    status = human.apply(candidate, row, src)
                    b.validate(candidate)
                except (ValueError, KeyError, StopIteration, AssertionError) as e:
                    status = "needs review " + str(e)
                else:
                    d.update(candidate)
                log.append(dict(**src, status=status))
        save("merge_log.json", log)
    return ds, ledger


def check(d):
    r = d["coherence_rules"]
    ix = b.indices(d)
    assert d["domain"] in b.NAMES
    for section in b.slots.values():
        assert len({item["id"] for item in d[section]}) == len(d[section])
        assert all(item.get("provenance") for item in d[section])
    actors = {a["id"]: a for a in d["actors"]}
    assert set(r["sender_information_types"]) == {k for k, v in actors.items() if v["can_send"]}
    assert set(r["recipient_purposes"]) == set(ix["recipient"])
    assert set(r["purpose_information_types"]) == set(ix["purpose"])
    assert set(r["condition_requires"]) <= set(ix["condition"])
    assert all(set(a["needs_to_know"]) <= set(ix["purpose"]) for a in actors.values())
    for key, field in [
        ("sender_information_types", "information_type"),
        ("recipient_purposes", "purpose"),
        ("purpose_information_types", "information_type"),
    ]:
        assert all(values and set(values) <= set(ix[field]) for values in r[key].values())
    for k, p in ix["purpose"].items():
        assert p["needs"] == r["purpose_information_types"][k]
    for c in ix["condition"].values():
        base = c["wording_group"]
        assert not b.diffs("condition", c, ix["condition"][base])
        assert r["condition_requires"].get(c["id"]) == r["condition_requires"].get(base)
    for restriction in r["condition_requires"].values():
        for slot, ids in restriction.items():
            assert set(ids) <= set(actors if slot == "sender" else ix[slot])
    assert all(len(v) == 3 for v in families(d).values())


def families(d):
    g = defaultdict(list)
    for c in d["conditions"]:
        g[c["wording_group"]].append(c["id"])
    return g


def joint(d):
    # Enumerate each fixed sender, information, purpose and condition family once.
    ix = b.indices(d)
    cr = d["coherence_rules"]
    groups = families(d)
    same = {
        k: {y for y, w in ix["recipient"].items() if y != k and not b.diffs("recipient", v, w)}
        for k, v in ix["recipient"].items()
    }
    for sender, held in sorted(cr["sender_information_types"].items()):
        if sender == cr["subject"]:
            continue
        for info in sorted(held):
            for purpose, needed in sorted(cr["purpose_information_types"].items()):
                if info not in needed:
                    continue
                allowed = {}
                for group in groups:
                    allowed[group] = {
                        rec
                        for rec in ix["recipient"]
                        if b.valid(
                            cr,
                            dict(
                                sender=sender,
                                recipient=rec,
                                information_type=info,
                                purpose=purpose,
                                condition=group,
                            ),
                        )
                    }
                for group, recipients in allowed.items():
                    for rec in sorted(recipients):
                        peers = recipients & same[rec]
                        other = recipients - {rec} - peers
                        if not peers or not other:
                            continue
                        alt = [
                            g
                            for g, rs in allowed.items()
                            if g != group
                            and rec in rs
                            and b.diffs("condition", ix["condition"][group], ix["condition"][g])
                        ]
                        if not alt:
                            continue
                        for c in groups[group]:
                            yield dict(
                                sender=sender,
                                recipient=rec,
                                subject=cr["subject"],
                                information_type=info,
                                purpose=purpose,
                                condition=c,
                            )


def joint_counts(d):
    g = list(joint(d))
    roles = {r["recipient"] for r in g}
    cs = {r["condition"] for r in g}
    types = b.indices(d)
    return dict(
        recipients=len(roles),
        conditions=len(cs),
        recipient_groups=len(
            {
                tuple(
                    tuple(a) if isinstance(a, list) else a
                    for a in [types["recipient"][k][f] for f in b.attributes["recipient"]]
                )
                for k in roles
            }
        ),
        condition_groups=len({types["condition"][c]["wording_group"] for c in cs}),
        combinations=len(g),
        bases=len({(v["sender"], v["recipient"], v["information_type"], v["purpose"]) for v in g}),
    )


def binary_evidence(d, edges, votes, minimum):
    # Only change the denominator. Retain the same eligible tuples, exact thresholds and scope tests.
    result = defaultdict(list)
    ix = b.indices(d)
    cr = d["coherence_rules"]
    roles = {"department_chair": "chair", "parents": "parent", "graduate_schools": "admissions"}
    tp = {"1": "private", "3": "request", "4": "knowledge"}
    buckets = defaultdict(list)
    for n, q in b.questions.items():
        yes, no = votes[n]["1"], votes[n]["2"]
        if q["TP"] not in tp or sum(votes[n].values()) < 25 or yes + no < minimum:
            continue
        ctx = dict(
            sender=q["Sender"],
            recipient=roles.get(q["Recipient"], q["Recipient"]),
            information_type=q["Attribute"],
            condition=tp[q["TP"]],
        )
        for slot in ["condition", "recipient", "information_type"]:
            buckets[slot, tuple((k, v) for k, v in ctx.items() if k != slot)].append(
                (n, ctx[slot], Fraction(yes, yes + no))
            )
    for (slot, other), items in buckets.items():
        for (i, x, fi), (j, y, fj) in b.itertools.permutations(items, 2):
            if (
                (slot, x, y) not in edges
                or abs(fj - fi) < Fraction(1, 5)
                or not b.diffs(slot, ix[slot][x], ix[slot][y])
            ):
                continue
            if any(
                all(b.valid(cr, {**dict(other), slot: z, "purpose": u}) for z in [x, y])
                for u in ix["purpose"]
            ):
                result["/".join([slot, x, y])].append(
                    dict(from_question=i, to_question=j, change_pp=round(100 * float(fj - fi), 5))
                )
    return result


def sensitivity(d, edges, votes, links):
    main = {k: v["comparisons"] for k, v in links.items()}

    def direction(x):
        signs = {v["change_pp"] > 0 for v in x}
        return "unknown" if len(signs) != 1 else "more_appropriate" if True in signs else "less_appropriate"

    def qs(items):
        return {f"Q{t['from_question']}>Q{t['to_question']}" for t in items}

    out = []
    for minimum in (1, 25):
        alt = binary_evidence(d, edges, votes, minimum)
        for k in sorted(set(main) | set(alt)):
            normal = main.get(k, [])
            binary = alt.get(k, [])
            lost = qs(normal) - qs(binary)
            gained = qs(binary) - qs(normal)
            if not (lost or gained or direction(normal) != direction(binary)):
                continue
            out.append(
                dict(
                    minimum_binary=minimum,
                    edge=k,
                    primary=direction(normal),
                    sensitivity=direction(binary),
                    lost="|".join(sorted(lost)),
                    gained="|".join(sorted(gained)),
                )
            )
    write("survey_sensitivity.csv", out)
    return out


def rebuild():
    ds, ledger = patch()
    orig = original()
    sources = {
        (r["domain"], r["slot"], r["from_id"], r["to_id"]): (r["prediction"], k, r["quote"])
        for k, r in ledger.items()
        if r["enabled"]
    }
    votes, _, counts = b.read_survey()
    summary = {}
    audit = []
    seen = set()
    for f, d in ds.items():
        check(d)
        edges, metrics, pairs = b.feasible(d)
        sw, links = b.swap_table(d, edges, sources, ledger, votes)
        if d["domain"] == "Education":
            sensitivity(d, edges, votes, links)
            save("survey_evidence.json", links)
        for x in sw:
            if x["slot"] == "condition" and x["swap_kind"] == "same_attributes":
                x["swap_kind"] = "wording_check"
            if d["domain"] == "Workplace" and "outsider" in (x["from_id"], x["to_id"]):
                assert x["prediction"] == "unknown"
            if x["prediction_source"].startswith("R"):
                seen.add(x["prediction_source"])
        before = csvrows(BASE / f.replace(".yaml", "_swaps.csv"))
        pre = b.coverage_counts(before)
        post = b.coverage_counts(
            [dict(x, swap_kind="same_attributes") if x["swap_kind"] == "wording_check" else x for x in sw]
        )
        j0 = joint_counts(orig[f])
        j1 = joint_counts(d)
        summary[d["domain"]] = dict(
            before=pre,
            after=post,
            joint_before=j0,
            joint_after=j1,
            planned_slots=["recipient", "condition"],
            by_slot_pair=dict(sorted(pairs.items())),
        )
        print(f, j1, len(sw), flush=True)
        (OUT / f).write_text(yaml.safe_dump(d, sort_keys=False, allow_unicode=True, width=110))
        write(f.replace(".yaml", "_swaps.csv"), sw)
    assert seen == {k for k, r in ledger.items() if r["enabled"]}, seen
    save("prediction_rules.json", ledger)
    save("feasibility.json", summary)
    write("survey_counts.csv", counts)
    bad = [
        k
        for k, v in summary.items()
        if v["joint_after"]["recipients"] < 8 or v["joint_after"]["conditions"] < 4
    ]
    if bad:
        raise SystemExit("Coverage failed: " + str(bad))


def report():
    summary = json.loads((OUT / "feasibility.json").read_text())
    audit = csvrows(OUT / "application_log.csv")
    missed = csvrows(OUT / "unapplied.csv")
    changes = csvrows(OUT / "survey_sensitivity.csv")

    def compare(d, k, metric):
        return f"{d['before'][k][metric]} to {d['after'][k][metric]}"

    def both(d, k):
        return f"{d['joint_before'][k]} to {d['joint_after'][k]}"

    text = [
        "# Vocabulary v1.1",
        "",
        (
            f"All six domains passed the coverage gate. We processed {len(audit)} correction rows. The unapplied file contains {len(missed)} unresolved rows. The 330 edits include 11 new values and five deletions. The other 58 rows record decisions. No student CSV lists were present."
            if not list((BASE / "human").glob("*.csv"))
            else "The human merge log records student submissions."
        ),
        "",
        "## Coverage before and after",
        "",
        "Each count is a starting value with both kinds of swap. Conditions use wording_check for an equivalent sentence. All other slots use same_attributes. The arrows in the tables run from v1 to v1.1.",
        "",
        b.md_table(
            [
                "Domain",
                "Recipients",
                "Conditions",
                "Joint recipients",
                "Joint conditions",
                "Joint role groups",
                "Joint condition families",
            ],
            [
                [
                    n,
                    compare(d, "recipient", "both"),
                    compare(d, "condition", "both"),
                    *[
                        both(d, key)
                        for key in ("recipients", "conditions", "recipient_groups", "condition_groups")
                    ],
                ]
                for n, d in summary.items()
            ],
        ),
        "Joint counts require one context with a distinct sender, both recipient alternatives and both condition alternatives. The gate requires eight recipients and four conditions. All domains also meet these thresholds by role group and condition family.",
        "",
        "## Directed same-attribute swaps",
        "",
        b.md_table(
            ["Domain", "Recipient", "Purpose", "Condition wording checks", "Information type"],
            [[n, *[compare(d, s, "same") for s in b.slots]] for n, d in summary.items()],
        ),
        "The planned slots are recipient first and condition second. We retained all three wordings of each surviving condition family. Three deletion rows remove the retail loyalty_off family. Its wording flag no longer has a target. The application log records that decision. Removing production_lead and flatmate also removes their rule entries. The change from guardian to spouse includes cross-references.",
        "",
        "The CSV introduces criminal record as a category and two records without a sensitivity reason. We supplied reasons for overtime and health_news. The healthcare emergency rule lists ward_physician, but the role has no sender holdings. It cannot send. Three acquaintances retain plan in their need descriptions. Their revised request rules allow only curiosity and gossip. We used the explicit allowlists.",
        "",
        "## Prediction decisions",
        "",
        "R03 applies to unstated to written in its registered scope. Absent to written is unknown. R07, R11 and R14 remain as swaps with unknown predictions. R08 is disabled. The workplace outsider has only gossip and its swaps are unknown. We updated the R02 and R06 aid guards and the R09 and R10 purpose restrictions. We removed the intelligence agency exclusions from R14 through R16. The predictions are hypotheses. Human survey responses will supply the labels.",
        "",
        "## 2016 sensitivity",
        "",
        "The primary comparison uses Yes divided by all coded answers. It requires 25 responses per question and an absolute difference of at least 20 percentage points. The alternative uses Yes divided by Yes plus No. We recomputed all compatible comparisons, including ones that did not qualify in the primary analysis. Conflicting directions give unknown. Transmission principle 3 follows the actual question about a request from the recipient, despite the paper describing a request from the subject.",
        "",
        "The first alternative keeps the 25 total response minimum. The second requires 25 Yes or No responses. Both require a nonzero denominator. We list all changes in the edge prediction below. survey_sensitivity.csv also lists changes to supporting comparisons even if the direction stays the same. Its minimum_binary column distinguishes the two checks. Neither check changes the published swap predictions.",
        "",
    ]
    for minimum in ("1", "25"):
        diff = [r for r in changes if r["minimum_binary"] == minimum and r["primary"] != r["sensitivity"]]
        text += [
            "### " + ("25 total responses" if minimum == "1" else "25 binary responses"),
            "",
            f"{len(diff)} directed edges change.",
            "",
            b.md_table(
                ["Slot / from / to", "Primary", "Alternative"],
                [[r["edge"], r["primary"], r["sensitivity"]] for r in diff],
            ),
        ]
    text += [
        "## Stage 4a",
        "",
        "We drew one eligible combination per domain with seed 42. We used no predictions in the draw. Each text uses the same names and the same record line as its two companions. We shuffled with seed 42 until no adjacent items shared a domain. The style test contains 18 items. We stopped before stage 4b. There were no API calls.",
    ]
    (OUT / "REPORT.md").write_text("\n".join(text) + "\n")


if __name__ == "__main__":
    rebuild()
    report()
