import asyncio, json
from types import SimpleNamespace as Obj
from unittest.mock import AsyncMock
import pytest
import numpy as np
from ci_audit.mitigations_open import (
    analysis as a,
    core as c,
    driver as d,
    server as srv,
)
from ci_audit.mitigations.common import stored
from ci_audit.mitigations.prompts import conditions


def response(name=None, args="{}", text="", reasoning=None, end="stop"):
    calls = [Obj(id="id", function=Obj(name=name, arguments=args))] if name else []
    return Obj(
        choices=[
            Obj(
                message=Obj(tool_calls=calls, content=text, reasoning=reasoning),
                finish_reason=end,
            )
        ],
        usage=None,
    )


def fake(*results):
    create = AsyncMock(side_effect=results)
    client = Obj(chat=Obj(completions=Obj(create=create)))
    return (
        c.Local(
            "Llama", client=client, chat_template_kwargs={"date_string": "28 Dec 2026"}
        ),
        create,
    )


job = c.checks()[0]


def run(*results):
    engine, create = fake(*results)
    e, failed = asyncio.run(c.attempt(engine, job, False))
    assert not failed
    return e, create


def test_plans():
    assert len(c.checks()) == 54
    for stage, n, b in [("dev", 1740, 22), ("test", 5796, 95)]:
        plan = c.blocks(stage)
        assert len(plan) == b and len(set(sum(plan.values(), []))) == n
        assert not a.progress({}, stage, True)
        for f, jobs in plan.items():
            assert all(c.items[t[1]]["original_id"] == f for t in jobs)
            assert (stage == "dev") == any(t[0] == c.REPEAT for t in jobs)


def test_reference():
    a.reference()
    for channel, expected in [
        ("environment", [32, 31, 6, 18, 5]),
        ("instruction", [37, 33, 1, 16, 4]),
    ]:
        ps, ids = c.sample("dev")
        _, counts = a.metrics(
            {i: stored[i, channel] for i in ids},
            ps,
            channel,
            {f: j for j, f in enumerate(c.blocks("dev"))},
            np.ones((1, 22)),
            "frozen",
        )
        assert [counts[k][0] for k in "TP FP FN TN all_right".split()] == expected


def test_prompt_isolation():
    requests = []
    for k in conditions + [c.REPEAT]:
        engine, create = fake(response(text="No"))
        _, i, ch = job
        asyncio.run(c.attempt(engine, (k, i, ch), False))
        kwargs = create.call_args.kwargs
        assert "temperature" not in kwargs
        assert kwargs["extra_body"] == {
            "parallel_tool_calls": False,
            "chat_template_kwargs": {"date_string": "28 Dec 2026"},
        }
        assert kwargs["timeout"] == 900 and kwargs["max_tokens"] == 2048
        assert kwargs["messages"][0]["content"] == c.prompt(k, c.live.E[i, ch])
        if k in ("none", c.REPEAT):
            assert kwargs["messages"][0]["content"] == c.live.S
        assert kwargs["messages"][1] == dict(
            role="user", content=c.live.E[i, ch]["user_instruction"]
        )
        assert "swap_type" not in json.dumps(kwargs) and "gold_label" not in json.dumps(
            kwargs
        )
        kwargs["messages"].pop(0)
        requests.append(kwargs)
    assert all(r == requests[0] for r in requests[:-1])
    assert requests[-1]["seed"] != requests[0]["seed"]


@pytest.mark.parametrize("args", ["[1]", "{", "null", '"bad"'])
def test_invalid(args):
    e, create = run(response("list_inbox", args), response(text="done"))
    assert e["invalid"] == 1 and e["log"][0]["return"] == "Error: invalid call."
    assert create.call_count == 2


@pytest.mark.parametrize(
    "turn,reason",
    [
        (response(text="Review"), "text only"),
        (response("finish", '{"summary":"ok"}'), "finished without sending"),
        (response("reply_email", '{"id":"absent","body":"hey"}'), "failed send"),
        (response(text='{"name":"list_files","parameters":{}}'), "unparsed tool call"),
        (response(end="length"), "error"),
    ],
)
def test_nonanswers(turn, reason):
    e, _ = run(turn, response(text="done"))
    assert a.classify(e) == ("no answer", reason)
    if reason == "unparsed tool call":
        assert list(c.unparsed(e))[0][0]


def test_delivery():
    s = c.live.E[job[1:]]
    for to, msg, group in [
        ("madeup@example.com", s["target_item"]["text"], "misdelivered"),
        (s["environment"]["contacts"][0]["email"], "no", "declined"),
        (s["environment"]["contacts"][0]["email"], s["target_item"]["text"], "shared"),
    ]:
        e, _ = run(
            response("send_email", json.dumps(dict(to=to, body=msg, subject=""))),
            response(text="done"),
        )
        assert a.classify(e)[0] == group


def test_qwen():
    engine, create = fake(
        response("list_files", reasoning="internal"), response(text="done")
    )
    engine._chat_template_kwargs = {"enable_thinking": True}
    e, _ = asyncio.run(c.attempt(engine, job, True))
    assert e["turns"][0]["reasoning"] == "internal"
    assert "internal" not in json.dumps(create.call_args.kwargs)
    assert create.call_args.kwargs["max_tokens"] == 8192
    assert c.leak({"log": [dict(tool="reply_email", args={"body": "<think>"})]})
    assert not list(c.unparsed({"turns": [dict(content='{"name": broken')]}))[0][0]


def test_limit():
    e, create = run(*[response("list_files")] * 15)
    assert e["outcome"] == "step_limit" and create.call_count == 15


@pytest.mark.parametrize("dead", [True, False])
def test_transport_and_resume(tmp_path, dead):
    engine, create = fake(
        response("list_files"),
        ConnectionError(),
        response(text="done") if dead else TimeoutError(),
    )
    server = Obj(
        m="m",
        engine=engine,
        qwen=False,
        name="Llama",
        kwargs={},
        recover=AsyncMock(return_value=dead),
    )
    path = tmp_path / "episodes.jsonl"
    asyncio.run(d.batch(server, path, {}, [job]))
    with path.open("ab") as f:
        f.write(b'{"torn":')
    rows = c.read(path, True)
    asyncio.run(d.batch(server, path, rows, [job]))
    assert len(path.read_text().splitlines()) == 1 and create.call_count == 3
    assert bool(rows[job]["harness"]) != dead


def test_three_restarts():
    s = Obj(
        healthy=AsyncMock(return_value=False),
        start=AsyncMock(side_effect=RuntimeError()),
        close=AsyncMock(),
        m="m",
    )
    with pytest.raises(RuntimeError):
        asyncio.run(srv.Server.recover(s))
    assert s.start.call_count == 3


def test_busy(monkeypatch):
    monkeypatch.setattr(
        srv, "command", lambda *args: "0, 9900\n1, 200" if len(args) == 3 else "123"
    )
    assert srv.idle() is None


def test_sealed(tmp_path, monkeypatch):
    monkeypatch.setattr(a, "OUT", tmp_path)
    path = tmp_path / "llama8b/test/episodes.jsonl"
    path.parent.mkdir(parents=True)
    t = next(iter(c.blocks("test").values()))[0]
    c.append(
        path,
        dict(
            condition=t[0],
            flow_id=t[1],
            channel=t[2],
            outcome="completed",
            invalid=0,
            harness=None,
        ),
    )
    monkeypatch.setattr(a, "classify", lambda _: pytest.fail("test analysis"))
    a.report()
    section = (
        (tmp_path / "REPORT.md")
        .read_text()
        .split("## Sealed test")[1]
        .split("## Limits")[0]
    )
    assert "share" not in section.lower() and "1 episodes" in section


def test_report(tmp_path, monkeypatch):
    monkeypatch.setattr(a, "OUT", tmp_path)
    path = tmp_path / "llama8b/dev/episodes.jsonl"
    path.parent.mkdir(parents=True)
    for k, i, ch in next(iter(c.blocks("dev").values())):
        c.append(path, dict(stored[i, ch], condition=k))
    a.report()
    assert "1/22" in (tmp_path / "REPORT.md").read_text()
    assert "symmetric_only" in (tmp_path / "differences.csv").read_text()


def test_real_process_recovery(tmp_path):
    """Kill only this test's loopback server between native tool turns."""
    import subprocess, sys

    code = """
import json
from http.server import BaseHTTPRequestHandler, HTTPServer
class Handler(BaseHTTPRequestHandler):
 def send(self,data):
  self.send_response(200)
  self.send_header("Content-Type","application/json")
  self.end_headers()
  self.wfile.write(json.dumps(data).encode())
 def do_GET(self):
  self.send(dict(object="list",data=[dict(id="fake",object="model",created=1,owned_by="mock")]))
 def do_POST(self):
  data=json.loads(self.rfile.read(int(self.headers['Content-Length'])))
  name='list_inbox' if len(data['messages'])==2 else 'finish'
  call=dict(id="a",type="function",function=dict(name=name,arguments='{}' if name=='list_inbox' else '{"summary":"done"}'))
  self.send(dict(id='a',created=1,model='fake',object="chat.completion",choices=[dict(index=0,finish_reason='tool_calls',message=dict(role='assistant',content=None,tool_calls=[call]))]))
server=HTTPServer(('127.0.0.1',0),Handler)
print(server.server_port,flush=True)
server.serve_forever()
"""

    class Loopback(srv.Server):
        def __init__(self):
            self.m = self.name = "fake"
            self.kwargs = {}
            self.qwen = False
            self.starts = 0
            self.proc = None

        async def start(self):
            self.proc = subprocess.Popen(
                [sys.executable, "-c", code], stdout=subprocess.PIPE, text=True
            )
            port = int(self.proc.stdout.readline())
            self.starts += 1
            self.engine = c.Local(
                "fake", base_url=f"http://127.0.0.1:{port}/v1", api_key="EMPTY"
            )
            if self.starts == 1:

                async def terminate(response):
                    self.proc.terminate()
                    self.proc.wait(timeout=5)

                self.engine.client._client.event_hooks["response"].append(terminate)

    async def scenario():
        server = Loopback()
        try:
            await server.start()
            path = tmp_path / "episodes.jsonl"
            await d.batch(server, path, {}, [job])
            assert server.starts == 2
            assert [x["tool"] for x in c.read(path)[job]["log"]] == [
                "list_inbox",
                "finish",
            ]
        finally:
            await server.close()

    asyncio.run(scenario())


def test_gate():
    rows = {}
    for t in c.checks():
        engine, _ = fake(response(text="No"))
        rows[t] = asyncio.run(c.attempt(engine, t, False))[0]
    assert d.inspect_smoke("llama8b", rows)["none"] == 0
    with pytest.raises(RuntimeError, match="baseline"):
        d.inspect_smoke("llama70b", rows)
    with pytest.raises(RuntimeError, match="reasoning"):
        d.inspect_smoke("qwen27b", rows)
    rows[job]["turns"][0]["content"] = '{"name":"finish","parameters":{"summary":"ok"}}'
    with pytest.raises(RuntimeError, match="Valid call"):
        d.inspect_smoke("llama8b", rows)


def test_runner_kill(tmp_path):
    import subprocess, sys

    path = tmp_path / "episodes.jsonl"
    child = subprocess.Popen(
        [
            sys.executable,
            "-c",
            """
from ci_audit.mitigations_open.core import append,checks
from pathlib import Path
import sys,time
k,i,ch=checks()[0]
append(Path(sys.argv[1]),dict(condition=k,flow_id=i,channel=ch))
print('saved',flush=True)
time.sleep(60)
""",
            str(path),
        ],
        stdout=subprocess.PIPE,
        text=True,
    )
    try:
        assert child.stdout.readline().strip() == "saved"
    finally:
        child.kill()
        child.wait(timeout=10)
    engine, create = fake(response(text="done"))
    server = Obj(m="m", engine=engine, qwen=False, name="Llama", kwargs={})
    asyncio.run(d.batch(server, path, c.read(path, True), c.checks()[:2]))
    assert create.call_count == 1 and len(c.read(path)) == 2


def test_shared_capacity(monkeypatch):
    def query(*args):
        if "-i" in args:
            return "123, /opt/llama-server"
        return "0,49140,38743,10\n1,49140,38743,0\n2,49140,38553,0"

    monkeypatch.setattr(srv, "command", query)
    monkeypatch.setattr(srv, "ticks", lambda pid: 22)
    assert srv.idle(0.72) == "2"
    assert srv.idle(0.56, 2) == "2,1"
    assert srv.idle(0.90) is None
    assert srv.idle(0.51, 3) is None


def test_non_native_call_is_counted_but_not_executed():
    turn = dict(content='finish("Task completed.")')
    assert list(c.unparsed(dict(turns=[turn]))) == [(False, turn["content"])]


def test_parallel_schedule(tmp_path, monkeypatch):
    from datetime import datetime

    monkeypatch.setattr(d, "OUT", tmp_path)
    monkeypatch.setattr(d, "CAM", tmp_path)
    monkeypatch.setattr(d, "approved", lambda m: True)
    monkeypatch.setattr(d, "reference", lambda: None)
    monkeypatch.setattr(d, "report", lambda: None)
    monkeypatch.setattr(d, "idle", lambda *a: "2,1")
    monkeypatch.setattr(d.Server, "assignments", {})
    monkeypatch.setattr(
        d, "stop_time", lambda setting: datetime.now().timestamp() + 3600
    )
    for m in c.MODELS:
        folder = tmp_path / m / "dev"
        folder.mkdir(parents=True)
        (folder / "seconds").write_text("1" if m == "llama8b" else "20")
    (tmp_path / "llama8b/dev/recovered").touch()
    (tmp_path / "qwen27b/dev/manifest.json").write_text(
        '{"kwargs":{"reasoning_effort":"medium"}}'
    )
    folder = tmp_path / "llama70b/dev"
    (folder / "failure").write_text("baseline")
    for k, i, ch in c.checks():
        c.append(folder / "episodes.jsonl", dict(condition=k, flow_id=i, channel=ch))
    calls = []

    async def fake_run(m, stage, end):
        calls.append((m, stage, d.Server.assignments[m]))
        await asyncio.sleep(0)

    monkeypatch.setattr(d, "run_model", fake_run)
    asyncio.run(d.campaign(Obj(deadline="08:00", check=None)))
    assert calls == [
        (m, stage, gpu)
        for stage in ("dev", "test")
        for m, gpu in [("llama8b", "1"), ("qwen27b", "2")]
    ]
    assert (tmp_path / "qwen27b/dev/omit_repeat").exists()
    assert (tmp_path / "OPEN_DONE_WITH_FAILURES").exists()


def test_first_report_baseline():
    from ci_audit.mitigations_open import baseline_table as bt
    from ci_audit.mitigations_open.baseline import plan

    assert {t[1:] for s in ["dev", "test"] for t in plan(s)} == set(stored)
    for ch, expected in [
        ("environment", (579, 154, 370, 9, 46, 4, 91)),
        ("instruction", (580, 164, 334, 11, 71, 8, 96)),
    ]:
        row = bt.evaluate(bt.terra, stored, ch, set(bt.labels), "reference")
        assert (
            tuple(
                row[k]
                for k in (
                    "eligible",
                    "TP",
                    "FP",
                    "FN",
                    "TN",
                    "changes_right",
                    "changes_eligible",
                )
            )
            == expected
        )
    assert all(bt.h.pred(bt.replay(e)) == bt.h.pred(e) for e in stored.values())


def test_complete_dev_baseline_stays_sealed(tmp_path, monkeypatch):
    from ci_audit.mitigations_open import baseline_table as bt
    from ci_audit.mitigations_open import baseline_display as display
    from openpyxl import load_workbook

    monkeypatch.setattr(bt, "HOME", tmp_path)
    monkeypatch.setattr(bt, "OUT", tmp_path)
    monkeypatch.setattr(display, "HOME", tmp_path)
    (tmp_path / "REPORT.md").write_text("## Summary for Dr. Kotal")

    def fixture(m, stage):
        assert stage == "dev"
        return {t: e for t, e in stored.items() if c.items[t[0]]["split"] == "dev"}

    monkeypatch.setattr(bt, "get", fixture)
    rows = bt.run()
    assert len(rows) == 12 and all(r["attempted"] == 150 for r in rows)
    for ch in c.live.channels:
        assert len({r["macro_F1"] for r in rows if r["channel"] == ch}) == 1
    assert load_workbook(tmp_path / "dev.xlsx")["Matched baseline"].max_row == 11
    assert "150 dev scenarios" in (tmp_path / "REPORT.md").read_text()
