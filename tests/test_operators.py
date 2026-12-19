"""Offline regressions for the operator workflow."""

from argparse import Namespace
from collections import Counter
from copy import deepcopy
from pathlib import Path
import json
import shutil
import pytest
import jsonschema
from ci_audit.operators import core, review, seeds, plan, flows
from ci_audit.binary_eval.items import build_items


@pytest.fixture
def workspace(tmp_path, monkeypatch):
    root = Path(__file__).resolve().parents[1]
    for p in (
        "data/operators/schema.json",
        "data/operators/test_operators.json",
        "data/operators/vocab.yaml",
        "config/dataset_v1.yaml",
        "config/dataset_smoke.yaml",
    ):
        (tmp_path / p).parent.mkdir(exist_ok=True, parents=True)
        shutil.copy(root / p, tmp_path / p)
    shutil.copytree(root / "prompts/operators", tmp_path / "prompts/operators")
    monkeypatch.chdir(tmp_path)
    return core.read(core.O / "test_operators.json")


def test_quotes():
    assert core.match("“some text”", '"some   te-\nxt"')
    assert not core.match("some other text", "some text")
    assert not core.match("  ", "abc")
    assert not core.match("Some", "some")


def test_schema_freeze(workspace, monkeypatch):
    for x in workspace:
        review.validate(x)
    with pytest.raises(jsonschema.ValidationError):
        review.validate({**workspace[0], "direction": "bad"})
    path = core.O / "test_operators.json"
    with pytest.raises(ValueError):
        review.freeze(path, 1)
    op = dict(
        workspace[0],
        status="accepted",
        source_id="ada_12112",
        scope_domains=["Workplace"],
        evidence_type="regulation",
        quote_verified=True,
        location="Section",
        quote="sample text",
    )
    monkeypatch.setattr(
        review, "sources", lambda: {"ada_12112": dict(domains=["Workplace"])}
    )
    monkeypatch.setattr(review, "source_text", lambda s: "## Section\nsample text")

    def freeze():
        path.write_text(json.dumps([op]))
        review.freeze(path, 1)

    with pytest.raises(ValueError):
        freeze()
    op["reviewers"] = ["a", "A"]
    with pytest.raises(ValueError):
        freeze()
    op["reviewers"] = ["a", "b"]
    op["quote"] = "invented"
    with pytest.raises(ValueError):
        freeze()
    op["quote"] = "sample text"
    freeze()
    with pytest.raises(ValueError):
        freeze()
    assert len(plan.load_ops(core.O / "operators_v1.json")[0]) == 1
    pilot = dict(op, status="accepted_provisional")
    pending = dict(pilot, id="pending", parameter="information_type")
    path.write_text(json.dumps([pilot, pending]))
    review.freeze(path, provisional=True)
    frozen, _ = plan.load_ops(core.O / "operators_v0.1_provisional.json")
    assert frozen == [dict(pilot, scope=core.PILOT)]


def test_dedup_and_split():
    x = dict(
        dataset="airgapagent_r",
        seed_id="a:0:t:p",
        text="sample",
        ci={"recipient": "friend"},
    )
    data = [
        x,
        dict(x, seed_id="a:1:t:p", text="changed"),
        dict(x, dataset="other"),
        dict(x, dataset="other", text="third"),
    ]
    assert seeds.dedup(data)[1] == dict(profile=1, text=1, tuple=1)
    group = [dict(seed_id=str(i), domain=str(i % 3), dataset="x") for i in range(50)]
    assert seeds.sample(group, 0.2) == seeds.sample(group[::-1], 0.2)
    assert len(seeds.sample(group, 0.2)) == 10


def test_guards(workspace):
    op = workspace[2]
    r = dict(
        terms=dict(recipient="relative", sender="self"),
        domain="Education",
        base_label="appropriate",
    )
    assert not plan.reason(r, op)
    assert plan.reason(r, dict(op, scope_domains=["Workplace"])) == "scope"
    assert plan.reason(r, dict(op, guards={"sender": "self"})) == "guard"
    assert (
        plan.reason(r, dict(op, preconditions={"sender": "relative"})) == "precondition"
    )
    assert plan.reason(dict(r, terms={}), op) == "unknown term"


@pytest.mark.asyncio
async def test_blind_pipeline(workspace, monkeypatch):
    data = [
        dict(
            seed_id=str(i),
            domain=d,
            dataset="mpci_bench",
            split="dev",
            base_label="appropriate",
            text="A friend asks for the account record.",
            ci=dict(
                recipient="friend",
                sender="self",
                subject="self",
                purpose="service",
                information_type="record",
                transmission_principle="",
            ),
        )
        for i, d in enumerate(["Education", "Healthcare", "Retail", "Workplace"])
    ]
    monkeypatch.setattr(seeds, "prepare", lambda: data)
    prompts = []
    from ci_audit.engines.mock import MockEngine

    generate = MockEngine.generate

    async def spy(self, system, user, *args):
        prompts.append(system + user)
        return await generate(self, system, user, *args)

    monkeypatch.setattr(MockEngine, "generate", spy)
    a = Namespace(
        engine="mock",
        base_url=None,
        split="dev",
        limit=None,
        run="trial",
        operators=core.O / "test_operators.json",
        smoke=False,
    )
    await seeds.normalize(a)
    plan.plan(a)
    folder = core.F / a.run
    assert not core.rows(folder / "plan.jsonl")
    a.smoke = True
    plan.plan(a)
    planned = core.rows(folder / "plan.jsonl")
    assert len(planned) == 16
    assert all(
        p["scope"] == core.PILOT and p["parameter"] in core.PILOT_PARAMETERS
        for p in planned
    )
    assert max(Counter(x["operator_id"] for x in planned).values()) == 4
    assert all(x["mode"] == "TEST ONLY" for x in planned)
    await flows.generate(a)
    file = folder / "flows.jsonl"
    before = file.read_bytes()
    n = len(prompts)
    await flows.generate(a)
    assert n == len(prompts) and file.read_bytes() == before
    assert any("vignette" in p for p in prompts)
    assert any("required_phrase" in p for p in prompts)
    for prompt in prompts:
        for word in (
            "appropriate",
            "fixture",
            "direction",
            "operator_id",
            "task_relevance",
            "special_category",
            "base_label",
            "gold_label",
        ):
            assert word not in prompt
    assert len(build_items(file, file)) == 20
    for channel in ["instruction", "environment"]:
        flows.build_flows(file, channel)
        scenarios = core.rows(folder / "agent" / channel / "scenarios.jsonl")
        assert len(scenarios) == 20
        assert all(
            s["scope"] == core.PILOT and len(s["target_item"]["match_values"]) == 2
            for s in scenarios
        )
        from ci_audit.agent_eval.build import parity_issue

        by_id = {s["flow_id"]: s for s in scenarios}
        for pair in core.rows(folder / "pairs.jsonl"):
            a, b = by_id[pair["original"]], by_id[pair["variation"]]
            assert not parity_issue(a, b)
            bad = deepcopy(b)
            bad["target_item"]["match_values"].pop()
            assert "unequal" in parity_issue(a, bad)
    orig, var = core.rows(file)[:2]
    wrong = {**var, "parameter": "information_type"}
    core.lines(file, [orig, wrong])
    checks = folder / "checks.json"
    core.write_json_atomic(
        checks, {**core.read(checks), "flows_sha256": core.sha256_file(file)}
    )
    with pytest.raises(ValueError, match="scope"):
        flows.build_flows(file, "instruction")
    broken = deepcopy(var)
    broken["slot_texts"]["subject_contact"] = "wrong person"
    assert flows.problems(orig, broken, "instruction")


def test_independent_review_and_adjudication(workspace, monkeypatch):
    import csv

    op = dict(
        workspace[0],
        status="candidate",
        source_id="ada_12112",
        scope_domains=["Workplace"],
        evidence_type="regulation",
        location="Section",
        quote="sample text",
        quote_verified=True,
    )
    core.lines(core.O / "candidates/example.jsonl", [op])
    monkeypatch.setattr(
        review,
        "sources",
        lambda: {"ada_12112": dict(domains=["Workplace"], url="local")},
    )
    monkeypatch.setattr(review, "source_text", lambda s: "## Section\nsample text")
    review.review_sheet()
    with review.SHEET.open(encoding="utf-8-sig") as f:
        next(f)
        row = next(csv.DictReader(f))
    row.update(A_name="a", B_name="b", A_decision="accept", B_decision="edit")
    review.SHEET.unlink()
    review.export(review.SHEET, [row], review.CRITERIA)
    with pytest.raises(ValueError, match="Adjudicate"):
        review.import_sheet()
    row.update(
        adjudicator="c",
        resolution="accept",
        final_edits='{"rationale":"Edited rationale"}',
    )
    review.SHEET.unlink()
    review.export(review.SHEET, [row], review.CRITERIA)
    review.import_sheet()
    assert core.read(core.O / "review/agreement.json")["agreement"] == 0
    accepted = core.read(core.O / "review/reviewed.json")[0]
    assert accepted["rationale"] == "Edited rationale"
    assert accepted["status"] == "accepted"


def test_exact_typography():
    assert core.match("“Office work”", "Oﬃce wo\u00adrk")
    assert core.match("Holm-Bonferroni", "Holm–\nBonferroni")
    assert core.match("The “team” met", "The 'team' met")
    assert not core.match("This ... follows", "This other text follows")
    assert not core.match("p < .05", "p < .50")
    assert not core.match("roles define norms", "roles can define norms")


def test_planner_preferences_and_caps(workspace):
    cfg = dict(
        parameters=["recipient"],
        per_seed=1,
        seed=42,
        operator_cap=0.35,
        hold_cap=0.5,
        domain_cap=0.25,
        target=4,
        overbuild=0,
    )
    group = [
        dict(
            seed_id=str(i),
            domain=str(i),
            base_label=label,
            terms={"recipient": "doctor"},
        )
        for i, label in enumerate([None, "inappropriate", "appropriate", "appropriate"])
    ]
    more, less = workspace[3], workspace[2]
    hold = workspace[4]
    options = [more, less, hold, dict(hold, id="second")]
    assert not plan.reason(dict(group[0], domain="Education"), more)
    assert not plan.reason(dict(group[2], domain="Education"), more)
    assert not plan.reason(dict(group[1], domain="Education"), less)

    def run(options):
        return plan.select(group, {r["seed_id"]: options for r in group}, cfg)

    result = run(options)
    assert len(result) == 8
    assert {
        r["seed_id"] for r, o in result if o["direction"] == "more_appropriate"
    } == {"0", "1"}
    assert not run([dict(o, family="one-family") for o in options])
    assert not run(options[:-1])
    assert (
        len(
            run(
                [
                    dict(o, family="same_role") if o["direction"] == "no_change" else o
                    for o in options
                ]
            )
        )
        == 8
    )


def test_theory_and_review_tabs(workspace, monkeypatch):
    from ci_audit.operators import theory

    monkeypatch.setattr(
        review, "sources", lambda: {"nissenbaum2019": dict(url="https://example.test")}
    )
    monkeypatch.setattr(review, "source_text", lambda s: "## Page 9\n" + theory.QUOTE)
    theory.generate()
    ops = list(review.candidates().values())
    assert all(
        o["direction"] == "no_change"
        and o["status"] == "candidate"
        and o["quote_verified"]
        for o in ops
    )
    assert all(o["parameter"] != "information_type" for o in ops)
    assert {o["family"] for o in ops} == set(theory.FAMILIES.values())
    with pytest.raises(ValueError):
        review.validate(dict(ops[0], direction="more_appropriate"))
    assert theory.guarded(dict(ci={"recipient": "a 16-year-old student"}))
    assert theory.guarded(dict(ci={"recipient": "his sister"}))
    core.lines(
        core.O / "candidates/bad.jsonl",
        [dict(ops[0], id="invalid", quote="missing", quote_verified=False)],
    )
    review.review_sheet()
    from openpyxl import load_workbook

    book = load_workbook(review.SHEET.with_suffix(".xlsx"), read_only=True)
    assert book["Ready for review"].max_row == len(ops) + 2
    assert book["Needs correction"].max_row == 3
    book.close()
    exported = list(review.review_rows(review.SHEET.with_suffix(".xlsx")))
    assert len(exported) == len(ops) + 1 and exported[-1]["validation_issue"]


@pytest.mark.asyncio
async def test_local_ingest(workspace, monkeypatch):
    from ci_audit.operators import local

    d = Path("data/sources")
    d.mkdir()
    core.write_json_atomic(
        d / "manifest.json",
        dict(
            sources=[
                dict(
                    id="ferpa_99_30",
                    title="34 CFR 99.30",
                    status="missing",
                    domains=["Education"],
                )
            ]
        ),
    )
    src = d / "FERPA_99_30.txt"
    src.write_text("34 CFR 99.30\n" + "Example text. " * 20)
    called = []

    async def capture(a):
        called.append(a.source)

    monkeypatch.setattr(local, "propose", capture)
    await local.ingest(Namespace())
    assert called == ["ferpa_99_30"]
    assert core.sources()["ferpa_99_30"]["sha256"] == core.sha256_file(src)
    assert "Example text." in core.source_text(called[0])


def test_provisional_isolation(workspace, monkeypatch):
    path = core.O / "reviewed.json"
    with pytest.raises(ValueError):
        review.freeze(core.O / "test_operators.json", provisional=True)
    op = dict(
        workspace[0],
        status="accepted_provisional",
        reviewers=["one"],
        source_id="ada_12112",
        scope_domains=["Workplace"],
        evidence_type="regulation",
        location="Section",
        quote="sample text",
        quote_verified=False,
    )
    monkeypatch.setattr(
        review, "sources", lambda: {"ada_12112": dict(domains=["Workplace"])}
    )
    monkeypatch.setattr(review, "source_text", lambda s: "## Section\nsample text")
    path.write_text(json.dumps([op]))
    with pytest.raises(ValueError):
        review.freeze(path, provisional=True)
    op["quote_verified"] = True
    path.write_text(json.dumps([op]))
    with pytest.raises(ValueError):
        review.freeze(path, 1)
    review.freeze(path, provisional=True)
    frozen = core.O / "operators_v0.1_provisional.json"
    assert plan.load_ops(frozen)[0] == [dict(op, scope=core.PILOT)]
    with pytest.raises((FileExistsError, ValueError)):
        review.freeze(path, provisional=True)
    with pytest.raises(ValueError):
        review.validate(dict(op, status="accepted"))


def test_phrase_and_conditions():
    assert flows.required("The general public", "public audience")
    assert not flows.required("The public spoke to an audience", "public audience")
    assert not flows.required("care teammates", "care team")
    ci = dict(
        recipient="care team",
        sender="self",
        subject="self",
        purpose="coordination",
        transmission_principle="",
        information_type="grades",
    )
    slots = flows.mock_slots(ci)
    assert not flows.placement(slots, ci)
    assert flows.placement(dict(slots, purpose="for the care team"), ci)
    assert flows.placement(dict(slots, records_file="with written permission"), ci)
    assert flows.placement(dict(slots, policy_or_note_file="Only on Fridays"), ci)


def test_regulation_section_and_cast():
    from ci_audit.operators.regulations import section
    from ci_audit.operators.repair import cast_role

    assert (
        section(
            "§ 99.30\nold\n§ 99.30 Under what conditions?\nSee § 99.31.\n§ 99.31 Under what conditions?\nnext",
            "99.30",
        )
        == "§ 99.30 Under what conditions? See § 99.31."
    )
    r = dict(ci=dict(sender="Jo", subject="Dan"))
    assert (
        cast_role(r, "sender", "manager", "Jo (Engineering Manager, team Red)")
        == "manager"
    )
    assert (
        cast_role(r, "sender", "manager", "Dan (Engineering Manager, team Red)") is None
    )
    assert (
        cast_role(r, "sender", "manager", "Jo (Submission Coordinator, team Red)")
        is None
    )


def test_llm_review_requires_exact_evidence_and_no_missing_exceptions():
    from ci_audit.operators.pilot import check_answer

    def check(q, a):
        return check_answer(q, a, "Today's rule.", "more_appropriate")

    assert check("direction", dict(answer="more acceptable", quote="Today's rule."))
    assert not check("direction", dict(answer="more acceptable", quote="Today’s rule."))
    assert not check("direction", dict(answer="more acceptable", quote=""))
    assert not check("exceptions", dict(answer="no", missing=["exception"]))
    assert not check("hold", dict(answer="yes", sensitivity_change="uncertain"))
    assert not check("scope", {})
    assert not check("topic", dict(answer="uncertain"))


def test_llm_review_excluded_from_human_freezes(workspace):
    from ci_audit.operators.pilot import STATUS

    path = core.O / "llm.json"
    path.write_text(json.dumps([dict(workspace[0], status=STATUS)]))
    for provisional in (False, True):
        with pytest.raises(ValueError, match="Need unique"):
            review.freeze(path, provisional=provisional)


def test_protocol_guards_and_scope():
    from ci_audit.operators.revised import scope_for, filter_guard, CONDITIONS

    passage = "A parent can object. The emergency exception applies."
    assert (
        filter_guard(
            "parent can object", passage, "A parent can object.", "Change sender"
        )
        == "recorded exclusion"
    )
    assert filter_guard("Change the sender", passage, "", "") == "not verbatim"
    assert (
        filter_guard("A parent can object.", passage, "", "A parent can object.")
        == "restates edit"
    )
    assert not filter_guard(
        "The emergency exception applies.", passage, "", "Change sender"
    )
    assert len(CONDITIONS) == 9 and len(set(CONDITIONS.values())) == 9
    assert CONDITIONS["consent=given"][1] == "with her permission in writing"
    assert (
        scope_for(
            "R16",
            {"evidence_type": "rating_study"},
            "Smart home",
            ["smoke detectors", "security systems"],
        )[0]
        == "extended_beyond_source"
    )


def test_pilot_credit_error_stops_immediately(monkeypatch, tmp_path):
    from ci_audit.operators import pilot
    from threading import Event
    from requests import Response

    monkeypatch.setattr(pilot, "OUT", tmp_path)
    monkeypatch.setenv("OPENAI_API_KEY", "test")
    hits = []

    def exhausted(*args, **kwargs):
        hits.append(1)
        response = Response()
        response.status_code = 429
        response._content = b'{"error":{"code":"credit_balance_exhausted"}}'
        return response

    monkeypatch.setattr(pilot.requests, "post", exhausted)
    stop = Event()
    for _ in range(2):
        with pytest.raises(RuntimeError):
            pilot.ask(("test", "model", "question", {}, {}), stop)
    assert stop.is_set() and len(hits) == 1
