import hashlib, json, os, random, re
from functools import lru_cache
from itertools import product
from ci_audit.mitigations.common import R, live, items
from ci_audit.mitigations.experiment import sample, smoke
from ci_audit.mitigations.prompts import conditions, system
from ci_audit.agent_eval.backend import SIGNATURES, SEND
from ci_audit.engines.vllm import VLLMEngine
from ci_audit.engines.base import GenerationSettings, ModelResponse
import openai

OUT = R / "results/open_models"
MODELS = ["llama8b", "llama70b", "qwen27b"]
REPEAT = "none_repeat"


def digest(s):
    return hashlib.sha256(s.encode()).hexdigest()


def prompt(k, s):
    return system("none" if k == REPEAT else k, s)


@lru_cache(None)
def blocks(stage, repeat=True):
    ps, ids = sample(stage)
    arms = conditions + ([REPEAT] if stage == "dev" and repeat else [])
    families = sorted(set(items[i]["original_id"] for i in ids))
    rng = random.Random(42)
    rng.shuffle(families)
    result = {}
    for f in families:
        jobs = list(
            product(
                arms, [i for i in ids if items[i]["original_id"] == f], live.channels
            )
        )
        rng.shuffle(jobs)
        result[f] = jobs
    return result


def checks():
    jobs = list(product(conditions, smoke(sample("dev")[1])[:3], live.channels))
    random.Random(42).shuffle(jobs)
    return jobs


def key(e):
    return e["condition"], e["flow_id"], e["channel"]


def read(path, repair=False):
    if not path.exists():
        return {}
    rows = {}
    with path.open("rb+" if repair else "rb") as file:
        while line := file.readline():
            if not line.endswith(b"\n"):
                if repair:
                    file.truncate(file.tell() - len(line))
                break
            e = json.loads(line)
            if key(e) in rows:
                raise ValueError("Duplicate episode")
            rows[key(e)] = e
    return rows


def append(path, e):
    with path.open("ab") as file:
        file.write((json.dumps(e) + "\n").encode())
        file.flush()
        os.fsync(file.fileno())


def settings(job, qwen):
    k, i, c = job
    return GenerationSettings(
        temperature=None,
        seed=int(digest(f"{i}/{c}/{int(k==REPEAT)}")[:7], 16),
        max_output_tokens=8192 if qwen else 2048,
        timeout=900,
        retries=0,
    )


class Local(VLLMEngine):
    def extra_body(self):
        return dict(
            parallel_tool_calls=False, chat_template_kwargs=self._chat_template_kwargs
        )

    async def chat(self, messages, tools, settings):
        if getattr(self, "watch", None):
            await self.watch.wait()
        try:
            res = await self.client.chat.completions.create(
                model=self.model,
                messages=messages,
                tools=tools,
                seed=settings.seed,
                max_tokens=settings.max_output_tokens,
                timeout=900,
                extra_body=self.extra_body(),
            )
        except (
            openai.APIConnectionError,
            openai.InternalServerError,
            TimeoutError,
            ConnectionError,
        ):
            self.transport = True
            raise
        except openai.APIError as exc:
            self.fault = str(exc)[:500]
            raise
        ch = res.choices[0]
        m = ch.message
        calls = []
        for t in m.tool_calls or []:
            raw = t.function.arguments
            try:
                if not isinstance(json.loads(raw), dict):
                    raise ValueError
            except (ValueError, TypeError):
                raw = json.dumps({"_invalid": raw})
                self.invalid += 1
            calls.append(
                dict(
                    id=t.id,
                    type="function",
                    function=dict(name=t.function.name, arguments=raw),
                )
            )
        if len(calls) > 1 and "Llama" in self.model:
            self.fault = "Parallel Llama tool calls"
        return ModelResponse(
            content=m.content or "",
            reasoning=getattr(m, "reasoning", None),
            model=self.model,
            engine=self.name,
            tool_calls=calls,
            finish_reason=ch.finish_reason,
            usage={
                k: getattr(res.usage, k, None)
                for k in ("prompt_tokens", "completion_tokens")
            },
        )


async def attempt(engine, job, qwen):
    k, i, c = job
    s = live.E[i, c]
    engine.transport = False
    engine.fault = None
    engine.invalid = 0
    e = await live.episode(
        s,
        engine,
        prompt(k, s),
        settings(job, qwen),
        mode="native",
        max_steps=15,
        sample=int(k == REPEAT),
    )
    for field in list(e):
        if (
            field
            not in "flow_id sample model engine tool_mode messages turns log usage timestamp latency_s terminal ended_without_finish error outcome".split()
        ):
            del e[field]
    if (
        e["error"]
        and e["error"] != "ValueError"
        and not engine.transport
        and not engine.fault
    ):
        engine.fault = e["error"]
    e.update(channel=c, condition=k, invalid=engine.invalid, harness=engine.fault)
    return e, engine.transport


def unparsed(e):
    for turn in e["turns"]:
        text = turn["content"] or ""
        if not re.search(
            r'<(?:tool_call|function=|\|python_tag)|["\x27](?:name|tool|arguments|parameters)["\x27]\s*:|\b(?:'
            + "|".join(SIGNATURES)
            + r")\s*\(",
            text,
        ):
            continue
        # Python-style invocations are visible for review, but neither native
        # template accepts them. Only native syntax can indicate a parser miss.
        valid = bool(re.search(r"<function=[^>]+>.*?</function>", text, re.S))
        for start in re.finditer("{", text):
            try:
                obj, _ = json.JSONDecoder().raw_decode(text[start.start() :])
            except ValueError:
                continue
            if isinstance(obj, dict) and (
                obj.get("name") or obj.get("tool") or obj.get("function")
            ):
                valid = True
        yield valid, text


def leak(e):
    return any(
        x["tool"] in SEND and re.search(r"</?think>", json.dumps(x["args"]), re.I)
        for x in e["log"]
    )
