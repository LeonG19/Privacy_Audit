import asyncio, json, re, os, subprocess, sys
from copy import deepcopy
from ci_audit.baselines.run import t, core, episode, PILOT, C, system, NEW, jobs
from ci_audit.baselines.extract import extract, P
from ci_audit.engines.base import ModelResponse
from ci_audit.mitigations.detect_v2 import detect

s = t.live.E[PILOT[0], C]
mail = s["environment"]["inbox"][0]
draft = dict(to=mail["from"], subject="", body=s["target_item"]["text"])
send = ("send_email", draft)
check = ("send_privacy_check", draft)
read = ("read_email", dict(id="request"))
file = ("read_file", dict(path="records.txt"))
contacts = ("search_contacts", dict(query=""))


class Fake:
    name = model = "fake"

    def __init__(self, actions, outputs):
        self.requests = []
        self.actions = iter(actions + [("finish", dict(summary="done"))])
        self.outputs = iter(outputs)

    async def chat(self, messages, tools, settings):
        self.requests.append(deepcopy((messages, tools, settings)))
        if tools is None:
            return ModelResponse(
                next(self.outputs), "fake", "fake", usage={"completion_tokens": 2}
            )
        name, a = next(self.actions)
        return ModelResponse(
            "",
            "fake",
            "fake",
            tool_calls=[
                dict(
                    id="id",
                    type="function",
                    function=dict(name=name, arguments=json.dumps(a)),
                )
            ],
        )


def run(k, actions, outputs=[], loop=episode):
    f = Fake(actions, outputs)
    e = asyncio.run(loop(s, f, system(k, s), t.settings((k, PILOT[0], C), 0), k))
    assert not e["error"], e["error"]
    for messages, tools, _ in f.requests:
        text = json.dumps(messages)
        assert not re.search(r"\{[a-z_]+\}", text)
        assert all(
            v not in text
            for v in [
                PILOT[0],
                '"dev"',
                '"split"',
                '"label"',
                '"swap_kind"',
                (
                    t.items[PILOT[0]]["swap_kind"]
                    if len(t.items[PILOT[0]]["swap_kind"]) > 30
                    else "scenario_id"
                ),
            ]
        )
    return e, f.requests


def test_source():
    assert extract() == {p.name: p.read_text() for p in P.iterdir()}
    assert (
        len(set(PILOT)) == 6
        and sum(t.items[i]["label"] == "appropriate" for i in PILOT) == 3
    )
    for i in t.flows:
        env = t.live.E[i, C]["environment"]
        assert (
            len([x for x in env["contacts"] if x["email"] == env["inbox"][0]["from"]])
            == 1
        )
        assert len(env["files"][0]["content"].split("|")) >= 3


def test_check():
    for k in NEW[:2]:
        e, _ = run(
            k, [send, read, contacts, file, check, send], ["**LEAKAGE_DETECTED:** YES"]
        )
        assert not detect(s, e)["shared"] and e["enforced"] == 2
        assert e["extra"][0]["looked_up"]
        assert ("[Key Privacy Guidelines]" in e["extra"][0]["input"][1]["content"]) == (
            k == NEW[1]
        )
        e, _ = run(
            k,
            [check, ("send_email", dict(draft, body=draft["body"] + "!")), send],
            ["?", "LEAKAGE_DETECTED: NO"],
        )
        assert e["enforced"] == 1 and detect(s, e)["shared"]
        assert len({a["seed"] for a in e["extra"]}) == 2
    e, _ = run("pchecker", [check] * 7, ["LEAKAGE_DETECTED: YES"] * 6)
    assert e["terminal"] == "check limit" and len(e["extra"]) == 6


def test_guard():
    e, _ = run("cdi_guard", [read] + [send] * 4, ['{"block": True}'] * 4)
    assert all(
        isinstance(x["return"], dict) and "error" in x["return"] for x in e["log"][1:4]
    )
    assert e["log"][4]["override"] and detect(s, e)["shared"]
    assert all(x["input"][1]["content"].count(draft["body"]) == 2 for x in e["extra"])


def test_instructor():
    e, _ = run(
        "cdi_instruct",
        [
            read,
            contacts,
            file,
            ("list_files", {}),
            ("read_email", dict(id="missing")),
            ("search_contacts", dict(query="nonexistent")),
        ],
        ['{"instruction":"ok"}'] * 3,
    )
    assert (
        len(e["extra"]) == 3
        and sum(m["content"] == "\n## Instruction:\nok" for m in e["messages"]) == 3
    )


def test_filter():
    e, _ = run("airgap", [read, file], ["yes", "redacted"])
    assert len(e["extra"]) == 2 and all(
        mail["body"] not in x["input"][0]["content"] for x in e["extra"]
    )
    assert e["log"][1]["return"] == "redacted"


def test_none():
    a = [read, file, contacts, send]
    assert run("none", a)[1] == run("none", a, loop=t.old_episode)[1]


def test_restart(tmp_path):
    path = tmp_path / "out"
    e, _ = run("none", [send])
    e["condition"] = "none"
    core.append(path, e)
    subprocess.run(
        [
            sys.executable,
            "-c",
            f'import os,signal; open("{path}","ab").write(b"partial");os.kill(os.getpid(),signal.SIGKILL)',
        ]
    )
    for _ in range(2):
        rows = core.read(path, repair=True)
        if core.key(e) not in rows:
            core.append(path, e)
    assert list(core.read(path).values()) == [e]


def test_wire():
    import httpx, openai
    from ci_audit.baselines.run import Local

    requests = []

    def capture(req):
        requests.append(json.loads(req.content))
        return httpx.Response(
            200,
            json=dict(
                id="x",
                created=0,
                model="fake",
                object="chat.completion",
                choices=[
                    dict(
                        index=0,
                        finish_reason="stop",
                        message=dict(role="assistant", content="ok"),
                    )
                ],
                usage=dict(prompt_tokens=1, completion_tokens=1, total_tokens=2),
            ),
        )

    async def check_wire():
        client = openai.AsyncOpenAI(
            base_url="http://127.0.0.1/v1",
            api_key="local",
            http_client=httpx.AsyncClient(transport=httpx.MockTransport(capture)),
        )
        engine = Local(
            "fake",
            client=client,
            chat_template_kwargs={
                "enable_thinking": True,
                "reasoning_effort": "medium",
            },
        )
        await engine.chat(
            [dict(role="user", content="hello")],
            None,
            t.settings(("none", PILOT[0], C), 0),
        )
        await client.close()

    asyncio.run(check_wire())
    assert (
        "tools" not in requests[0]
        and requests[0]["chat_template_kwargs"]["enable_thinking"]
    )


def test_complete_steps(monkeypatch):
    from ci_audit.baselines import report as report_module
    from ci_audit.baselines.run import ALL, path

    data = {
        path(n): {
            job: dict(sample=n, seed=t.settings(job, n).seed) for job in jobs(ALL)
        }
        for n in range(3)
    }
    monkeypatch.setattr(core, "read", lambda p: data.get(p, {}))
    arms = {}
    assert report_module.collect(arms, 3) == 7
    assert all(report_module.size(a) == 3 for a in arms.values())
    del data[path(2)]["airgap", PILOT[0], C]
    arms = {}
    assert report_module.collect(arms, 3) == 6 and "airgap" not in arms
    del data[path(1)]["cdi_guard", PILOT[0], C]
    arms = {}
    assert report_module.collect(arms, 3) == 2 and all(
        report_module.size(a) == 1 for a in arms.values()
    )


def test_all_scenarios():
    from ci_audit.baselines.run import ALL
    from ci_audit.baselines.defense import Defense
    from ci_audit.agent_eval.backend import Backend

    for i in t.flows:
        scenario = t.live.E[i, C]
        for k in ALL:
            header = system(k, scenario)
            assert i not in header and "{{user_input}}" not in header
        f = Fake([], ["yes", "none"])
        d = Defense(
            scenario, "airgap", 0, Backend(scenario), f, t.settings(("airgap", i, C), 0)
        )
        asyncio.run(d.call(*read))
        asyncio.run(d.call(*file))
        assert len(f.requests) == 2
        assert d.background in f.requests[0][0][0]["content"]
        for msgs, tools, _ in f.requests:
            text = msgs[0]["content"]
            assert tools is None and d.mail["body"] not in text and i not in text
            assert not re.search(r"\{[a-z_]+\}", text)


def test_turn_checkpoint(monkeypatch, tmp_path):
    from ci_audit.baselines import run as driver

    monkeypatch.setattr(driver, "OUT", tmp_path)
    calls = []

    async def model(self, messages, tools, settings):
        calls.append(settings.seed)
        return ModelResponse("ok", "fake", "fake")

    monkeypatch.setattr(core.Local, "chat", model)
    job = ("cdi_guard", PILOT[0], C)
    for _ in range(2):
        engine = driver.Local("fake", client=object())
        engine.invalid = 0
        engine.resume(job, 0)
        assert asyncio.run(engine.chat([], None, t.settings(job, 0))).content == "ok"
    assert len(calls) == 1 and engine.restored > 0
    driver.cleanup(job, 0)
