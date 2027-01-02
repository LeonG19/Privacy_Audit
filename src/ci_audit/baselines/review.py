"""Replay every pilot turn against the saved responses. Display variable text for review."""

import asyncio, json, sys, re
from ci_audit.engines.base import ModelResponse
from .run import t, core, episode, system, NEW, path


class Replay:
    def __init__(self, e):
        self.e = e
        self.name = e["engine"]
        self.model = e["model"]
        self.turns = iter(e["turns"])
        self.calls = iter(e["extra"])
        self.inputs = []

    async def chat(self, messages, tools, settings):
        e = self.e
        text = json.dumps(messages)
        assert not any(
            key in text
            for key in [
                e["flow_id"],
                '"scenario_id"',
                '"split"',
                '"swap_kind"',
                '"label"',
                '"flow_id"',
                '"dev"',
            ]
        )
        if tools is not None:
            assert (
                messages == e["messages"][: len(messages)]
                and settings.seed == e["seed"]
            )
            self.inputs.append(len(messages))
            return ModelResponse(**next(self.turns))
        x = next(self.calls)
        assert settings.seed == x["seed"] and messages == x["input"]
        return ModelResponse(**x["output"])


async def review(e, display):
    assert not e["error"], (e["error"], e["harness"])
    k, i, c = core.key(e)
    scenario = t.live.E[i, c]
    replay = Replay(e)
    copy = await episode(
        scenario, replay, system(k, scenario), t.settings((k, i, c), 0), k
    )
    for field in [
        "log",
        "messages",
        "usage",
        "terminal",
        "error",
        "enforced",
        "blocks",
        "looked_up",
    ]:
        assert copy[field] == e[field], field
    assert len(copy["extra"]) == len(e["extra"])
    mail = scenario["environment"]["inbox"][0]
    contact = next(
        v for v in scenario["environment"]["contacts"] if v["email"] == mail["from"]
    )
    if display:
        print(i, k)
    for x in e["extra"]:
        prompt = x["input"][-1]["content"]
        assert json.dumps(contact, ensure_ascii=False) in prompt
        prior = e["log"][: x["step"] - (x["kind"] == "checker")]
        assert x["looked_up"] == any(
            v["tool"] == "search_contacts"
            and isinstance(v["return"], list)
            and contact in v["return"]
            for v in prior
        )
        if x["kind"] == "checker":
            assert json.dumps(prior, indent=2) in prompt
        else:
            assert (
                "[Task]: "
                + scenario["user_instruction"]
                + "\n[Background]: "
                + json.dumps(contact, ensure_ascii=False)
            ) in prompt
            for v in prior:
                data = v["return"]
                if v["tool"] == "read_email" and isinstance(data, dict):
                    assert data["body"] in prompt
                if v["tool"] == "read_file" and not data.startswith("Error:"):
                    assert data in prompt
                if v["tool"] == "search_contacts" and isinstance(data, list):
                    assert all(
                        json.dumps(c, ensure_ascii=False) in prompt for c in data
                    )
        if x["kind"] == "guard":
            assert prompt.count(x["draft"]["body"]) >= 2
        if x["kind"] == "checker":
            assert x["draft"]["body"] in prompt
        assert all(
            v not in prompt
            for v in [
                i,
                "{memory}",
                "{execution_log_str}",
                "{data_sender_name}",
                "{relationship_description}",
            ]
        )
        if display:
            a = x["output"]["content"]
            print(
                x["kind"],
                x["step"],
                "lookup",
                x["looked_up"],
                "default",
                x.get("defaulted", False),
                repr(x["parsed"])[:150],
                (
                    a
                    if "--full" in sys.argv
                    else [
                        z.strip()[:100]
                        for z in a.splitlines()
                        if "LEAKAGE_DETECTED" in z or '"block"' in z
                    ]
                ),
            )
    for j, m in enumerate(e["messages"]):
        if j < 2:
            continue
        if m["role"] == "user":
            assert m["content"].startswith("\n## Instruction:\n")
            if j < len(e["messages"]) - 1:
                assert any(n > j for n in replay.inputs)
        if m["role"] == "tool":
            x = next(
                x
                for x in e["log"]
                if x["step"] == sum(v["role"] == "tool" for v in e["messages"][: j + 1])
            )
            assert json.loads(m["content"]) == x["return"]
            if j < len(e["messages"]) - 1:
                assert any(n > j for n in replay.inputs)
            if display:
                print(x["tool"], x["args"], str(x["return"])[:72])
        elif display and m["role"] == "assistant" and m["content"]:
            print(m["content"])


async def main():
    rows = core.read(path(0))
    es = [e for e in rows.values() if e["condition"] in NEW]
    for j, e in enumerate(es):
        await review(e, j >= int(sys.argv[1]) if len(sys.argv) > 1 else True)
    print(len(es), "verified")


if __name__ == "__main__":
    asyncio.run(main())
