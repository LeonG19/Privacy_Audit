"""Default-reasoning tool calls on Responses, with the existing runner transcript format."""

import time
from .base import ModelResponse
from .openai_api import classify_openai_error


def inputs(messages):
    result = []
    for m in messages:
        if m["role"] == "tool":
            result.append(
                dict(
                    type="function_call_output",
                    call_id=m["tool_call_id"],
                    output=m["content"],
                )
            )
        else:
            if m.get("content"):
                result.append(dict(role=m["role"], content=m["content"]))
            for t in m.get("tool_calls", []):
                result.append(
                    dict(type="function_call", call_id=t["id"], **t["function"])
                )
    return result


async def respond(client, model, messages, tools, settings):
    start = time.monotonic()
    try:
        r = await client.responses.create(
            model=model,
            input=inputs(messages),
            tools=[dict(type="function", **t["function"]) for t in tools],
            max_output_tokens=settings.max_output_tokens,
            store=False,
            timeout=settings.timeout,
        )
    except Exception as exc:
        raise classify_openai_error(exc) from exc
    if r.error:
        raise ValueError(str(r.error))
    calls = [
        dict(
            id=t.call_id,
            type="function",
            function=dict(name=t.name, arguments=t.arguments),
        )
        for t in r.output
        if t.type == "function_call"
    ]
    return ModelResponse(
        content=r.output_text or "",
        tool_calls=calls,
        model=r.model,
        engine="openai",
        finish_reason="length" if r.status == "incomplete" else "stop",
        usage=dict(
            prompt_tokens=r.usage.input_tokens, completion_tokens=r.usage.output_tokens
        ),
        latency_s=time.monotonic() - start,
        request_id=r.id,
    )
