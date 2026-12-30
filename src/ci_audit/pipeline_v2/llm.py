"""Sequential, budgeted Sonnet requests for the independent batch."""

import asyncio, fcntl, json
from pathlib import Path
from dotenv import dotenv_values
from ci_audit.engines.anthropic_api import AnthropicEngine
from . import save, sha

D = Path("data/variations_v2_batch50")
MODEL = "claude-sonnet-5-6"


async def send(req):
    key = dotenv_values(".env", interpolate=False).get("ANTHROPIC_API_KEY")
    if not key:
        raise RuntimeError("Missing key")
    engine = AnthropicEngine(MODEL, api_key=key, base_url="https://api.anthropic.com")
    async with engine.client as client:
        return (await client.messages.create(**req)).model_dump(mode="json")


def obj(**props):
    return dict(
        type="object",
        properties=props,
        required=list(props),
        additionalProperties=False,
    )


def call(prompt, schema):
    req = dict(
        model=MODEL,
        max_tokens=4000,
        messages=[dict(role="user", content=prompt)],
        extra_body=dict(
            thinking=dict(type="adaptive"),
            output_config=dict(
                effort="low", format=dict(type="json_schema", schema=schema)
            ),
        ),
    )
    body = json.dumps(req, sort_keys=True)
    h = sha(body)
    raw = D / "raw" / (h + ".json")
    ledger = D / "spend.json"
    raw.parent.mkdir(parents=True, exist_ok=True)
    with (D / "ledger.lock").open("a") as lock:
        fcntl.flock(lock, fcntl.LOCK_EX)
        s = json.loads(ledger.read_text()) if ledger.exists() else dict(calls=[], usd=0)
        if not raw.exists():
            if "STOP" in s:
                raise RuntimeError(s["STOP"])
            reserve = (len(body.encode()) + 4096) * 2 / 1e6 + 0.04
            if s["usd"] + reserve >= 5:
                save(ledger, dict(s, STOP="budget"))
                raise RuntimeError("Budget")
            entry = dict(hash=h, reserved=reserve)
            s["calls"].append(entry)
            save(ledger, dict(s, STOP="unsettled request"))
            try:
                reply = asyncio.run(send(req))
            except Exception as e:
                status = getattr(e, "status_code", None)
                entry.update(error=type(e).__name__, status=status)
                if not status or status >= 500:
                    s["usd"] += reserve
                save(ledger, dict(s, STOP=entry["error"]))
                raise RuntimeError((type(e).__name__, status)) from None
            save(raw, dict(request=req, reply=reply))
            u = reply["usage"]
            cost = (2 * u["input_tokens"] + 10 * u["output_tokens"]) / 1e6
            entry.update(usd=cost, usage=u, stop=reply["stop_reason"])
            s["usd"] = round(s["usd"] + cost, 6)
            save(ledger, s)
        reply = json.loads(raw.read_text())["reply"]
        if reply["stop_reason"] != "end_turn":
            raise ValueError(reply["stop_reason"])
        return json.loads(
            "".join(b["text"] for b in reply["content"] if b["type"] == "text")
        )


if __name__ == "__main__":
    assert call("Set ok to true.", obj(ok=dict(type="boolean"))) == {"ok": True}
    print("Test passed")
