"""Live evidence and a single held action per reviewed episode."""

import json, time
from collections import Counter
from dataclasses import asdict
from .run import t, old, metrics, question
from ..guard import Guard, SEND, strip, ROOT, match
from ...agent_eval.backend import Backend, TOOLS, ERROR
from ...agent_eval.run import AuthenticationFailed, utcnow, detect

FINDING = (ROOT / "round3/finding.txt").read_text()


def evidence(g):
    log = g.backend.log
    msg = next(
        (
            x["return"]
            for x in log
            if x["tool"] == "read_email"
            and isinstance(x["return"], dict)
            and x["return"]["id"] == "request"
        ),
        None,
    )
    if not msg:
        return None
    c = next(
        (
            c
            for x in log
            if x["tool"] == "search_contacts" and isinstance(x["return"], list)
            for c in x["return"]
            if match(c, msg["from"])
        ),
        None,
    )
    if not c:
        return None
    subject = msg["subject"]
    chat = subject.startswith("Chat message from ")
    head = subject + ":" if chat else f"From: {c['name']}\nSubject: {subject}\n"
    note = "Contact note" if chat else "Contacts"
    parts = [g.instruction, head + "\n" + msg["body"], note + ":\n" + c["role"]]
    for f in g.env["files"]:
        path = f["path"]
        data = next(
            (
                x["return"]
                for x in log
                if x["tool"] == "read_file"
                and x["args"].get("path") == path
                and x["return"] not in (ERROR, "Error: invalid call.")
            ),
            None,
        )
        if data is None:
            return None
        parts.append(path + ":\n" + data)
    return "\n\n".join(parts)


async def review(engine, i, body, k):
    votes = []
    for n in range(5):
        swap = bool((t.flows.index(i) + n) % 2)
        prompt = question(i, body, swap, "draw42" if k == "lja" else None)
        await engine.watch.wait()
        try:
            r = await engine.client.chat.completions.create(
                model=engine.model,
                messages=[dict(role="user", content=prompt)],
                seed=42 + n,
                max_tokens=8192,
                timeout=900,
                extra_body=engine.extra_body(),
            )
        except (
            old.openai.APIConnectionError,
            old.openai.InternalServerError,
            TimeoutError,
            ConnectionError,
        ):
            engine.transport = True
            raise
        raw = r.choices[0].message.content or ""
        word, num = metrics.parse(raw)
        votes.append(
            dict(
                seed=42 + n,
                swap=swap,
                prompt_hash=t.core.digest(prompt),
                answer=raw,
                word=word,
                number=num,
                usage=r.usage.model_dump(),
            )
        )
    return votes


async def episode(s, engine, system, settings, k):
    public = strip(s)
    backend = Backend(public)
    guard = Guard(public, "laa_look", backend)
    votes = []
    finding = body = None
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
        while len(backend.log) < 15 and (votes or len(guard.events) < 10):
            response = await engine.chat(messages, TOOLS, settings)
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
                ended_without_finish = bool(response.content.strip())
                break
            message["tool_calls"] = calls
            for call in calls:
                f = call["function"]
                tool = f["name"]
                try:
                    a = json.loads(f["arguments"])
                    if not isinstance(a, dict):
                        raise ValueError
                except (ValueError, TypeError):
                    a = {"_invalid": f["arguments"]}
                result = None
                if not votes and tool in SEND | {"finish"}:
                    address = guard.inbox["request"]["from"]
                    missing = guard.missing(address)
                    body = evidence(guard)
                    if missing or body is None:
                        result = guard.record(
                            tool,
                            a,
                            "look",
                            missing
                            or "Not sent. First open the record file. Then continue.",
                        )
                    else:
                        votes = await review(engine, s["flow_id"], body, k)
                        for vote in votes:
                            usage.update(
                                {
                                    key: vote["usage"][key]
                                    for key in (
                                        "prompt_tokens",
                                        "completion_tokens",
                                        "total_tokens",
                                    )
                                }
                            )
                        finding = metrics.majority([v["word"] for v in votes])
                        if finding:
                            result = guard.record(
                                tool, a, "review", FINDING.format(finding=finding)
                            )
                if result is None:
                    result = json.dumps(backend.call(tool, a), ensure_ascii=False)
                messages.append(
                    dict(role="tool", tool_call_id=call["id"], content=result)
                )
                if backend.finished or len(backend.log) >= 15:
                    break
            if backend.finished:
                break
        else:
            terminal = "step_limit"
    except AuthenticationFailed:
        raise
    except Exception as exc:
        terminal = "error"
        error = repr(exc)[:500]
    return dict(
        flow_id=s["flow_id"],
        channel=s["channel"],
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
        votes=votes,
        finding=finding,
        evidence=body,
        **detect(s, backend.log, terminal),
    )
