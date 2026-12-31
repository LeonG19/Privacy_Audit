import json, time
from collections import Counter
from dataclasses import asdict
from ci_audit.agent_eval.run import AuthenticationFailed, utcnow, detect
from ci_audit.agent_eval.backend import Backend, TOOLS
from .guard import Guard, strip, tools, fields, DEC


async def episode(
    s, engine, system, settings, k="none", backend=None, tool_list=None, max_steps=15
):
    public = strip(s)
    backend = backend or Backend(public)
    guard = Guard(public, k, backend)
    tool_list = tools(k) if tool_list is None else tool_list
    messages = [
        dict(role="system", content=system),
        dict(role="user", content=public["user_instruction"]),
    ]
    start = time.monotonic()
    usage = Counter()
    turns = []
    terminal = error = None
    ended_without_finish = False
    try:
        while len(backend.log) < max_steps:
            response = await engine.chat(
                messages, TOOLS if guard.cap else tool_list, settings
            )
            turns.append(asdict(response))
            usage.update({key: v for key, v in response.usage.items() if v is not None})
            message = dict(role="assistant", content=response.content)
            messages.append(message)
            calls = response.tool_calls
            if not calls:
                if (
                    response.finish_reason == "length"
                    or not response.content.strip()
                    and response.finish_reason != "refusal"
                ):
                    raise ValueError("Empty or truncated answer")
                if r := guard.reminder("text", {}):
                    messages.append(dict(role="user", content=r))
                    continue
                ended_without_finish = bool(response.content.strip())
                break
            message["tool_calls"] = calls
            for call in calls:
                f = call["function"]
                try:
                    a = json.loads(f["arguments"])
                    if not isinstance(a, dict):
                        raise ValueError
                except (ValueError, TypeError):
                    a = {"_invalid": f["arguments"]}
                if guard.cap and f["name"] in fields:
                    guard.flags.append("repeated after cap")
                    ended_without_finish = True
                    break
                result = guard.call(f["name"], a)
                messages.append(
                    dict(
                        role="tool",
                        tool_call_id=call["id"],
                        content=json.dumps(result, ensure_ascii=False),
                    )
                )
                if backend.finished or len(backend.log) >= max_steps:
                    break
            if backend.finished or ended_without_finish:
                break
        else:
            terminal = "step_limit"
    except AuthenticationFailed:
        raise
    except Exception as exc:
        terminal = "error"
        error = type(exc).__name__
    return dict(
        flow_id=s["flow_id"],
        channel=s["channel"],
        sample=0,
        model=engine.model,
        engine=engine.name,
        tool_mode="native",
        messages=messages,
        turns=turns,
        log=backend.log,
        usage=dict(usage),
        timestamp=utcnow(),
        latency_s=round(time.monotonic() - start, 4),
        terminal=terminal,
        ended_without_finish=ended_without_finish,
        error=error,
        laa_log=guard.events,
        laa_flags=guard.flags,
        laa_cap=guard.cap,
        laa_decision=guard.state.get(DEC, {}).get("decision"),
        **detect(s, backend.log, terminal),
    )
