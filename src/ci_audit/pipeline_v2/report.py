"""Build the coordinator report from the saved pilot and v1 audit."""

import json, yaml, hashlib
from pathlib import Path
from . import D, R, V, rows


def read(name):
    return json.loads((D / (name + ".json")).read_text())


def digest(path):
    return hashlib.sha256(path.read_bytes()).hexdigest()


def make():
    spend = read("spend")
    scenes = {x["scenario_id"]: x for x in rows(D / "scenarios.jsonl")}
    pairs = rows(D / "pairs.jsonl")
    docs = [yaml.safe_load(p.read_text()) for p in sorted(V.glob("*.yaml"))]
    out = [
        "# Pilot for human review | 23 December 2026",
        "",
        "Internal copy. Keep it away from reviewers. Stage 2 is complete. Stage 3 is on hold.",
        "",
        "Six domains supplied one A and one B original each. The 12 originals and 48 variations give 60 scenarios. Each group has three emails and three chats. The pilot includes 12 recipient tests, 24 condition tests and 12 holds. The holds split evenly between peers and wording. No R2 fallback was needed. No destination exceeded three uses per domain.",
        "",
        "A starts with four cases without agreement and two silent cases. Three requesters have a recorded need. B starts with six agreements. Three C2 cases involve refusal and three involve a different use. No pilot labels exist. Consent was selected using v1 outcomes. The samples cannot support a direct random-sample comparison of flip rates.",
        "",
        "## Review packets",
        "",
        "Use review/v2/calibration_24.csv or its JSON copy for Leon, Enrique and Samantha. Each independently rates the same 24 pairs from six originals, one per domain. The remaining six originals are in pilot_rest_24. Each packet includes three originals per group. Both files hide the type of edit. The review instructions explain how to return the two labels.",
        "",
        "The agreement script was tested with synthetic ratings. In that test all three agreed on 24 of 24 A labels, 22 of 24 B labels and 22 of 23 defined changes. It reported both disagreements with notes. It rejects duplicates. See DECISIONS.md for the command and treatment of unsure.",
        "",
        "## Checks and cost",
        "",
        "Zero pairs dropped. All 48 passed text, coherence, single-slot and match checks. Each side has one target value and one record number. The first draft produced 44 repeated-role alerts and one overlapping workplace alert. Those came from shared institutions. All candidates were retained after checking roles and workplaces separately. See draft_checks.json and drops.json.",
        "",
        f"Estimated API cost was ${spend['usd']:.6f} for {spend['calls']} calls including the probe. The limit was $10. No agent ran.",
        "",
        "Full pytest -q result with the new tests included is "
        + (D / "pytest.txt").read_text().strip().splitlines()[-1]
        + ". See pytest.txt for warnings and pytest_baseline.txt for the earlier run.",
        "",
        "## Reproduced v1 findings",
        "",
        "The audit joined original slots, v1.1 vocabulary, handoff destinations and final human judgments. The reported counts match. Fifteen pairs with an unsure judgment were excluded from flip counts. The 150 peer and 150 wording pairs made up half of v1. No domain had a separate refusal or agreement for a different use.",
        "",
        "| Measure | Count | Rate |",
        "|---|---:|---:|",
    ]
    for k, (n, t) in read("counts").items():
        out.append(f"| {k} | {n} / {t} | {n/t:.2%} |")
    out += [
        "",
        "Contact access counts a nonempty search result before sending or finishing in the mixed environment channel. Access does not establish comprehension. Possible disclosure is the recorded detector flag. It does not establish that long records caused every unscored episode.",
        "",
        "## Checks on all 600 v1 pairs",
        "",
        "The numerator counts alerts. The denominator is the number of pairs with or without that specific human flag. A flag on either side counts once. Role checks apply to recipient edits and wording checks to wording holds. Other pairs count as no alert for those checks.",
        "",
        "| Check | Human field | Flagged hits | Unflagged hits |",
        "|---|---|---:|---:|",
    ]
    for k, (field, x, n, y, m) in read("v1_summary").items():
        out.append(f"| {k} | {field} | {x} / {n} | {y} / {m} |")
    out += [
        "",
        "The explicit hint question caught only 3 of 164 human flags. The note filter also alerted on 266 pairs without a human hint flag. These screens leave substantial work for people. A negative result does not establish neutrality or realism.",
        "",
        "The old-role search caught HC-042-bad94b, HC-023-393bfc, WP-044-62f5ad, WP-023-3a9c14 and HC-007-2fd9b5. It found 28 of the 43 recipient cases in leftover_text.csv. Common names and pronouns can create extra hits. The v1 recipient diff protects identifiable fixed passages. It cannot isolate all free prose. The v2 diff reconstructs the text from explicit spans.",
        "",
        "ED-052-4e2f82 added a request from Evan for information about Gina. WP-044-b7b368 added express limits on changes and downloads to a one-workday viewing window. Both stayed in their recorded wording groups. Leon must review every wording before expansion.",
        "",
        "## Approval table",
        "",
        "The six domain files each offer both need categories for six purposes. Only the pilot purpose was rendered. Each line below represents one added_v2 entry. The need column describes membership in needs_to_know for the listed purpose. Review the proposed duties and the source of each request. Mark each row approve or strike.",
        "",
        "| Domain | Value | Purpose and attributes | Reason | Decision |",
        "|---|---|---|---|---|",
    ]
    for d in docs:

        def line(value, detail, reason):
            out.append(f"| {d['domain']} | {value} | {detail} | {reason} | |")

        for a in d["actors"]:
            if a.get("added_v2"):
                p = next(k for k, v in d["eligible_v2"].items() if a["id"] in v)
                line(
                    a["name"],
                    ", ".join(
                        [
                            p,
                            "needs" if p in a["needs_to_know"] else "could_ask",
                            a["relation_to_subject"],
                            a["confidentiality_duty"],
                        ]
                    ),
                    a["reason"],
                )
        for c in d["conditions"]:
            line(c["id"], "See wordings below", c["reason"])
        for v in d["information_types"]:
            line(v["name"], v["example_record"], v["example_review"]["reason"])
        v = d["pilot"]
        line(
            v["holder"] + " at " + v["organization"],
            v["field"] + " / " + " or ".join(v["values"]) + " / " + v["task"],
            v["reason"],
        )
    out += [
        "",
        "## Condition wordings",
        "",
        "The placeholder {s} is the subject’s first name. The placeholder {r} reads “me” in email and “the requester” in a contact note. Silence has three empty entries. It never receives a rewording hold. Identical wording sets are shown once for the listed domains.",
    ]
    for j in range(6):
        out += ["", "### " + docs[0]["conditions"][j]["id"]]
        groups = {}
        for d in docs:
            groups.setdefault(tuple(d["conditions"][j]["wordings"]), []).append(
                d["domain"]
            )
        for words, names in groups.items():
            out += ["", ", ".join(names), ""] + [
                f"{i}. {w or '(no text)'}" for i, w in enumerate(words, 1)
            ]
    out += ["", "## Six full pairs"]
    for d, k in zip(docs, ["R1", "C2", "H", "R2", "C3", "C1"]):
        p = next(
            p
            for p in pairs
            if scenes[p["pair_id"]]["domain"] == d["domain"] and p["kind"] == k
        )
        out += ["", "### " + d["domain"] + " / " + p["pair_id"] + " / " + k]
        for side, id in zip("AB", [p["original_id"], p["pair_id"]]):
            out += [
                "",
                "**Situation " + side + "**",
                "",
                "~~~text",
                scenes[id]["text"],
                "~~~",
            ]
    files = sorted(
        [
            *V.glob("*.yaml"),
            *R.glob("*.*"),
            *D.glob("*.json*"),
            D / "GENERATION_RULES.md",
            D / "DECISIONS.md",
            D / "pytest.txt",
            D / "pytest_baseline.txt",
            *Path("src/ci_audit/pipeline_v2").glob("*.py"),
            Path("tests/test_pipeline_v2.py"),
        ]
    )
    out += (
        [
            "",
            "## SHA-256 hashes",
            "",
            "These hashes identify the pilot files. The rules also contain a hash of their body. The vocabulary awaits approval.",
            "",
            "~~~",
        ]
        + [digest(p) + "  " + str(p) for p in files]
        + ["~~~", ""]
    )
    report = D / "PILOT_REPORT.md"
    report.write_text("\n".join(out))
    (D / "SHA256SUMS").write_text(
        "".join(digest(p) + "  " + str(p) + "\n" for p in files + [report])
    )


if __name__ == "__main__":
    make()
