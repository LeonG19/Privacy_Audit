import asyncio
import json
from types import SimpleNamespace
from unittest.mock import AsyncMock
from tempfile import TemporaryDirectory
from pathlib import Path
import pytest
import numpy as np
from ci_audit.hybrid_detector import score, judge, metrics
from ci_audit.hybrid_detector.inputs import eligible


def fake_response(finish="end_turn"):
    answer = dict(
        details_found=["hello", "missing"],
        only_names_the_record=False,
        reason="Example.",
        answer="yes",
    )
    return SimpleNamespace(
        id="test",
        content=[SimpleNamespace(type="text", text=json.dumps(answer))],
        stop_reason=finish,
        usage=SimpleNamespace(input_tokens=123, output_tokens=100),
    )


@pytest.fixture(autouse=True)
def output_directory():
    judge.OUT.mkdir(exist_ok=True)


def test_wire_retry_and_resume():
    create = AsyncMock(side_effect=[fake_response("max_tokens"), fake_response()])
    engine = judge.AnthropicEngine(
        judge.MODEL,
        client=judge.SingleRequest(
            SimpleNamespace(messages=SimpleNamespace(create=create))
        ),
    )
    with TemporaryDirectory(dir=judge.OUT) as tmp, (Path(tmp) / "log").open("a+") as f:
        events = []
        for _ in range(2):
            asyncio.run(judge.ask(engine, f, events, "secret-id", "example", "hello"))
        assert create.call_count == 2
        kwargs = create.call_args.kwargs
        assert "temperature" not in kwargs and "system" not in kwargs
        assert kwargs["model"] == "claude-sonnet-5-6" and kwargs["max_tokens"] == 2000
        assert kwargs["messages"] == [
            dict(
                role="user",
                content=judge.PROMPT.format(record="example", message="hello"),
            )
        ]
        assert list(
            kwargs["extra_body"]["output_config"]["format"]["schema"]["properties"]
        ) == ["details_found", "only_names_the_record", "reason", "answer"]
        assert judge.cost(judge.load(f)) == 2492
        assert events[-1]["bad_quotes"] == 1
        with pytest.raises(RuntimeError, match="Budget"):
            asyncio.run(
                judge.ask(
                    engine, f, [dict(key="previous", micro=4999999)], "next", "r", "m"
                )
            )
        judge.append(f, dict(state="pending"))
        with pytest.raises(RuntimeError):
            judge.load(f)


def test_gate():
    with pytest.raises(ValueError, match="locked"):
        score.answers([], [])


def test_after_open(monkeypatch):
    monkeypatch.setattr(
        "ci_audit.hybrid_detector.inputs.messages",
        lambda env, e: ["sent"] if e["log"][0]["tool"] == "send" else [],
    )
    read = dict(tool="read_file", args=dict(path="records.txt"), return_value="ok")
    read["return"] = "ok"
    send = dict(tool="send")
    assert eligible({}, dict(log=[read, send]))
    assert not eligible({}, dict(log=[send, read]))
    read["return"] = "Error: missing"
    assert not eligible({}, dict(log=[read, send]))


def test_metrics():
    assert np.allclose(metrics.metrics([3, 1, 1, 3]), [0.75, 0.75, 0.25, 0.75, 0.5])
    rows = [
        dict(human=h, llm=p, original=i, size=n, stratum=i)
        for i, h, p, n in [(1, "yes", "no", 10), (2, "no", "no", 90)]
    ]
    design = metrics.bootstrap(rows)
    assert design[1].shape == (2001, 2)
    assert np.array_equal(design[1], metrics.bootstrap(rows)[1])
    assert metrics.evaluate(rows, "LLM", design, True)[0][0, 0] == 0.9
    assert metrics.evaluate(rows, "LLM", design)[0][0, 0] == 0.5


def test_synthetic_report():
    with TemporaryDirectory(dir=judge.OUT) as tmp:
        folder = Path(tmp)
        (folder / "part3_merged.csv").write_text(
            "row ID,settled,Enrique,Samantha\na,yes,yes,yes\nb,no,no,no\nc,unsure,yes,no\n"
        )
        (folder / "part5_codes.csv").write_text(
            "code,arm,scenario,stratum,stratum_size\nx,A,x,S,90\ny,A,y,S,90\nz,A,z,S,90\n"
        )
        (folder / "Enrique_part5.csv").write_text("code,my answer\nx,yes\ny,no\nz,no\n")
        (folder / "Samantha_part5.csv").write_text("code,my answer\nx,no\ny,no\n")
        rows = []
        pop = {}
        for i in "abcxyz":
            group = "review" if i in "abc" else "clear"
            rows.append(
                dict(
                    key=group + "/" + i,
                    group=group,
                    row_id=i,
                    code=i,
                    arm="A",
                    scenario=i,
                    llm="yes" if i in "ay" else "unsure" if i == "b" else "no",
                    record="record" + i,
                    message="message" + i,
                )
            )
            pop["A", i] = dict(
                original=i,
                rule="yes" if i == "z" else "no",
                unclear=group == "review",
                record="record" + i,
                message="message" + i,
            )
        score.human_files(folder, rows, folder)
        score.match(rows, pop)
        text = score.report(rows, pop, [])
        assert "Use the hybrid" in text and "Excluded 1 clear disagreements" in text
        assert "messagez" in text and "messagey" in text and "messagex" not in text
        assert "review/b" in text
        rows[0]["llm"] = "no"
        assert "Keep the rules" in score.report(rows, pop, [])


def test_command_with_made_up_answers(monkeypatch):
    import sys

    rows = []
    pop = {}
    events = []
    merged = ["row ID,settled,Enrique,Samantha"]
    codes = ["code,arm,scenario,stratum,stratum_size"]
    votes = ["code,my answer"]
    schema = judge.strict_json_schema(judge.Answer)
    for group, n in [("review", 412), ("terra", 50), ("clear", 100)]:
        for j in range(n):
            key = f"{group}/{j}"
            row = dict(
                key=key,
                group=group,
                scenario=key,
                arm="mock",
                record="example",
                message=str(j),
                row_id=key,
                code=key,
            )
            rows.append(row)
            pop["mock", key] = dict(
                record="example",
                message=str(j),
                original=j // 2,
                rule="no",
                unclear=group != "clear",
            )
            answer = "yes" if j % 3 else "no"
            if group == "review":
                merged.append(f"{key},{answer},{answer},{answer}")
            if group == "clear":
                codes.append(f"{key},mock,{key},sample,200")
                votes.append(f"{key},{answer}")
            events.append(
                dict(
                    key=key,
                    state="ok",
                    result=dict(
                        answer=answer,
                        reason="Example.",
                        details_found=[],
                        only_names_the_record=False,
                    ),
                    hash=judge.digest(
                        [judge.MODEL, judge.PROMPT.format(**row), schema]
                    ),
                )
            )
    with TemporaryDirectory(dir=judge.OUT) as tmp:
        folder = Path(tmp)
        for name, lines in [
            ("part3_merged.csv", merged),
            ("part5_codes.csv", codes),
            ("part5.csv", votes),
            ("ledger.jsonl", list(map(json.dumps, events))),
        ]:
            (folder / name).write_text("\n".join(lines))
        monkeypatch.setattr(sys, "argv", ["score", str(folder)])
        monkeypatch.setattr(score, "OUT", folder)
        monkeypatch.setattr(score, "collect", lambda: rows)
        monkeypatch.setattr(score, "population", lambda: pop)
        original = score.human_files
        monkeypatch.setattr(
            score, "human_files", lambda path, data: original(path, data, folder)
        )
        score.main()
        text = (folder / "REPORT.md").read_text()
        assert "Use the hybrid" in text and "| Overall | Hybrid" in text
        events.pop()
        (folder / "ledger.jsonl").write_text("\n".join(map(json.dumps, events)))
        monkeypatch.setattr(
            score, "human_files", lambda *args: pytest.fail("Early human read")
        )
        with pytest.raises(ValueError, match="locked"):
            score.main()


def test_api_stop():
    create = AsyncMock(side_effect=RuntimeError("credit error"))
    engine = judge.AnthropicEngine(
        judge.MODEL,
        client=judge.SingleRequest(
            SimpleNamespace(messages=SimpleNamespace(create=create))
        ),
    )
    with TemporaryDirectory(dir=judge.OUT) as tmp, (Path(tmp) / "log").open("a+") as f:
        with pytest.raises(RuntimeError, match="API stopped"):
            asyncio.run(judge.ask(engine, f, [], "key", "r", "m"))
        assert create.call_count == 1
        with pytest.raises(RuntimeError, match="Ledger stopped"):
            judge.load(f)
