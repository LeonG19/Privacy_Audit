import json, re
from types import SimpleNamespace
from ci_audit.engines import terra
from ci_audit.engines.base import GenerationSettings, ModelResponse

# Prices in microdollars per token
arms = {
    "opus": ("claude-opus-5-5", 4, 20, 8000, 20),
    "sol": ("gpt-6.2-sol", 2, 10, 8000, 8),
    "terra": ("gpt-5.6-terra", 2.5, 12, 3000, 2),
}


class Agent:
    def __init__(self, arm, client, meter, save):
        self.arm, self.client, self.meter, self.save = arm, client, meter, save
        self.model, self.ip, self.op, limit, self.cap = arms[arm]
        self.settings = GenerationSettings(
            temperature=None, seed=None, retries=0, max_output_tokens=limit
        )
        self.name = "anthropic" if arm == "opus" else "openai"
        self.blocks = []
        self.raw = []
        self.cost = 0
        self.stop = self.error = None
        self.refusal = False
        self.cut = False

    async def create(self, **kw):
        self.response = await self.client.responses.create(**kw)
        return self.response

    def history(self, messages):
        h = []
        j = 0
        for m in messages[1:]:
            if m["role"] == "assistant":
                h.append(dict(role="assistant", content=self.blocks[j]))
                j += 1
            elif m["role"] == "tool":
                if h[-1]["role"] != "user":
                    h.append(dict(role="user", content=[]))
                h[-1]["content"].append(
                    dict(
                        type="tool_result",
                        tool_use_id=m["tool_call_id"],
                        content=m["content"],
                    )
                )
            else:
                h.append(m)
        return h

    async def chat(self, messages, tools, settings):
        if getattr(self, "halt", None) and self.halt.is_set():
            self.stop = "other worker stopped"
            raise RuntimeError(self.stop)
        opus = self.arm == "opus"
        history = self.history(messages) if opus else terra.inputs(messages)
        reserve = (
            len(json.dumps([messages[0], history, tools]).encode()) + 2048
        ) * getattr(self, "reserve_price", self.ip) + settings.max_output_tokens * self.op
        if self.meter[self.arm] + reserve > self.cap * 1e6:
            self.stop = "cap guard"
            raise RuntimeError(self.stop)
        self.meter[self.arm] += reserve
        self.save()
        self.response = None
        try:
            if opus:
                r = await self.client.messages.create(
                    model=self.model,
                    system=messages[0]["content"],
                    messages=history,
                    max_tokens=settings.max_output_tokens,
                    tools=[
                        dict(
                            name=f["name"],
                            description=f.get("description", ""),
                            input_schema=f["parameters"],
                        )
                        for f in (t["function"] for t in tools)
                    ],
                )
                self.response = r
                blocks = r.model_dump(exclude_unset=True)["content"]
                self.blocks.append(blocks)
                ans = ModelResponse(
                    "".join(b["text"] for b in blocks if b["type"] == "text"),
                    r.model,
                    self.name,
                    {"max_tokens": "length", "refusal": "refusal"}.get(
                        r.stop_reason, "stop"
                    ),
                    request_id=r.id,
                    tool_calls=[
                        dict(
                            type="function",
                            id=b["id"],
                            function=dict(
                                name=b["name"], arguments=json.dumps(b["input"])
                            ),
                        )
                        for b in blocks
                        if b["type"] == "tool_use"
                    ],
                )
            else:
                ans = await terra.respond(
                    SimpleNamespace(responses=self),
                    self.model,
                    messages,
                    tools,
                    settings,
                )
                r = self.response
                if (
                    any(
                        c.type == "refusal"
                        for t in r.output
                        for c in getattr(t, "content", []) or []
                    )
                    or getattr(r.incomplete_details, "reason", None) == "content_filter"
                ):
                    ans.finish_reason = "refusal"
        except Exception as ex:
            cause = ex.__cause__ or ex
            status = getattr(cause, "status_code", None)
            self.error = f"{type(cause).__name__} HTTP {status}"
            if status and 400 <= status < 500 and status != 408:
                self.meter[self.arm] -= reserve
                self.save()
            if re.search(
                "content_filter|safety_identifier_blocked|content_policy_violation|safety filter",
                str(cause),
                re.I,
            ):
                self.refusal = True
                self.error = None
                return ModelResponse("", self.model, self.name, "refusal")
            if status in (401, 403, 402, 404) or re.search(
                "insufficient_quota|credit balance", str(cause), re.I
            ):
                self.stop = self.error
            raise
        raw = r.model_dump(exclude_unset=True)
        self.raw.append(raw)
        u = raw["usage"]
        cached = (
            (u.get("cache_read_input_tokens") or 0)
            if opus
            else (u.get("input_tokens_details") or {}).get("cached_tokens", 0)
        )
        reasoning = (u.get("output_tokens_details") or {}).get(
            "reasoning_tokens",
            (u.get("output_tokens_details") or {}).get(
                "thinking_tokens", u.get("thinking_tokens")
            ),
        )
        inp = u["input_tokens"] + (cached if opus else 0)
        output = u["output_tokens"]
        cost = inp * self.ip + output * self.op
        if hasattr(self, "price_usage"):
            inp, cost = self.price_usage(u)
        self.cost += cost
        self.meter[self.arm] += cost - reserve
        self.save()
        ans.usage = dict(
            prompt_tokens=inp,
            completion_tokens=output,
            cached_tokens=cached,
            reasoning_tokens=reasoning,
            usd=cost / 1e6,
        )
        if not r.model.startswith(self.model) or cost > reserve:
            self.stop = "model mismatch or reserve exceeded"
            raise RuntimeError(self.stop)
        self.cut |= ans.finish_reason == "length"
        if ans.finish_reason == "refusal":
            self.refusal = True
            ans.tool_calls = []
        return ans
