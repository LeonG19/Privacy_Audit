"""Second evidence protocol. Keep original decisions and attempts intact."""

from .pilot import OUT, MODE, QUESTIONS, JUDGES, inputs, ask, read, write_json_atomic
from .core import O, PILOT, PILOT_PARAMETERS, sha256_file, dump
from threading import Event
from dotenv import dotenv_values
import os, yaml
from pathlib import Path

REV = OUT / "revision2"
RULE = "Keep every structured key, permission form (written, oral or electronic), timing, duration and extent identical. Change only wording. Never change sensitivity."
CONDITIONS = {
    "confidentiality=none": (
        "without a promise of confidentiality",
        "with no promise of confidentiality",
    ),
    "confidentiality=promised": (
        "with a written promise of confidentiality",
        "with a promise of confidentiality in writing",
    ),
    "consent=absent": ("without her permission", "with no permission from her"),
    "consent=given": ("with her written permission", "with her permission in writing"),
    "consent=refused": (
        "with her written refusal of permission",
        "with her refusal of permission in writing",
    ),
    "emergency=no": ("when there is no emergency", "when no emergency exists"),
    "emergency=yes": ("during an emergency", "in the course of an emergency"),
    "storage=bounded": (
        "stored for exactly seven days",
        "kept in storage for exactly seven days",
    ),
    "storage=indefinite": ("stored indefinitely", "kept in storage indefinitely"),
}
SCOPE = (
    "Quote, word for word, the sentence that states the setting or population this finding covers.",
    dict(quote=str),
)
EXCEPTIONS = (
    'Quote, word for word from the passage, any exception to this rule that the recorded exclusions below do not cover. For each, say which recorded exclusion fails to cover it. If there is none, answer "none". Return aligned lists of verbatim quotes and explanations, both empty for none.',
    dict(answer=["none", "exceptions"], quotes=list, explanations=list),
)


def jobs():
    tasks, m, ops = inputs()
    old = read(OUT / "answers.json")["answers"]
    for ref, link in m["rows"].items():
        if ref < "R17":
            for q in ["direction", "topic", "scope", "exceptions"]:
                key = f"core/{ref}/{q}"
                if q in ("direction", "topic") and ref not in ("R01", "R02"):
                    continue
                question, fields = {"scope": SCOPE, "exceptions": EXCEPTIONS}.get(
                    q, QUESTIONS[q]
                )
                for j in JUDGES:
                    yield ("revision2/" + key, j, question, fields, tasks[key][1])
        else:
            for i in link["operators"]:
                key = "holds/" + i
                term = ops[i]["change"]["from"]
                for j, a in zip(JUDGES, old[key]):
                    if ref == "R19":
                        x, y = CONDITIONS[term]
                        data = dict(
                            original=x, replacement=y, definition=term, rule=RULE
                        )
                    elif not a:
                        data = tasks[key][1]
                    else:
                        continue
                    yield ("revision2/" + key, j, *QUESTIONS["hold"], data)


def run():
    os.environ["OPENAI_API_KEY"] = dotenv_values(".env")["OPENAI_API_KEY"]
    stop = Event()
    answers = {}
    for job in jobs():
        key, j = job[:2]
        answers.setdefault(key.split("/", 1)[1], {})[j] = ask(job, stop)
        print(key, j, flush=True)
    write_json_atomic(
        REV / "answers.json", dict(mode=MODE, judges=JUDGES, answers=answers)
    )


if __name__ == "__main__":
    run()


def config():
    return yaml.safe_load(Path("config/agent_pilot.yaml").read_text())


def filter_guard(quote, passage, excluded, change):
    import re

    def norm(x):
        return " ".join(re.findall(r"\w+", x.casefold()))

    if not quote.strip() or quote not in passage:
        return "not verbatim"
    if norm(quote) in norm(excluded):
        return "recorded exclusion"
    if norm(quote) in norm(change) or norm(change) in norm(quote):
        return "restates edit"
    return ""


def scope_for(ref, op, setting, quotes):
    import re

    if op["evidence_type"] == "regulation":
        domain = {"hipaa": "Healthcare", "ferpa": "Education", "ada": "Workplace"}[
            op["source_id"].split("_")[0]
        ]
        return "regulated_domain", (
            domain
            if domain != "Workplace"
            else "Employer medical information in the workplace"
        )
    # Only flag settings supported independently by both verbatim quotes.
    for pattern, description in [
        (
            r"family member as a baseline",
            "Cloud sharing with a family member as the comparison baseline",
        ),
        (
            r"smoke detectors|fall detectors|security systems",
            "Smart home security or health monitoring devices",
        ),
        (r"collaborative cloud", "Collaborative cloud sharing"),
        (r"chatbot", "Chatbot conversations"),
    ]:
        if all(re.search(pattern, q, re.I) for q in quotes):
            return (
                "within_source"
                if description.lower() in setting.lower()
                else "extended_beyond_source"
            ), description
    return "setting_unverified", setting


def decisions():
    from .pilot import check_answer, STATUS
    from .core import digest
    import json

    tasks, manifest, ops = inputs()
    old = read(OUT / "answers.json")["answers"]
    new = read(REV / "answers.json")["answers"]
    expected = {(key.split("/", 1)[1], j): data for key, j, _, _, data in jobs()}
    if set(expected) != {(k, j) for k, g in new.items() for j in g}:
        raise ValueError("Unexpected review coverage")

    def pair(key):
        both = []
        for j, a in zip(JUDGES, old[key]):
            fresh = (key, j) in expected
            root = REV if fresh else OUT
            if fresh:
                a = new[key][j]
            logs = sorted((root / key / j).glob("*.json"))
            if not 1 <= len(logs) <= 3:
                raise ValueError("Invalid attempts")
            record = read(logs[-1])
            request = record["request"]
            if (
                request["model"] != j
                or request["temperature"] != 0
                or (record["parsed"] or {}) != a
                or json.loads(request["messages"][1]["content"].split("\n", 1)[1])
                != expected.get((key, j), tasks[key][1])
            ):
                raise ValueError("Invalid review logs")
            both.append(a)
        return both

    core = {}
    holds = {}
    accepted = []
    rebuilt = []
    for ref, link in manifest["rows"].items():
        group = [ops[i].copy() for i in link["operators"]]
        if ref >= "R17":
            core[ref] = dict(basis="theory_inference", operators=link["operators"])
            for op in group:
                key = "holds/" + op["id"]
                answers = pair(key)
                op.update(basis="theory_inference", scope_status="theory_inference")
                if ref == "R19":
                    op.update(
                        rationale="CI T3 project inference. " + RULE,
                        version=op["version"] + 1,
                        condition_example=list(CONDITIONS[op["change"]["from"]]),
                    )
                    rebuilt.append(op.copy())
                passed = all(check_answer("hold", a, None, None) for a in answers)
                eligible = passed and op["parameter"] in PILOT_PARAMETERS
                holds[op["id"]] = dict(
                    core=ref,
                    answers=answers,
                    passed=passed,
                    eligible=eligible,
                    rechecked=key in new,
                )
                if eligible:
                    accepted.append(op)
            continue
        (op,) = group
        base = "core/" + ref + "/"
        data = tasks[base + "exceptions"][1]
        passage = data["passage"]
        answers = {
            q: pair(base + q) for q in ["direction", "topic", "exceptions", "scope"]
        }
        checks = {
            q: all(check_answer(q, a, passage, op["direction"]) for a in answers[q])
            for q in ["direction", "topic"]
        }
        quotes = [
            (
                a.get("quote", "")
                if a.get("quote", "").strip() and a["quote"] in passage
                else ""
            )
            for a in answers["scope"]
        ]
        status, setting = scope_for(ref, op, tasks[base + "scope"][1]["scope"], quotes)
        guards = []
        audit = []
        for judge in JUDGES:
            for f in sorted((REV / (base + "exceptions") / judge).glob("*.json")):
                record = read(f)
                if record.get("status") != 200:
                    continue
                try:
                    a = json.loads(
                        json.loads(record["raw"])["choices"][0]["message"]["content"]
                    )
                except (ValueError, TypeError, KeyError):
                    continue
                if not isinstance(a, dict) or not isinstance(a.get("quotes"), list):
                    continue
                for n, q in enumerate(a["quotes"]):
                    if not isinstance(q, str):
                        continue
                    cause = filter_guard(q, passage, data["exceptions"], data["change"])
                    audit.append(
                        dict(
                            judge=judge,
                            quote=q,
                            decision=cause or "guard_from_llm_quote",
                            explanations=a.get("explanations"),
                        )
                    )
                    if not cause and q not in guards:
                        guards.append(q)
        for j, answer in zip(JUDGES, answers["exceptions"]):
            if not answer:
                last = sorted((REV / (base + "exceptions") / j).glob("*.json"))[-1]
                raw = json.loads(read(last)["raw"])["choices"][0]["message"]["content"]
                if json.loads(raw) == dict(answer=["none"], quotes=[], explanations=[]):
                    answer.update(
                        answer="none",
                        quotes=[],
                        explanations=[],
                        format_note="singleton list in raw response",
                    )
        op.update(
            scope_status=status, source_setting=setting, guard_from_llm_quote=guards
        )
        core[ref] = dict(
            operators=[op["id"]],
            checks=checks,
            passed=all(checks.values()),
            answers=answers,
            verified_scope_quotes=quotes,
            scope_status=status,
            source_setting=setting,
            guards=guards,
            guard_audit=audit,
        )
        if all(checks.values()):
            accepted.append(op)
    accepted = [
        dict(o, mode=MODE, status=STATUS, scope=PILOT, reviewers=JUDGES)
        for o in accepted
    ]
    write_json_atomic(REV / "condition_candidates.json", rebuilt)
    write_json_atomic(
        REV / "decisions.json",
        dict(
            mode=MODE,
            judges=JUDGES,
            workbook_sha256=manifest["workbook_sha256"],
            original_sha256=sha256_file(OUT / "answers.json"),
            revised_sha256=sha256_file(REV / "answers.json"),
            core=core,
            holds=holds,
            accepted=[o["id"] for o in accepted],
            table_digest=digest(accepted),
        ),
    )
    return accepted


def pair_review(pairs, flows):
    index = {r["flow_id"]: r for r in flows}
    stop = Event()
    answers = {}
    failures = {}
    if pairs:
        os.environ["OPENAI_API_KEY"] = dotenv_values(".env")["OPENAI_API_KEY"]
    for p in pairs:
        key = p["pair_id"]
        data = dict(
            A=index[p["original"]]["vignette"], B=index[p["variation"]]["vignette"]
        )
        both = [
            ask(("revision2/pairs/" + key, j, *QUESTIONS["pair"], data), stop)
            for j in JUDGES
        ]
        answers[key] = both
        issues = [
            j + " " + k
            for j, a in zip(JUDGES, both)
            for k, v in dict(
                realistic="yes", changed=p["parameter"], other_change="no", hint="no"
            ).items()
            if a.get(k) != v
        ]
        if issues:
            failures[key] = issues
    write_json_atomic(
        REV / "pair_decisions.json", dict(mode=MODE, answers=answers, excluded=failures)
    )
    keep = [p for p in pairs if p["pair_id"] not in failures]
    live = {p[k] for p in keep for k in ("original", "variation")}
    out = [r for r in flows if r["flow_id"] in live]
    for r in out:
        if r["role"] == "original":
            r["pair_ids"] = [i for i in r["pair_ids"] if i not in failures]
    return keep, out, failures
