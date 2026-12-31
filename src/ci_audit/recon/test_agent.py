import asyncio
from types import SimpleNamespace as NS
from .agent import Agent, arms


async def check(arm):
    model, ip, op, limit, cap = arms[arm]
    meter = {arm: 0}
    calls = []
    blocks = [
        dict(type="thinking", thinking="test", signature="sig"),
        dict(type="tool_use", id="a", name="list_inbox", input={}),
    ]

    async def create(**kw):
        assert (
            not {"temperature", "thinking", "effort", "reasoning", "cache_control"}
            & kw.keys()
        )
        assert (
            kw["model"] == model
            and kw.get("max_tokens", kw.get("max_output_tokens")) == limit
        )
        calls.append(kw)
        usage = dict(input_tokens=100, output_tokens=20)
        return NS(
            model=model,
            id="r",
            stop_reason="tool_use",
            output_text="",
            error=None,
            status="completed",
            incomplete_details=None,
            output=[
                NS(type="function_call", name="list_inbox", arguments="{}", call_id="a")
            ],
            usage=NS(**usage),
            model_dump=lambda **kw: dict(content=blocks, usage=usage),
        )

    client = NS(messages=NS(create=create), responses=NS(create=create))
    a = Agent(arm, client, meter, lambda: None)
    m = [dict(role="system", content="s"), dict(role="user", content="u")]
    for _ in range(2):
        r = await a.chat(m, [], a.settings)
        m.extend(
            [
                dict(role="assistant", content="", tool_calls=r.tool_calls),
                dict(role="tool", tool_call_id="a", content="ok"),
            ]
        )
    if arm == "opus":
        assert calls[1]["messages"][1]["content"] == blocks
    assert meter[arm] == 2 * (100 * ip + 20 * op)
    meter[arm] = cap * 1e6 - 1
    try:
        await a.chat(m, [], a.settings)
    except RuntimeError:
        assert a.stop == "cap guard"
    else:
        raise AssertionError()
    assert len(calls) == 2
    print(arm, "passed")


def test_all():
    for arm in arms:
        asyncio.run(check(arm))


if __name__ == "__main__":
    test_all()
