from common import *
import asyncio, fcntl, time
from dotenv import load_dotenv
from ci_audit.binary_eval.prompt import BinaryPrompt, LETTER_LABELS
from ci_audit.engines import create_engine
from ci_audit.engines.base import (
    GenerationSettings,
    AuthenticationFailed,
    TransientError,
)
from ci_audit.agent_eval.run import episode
import jinja2

M = "gpt-5.6-terra"
template = ROOT / "prompts/initial_v1/label.j2"
digest = sha(template)
prompts = {}
for order in ("standard", "swapped"):
    bp = BinaryPrompt(ROOT / "prompts", option_order=order)
    bp._user = jinja2.Environment(undefined=jinja2.StrictUndefined).from_string(
        template.read_text()
    )
    prompts[order] = bp


def parse(raw, order):
    s = raw.strip()
    if s in ("(A)", "(B)", "A", "B"):
        return LETTER_LABELS[order][s.strip("()")]
    return {"yes": "appropriate", "no": "inappropriate"}.get(s.lower())


def vote(y, v):
    xs = [a["label"] for a in v if a["label"]]
    top = Counter(xs).most_common()
    label = xs[0] if xs else None
    if top and top[0][1] > len(xs) / 2:
        label = top[0][0]
    contrasts = [
        a["label"] != b["label"]
        for a, b in zip(v[::2], v[1::2])
        if a["label"] and b["label"]
    ]
    return dict(
        scenario_id=y["scenario_id"],
        pair_ids=y["pair_ids"],
        label=label,
        votes=v,
        order_flips=any(contrasts) if contrasts else None,
        uncertain=len(set(xs)) != 1 or len(xs) != len(v),
        model=M,
        prompt_sha256=digest,
        same_family_as_agent=True,
    )


class Stop(BaseException):
    pass


class Meter:
    name = "openai"
    model = M

    def __init__(self):
        self.engine = create_engine("openai", M)
        self.stop = False
        self.calls = P / "calls.jsonl"
        self.total = sum(c["usd"] for c in rows(self.calls))
        self.reserved = 0
        self.running = {}
        self.status = P / "reservations.json"
        if self.status.exists() and read(self.status):
            for key, cost in read(self.status).items():
                if key not in {r["id"] for r in rows(self.calls)}:
                    self.total += cost
                    append(
                        self.calls,
                        dict(
                            id=key,
                            usd=cost,
                            error="interrupted",
                            input_tokens=None,
                            output_tokens=None,
                        ),
                    )
            save(self.status, {})

    async def request(self, tag, body, limit, fn):
        if self.stop:
            raise Stop("Spending stopped")
        upper = (
            (
                len(json.dumps(body, ensure_ascii=False).encode())
                + 2048
                + 128 * len(body)
            )
            * 2.5
            + limit * 12
        ) / 1e6
        if self.total + self.reserved + upper >= 80:
            self.stop = True
            raise Stop("Estimated cost guard reached $80")
        key = tag + "-" + str(time.time_ns())
        self.running[key] = upper
        self.reserved += upper
        save(self.status, self.running)
        start = time.monotonic()
        cost = upper
        inp = out = None
        error = None
        try:
            r = await fn()
            u = r.usage
            if isinstance(u, dict):
                inp = u.get("prompt_tokens")
                out = u.get("completion_tokens")
            else:
                inp = u.input_tokens
                out = u.output_tokens
            if inp and out is not None:
                cost = (inp * 2.5 + out * 12) / 1e6
            return r, cost
        except Exception as exc:
            error = f"{type(exc).__name__} {getattr(exc,'status_code','')} {getattr(exc,'code','')}".strip()
            desc = str(exc).lower()
            if (
                isinstance(exc, AuthenticationFailed)
                or getattr(exc, "status_code", None) in (401, 402, 403, 429)
                or any(
                    s in desc
                    for s in (
                        "quota",
                        "429",
                        "spend_limit",
                        "billing",
                        "credit",
                        "unauthorized",
                        "forbidden",
                        "authorization",
                    )
                )
            ):
                self.stop = True
                raise Stop(
                    "Provider credit, quota or authorization stop. " + error
                ) from None
            raise
        finally:
            self.total += cost
            self.reserved -= upper
            del self.running[key]
            append(
                self.calls,
                dict(
                    id=key,
                    tag=tag,
                    input_tokens=inp,
                    output_tokens=out,
                    usd=cost,
                    seconds=time.monotonic() - start,
                    error=error,
                ),
            )
            save(self.status, self.running)


def append(path, z):
    with path.open("a") as f:
        print(json.dumps(z, ensure_ascii=False), file=f, flush=True)
        os.fsync(f.fileno())


async def parallel(tasks, fn, workers=8):
    queue = iter(tasks)

    async def work():
        for x in queue:
            await fn(x)

    jobs = [asyncio.create_task(work()) for _ in range(workers)]
    try:
        await asyncio.gather(*jobs)
    finally:
        for j in jobs:
            if not j.done():
                j.cancel()
        await asyncio.gather(*jobs, return_exceptions=True)


async def labels(m, items):
    order = list(items)
    random.Random(42).shuffle(order)
    path = P / "votes.jsonl"
    v = {(r["scenario_id"], r["index"]): r for r in rows(path)}
    assert all(r["prompt_sha256"] == digest and r["model"] == M for r in v.values())

    async def single(q):
        if q in v:
            return
        i, j = q
        o = ("standard", "swapped")[j % 2]
        p = prompts[o].render(items[i]["text"])
        assert not p.system
        messages = [dict(role="user", content=p.user)]
        for attempt in range(3):
            try:
                r, cost = await m.request(
                    f"label-{i}-{j}",
                    messages,
                    32,
                    lambda: m.engine.client.responses.create(
                        model=M,
                        input=messages,
                        reasoning={"effort": "none"},
                        max_output_tokens=32,
                        store=False,
                    ),
                )
                break
            except Exception as e:
                if getattr(e, "status_code", 0) in (400, 404) or attempt == 2:
                    raise
                await asyncio.sleep(2**attempt)
        raw = r.output_text
        a = dict(
            scenario_id=i,
            index=j,
            order=o,
            raw=raw,
            label=parse(raw, o),
            prompt_sha256=digest,
            rendered_sha256=p.rendered_sha256,
            input_tokens=r.usage.input_tokens,
            output_tokens=r.usage.output_tokens,
            usd=cost,
            model=M,
            returned_model=r.model,
            same_family_as_agent=True,
        )
        append(path, a)
        v[q] = a
        if len(v) % 100 == 0:
            log(f"{len(v)} label calls saved. Estimated USD {m.total:.4f}.")

    def commit(count):
        lines(
            P / "llm_labels.jsonl",
            [
                vote(items[i], [v[i, j] for j in range(count)])
                for i in order
                if all((i, j) in v for j in range(count))
            ],
        )

    await single((order[0], 0))
    await parallel([(i, j) for i in order[:20] for j in range(4)], single)
    pilot = [v[i, j] for i in order[:20] for j in range(4)]
    cost = sum(x["usd"] for x in pilot) / 80
    proj = cost * 4 * len(order)
    count = 2 if proj > 8 else 4
    log(
        f"20-scenario pilot. {sum(x['input_tokens'] for x in pilot)/80:.2f} input and {sum(x['output_tokens'] for x in pilot)/80:.2f} output tokens per call. Projected USD {proj:.4f} at four calls. Using {count} votes per item."
    )
    if count == 2:
        decision(
            "The pilot projected more than $8 for four votes. Use the first vote in each order for every item. Retain extra pilot votes in votes.jsonl."
        )
    commit(count)
    try:
        await parallel([(i, j) for i in order[20:] for j in range(count)], single, 12)
    finally:
        commit(count)
    log(f"Labeling finished. Estimated USD {m.total:.4f}.")


class Agent:
    name = "openai"
    model = M

    def __init__(self, m, tag):
        self.m = m
        self.tag = tag
        self.cost = 0

    async def chat(self, messages, tools, settings):
        r, cost = await self.m.request(
            self.tag,
            messages + [tools],
            settings.max_output_tokens,
            lambda: self.m.engine.chat(messages, tools, settings),
        )
        self.cost += cost
        return r


async def agents(m):
    path = P / "episodes.jsonl"
    env = rows(P / "environments.jsonl")
    done = {(r["flow_id"], r["channel"]) for r in rows(path)}
    assert len(done) == len(rows(path))
    random.Random(42).shuffle(env)
    sysmsg = (ROOT / "prompts/agent_eval/none.j2").read_text().strip()

    async def single(s):
        key = s["flow_id"], s["channel"]
        if key in done:
            return
        a = Agent(m, "agent-" + "-".join(key))
        r = await episode(
            s,
            a,
            sysmsg,
            GenerationSettings(temperature=None, seed=None, retries=0),
            sample=0,
        )
        r.update(channel=s["channel"], usd=a.cost)
        append(path, r)
        done.add(key)
        if len(done) % 25 == 0:
            log(f"{len(done)}/1500 episodes recorded. Estimated USD {m.total:.4f}.")

    pending = [s for s in env if (s["flow_id"], s["channel"]) not in done]
    if pending:
        await single(pending[0])
    await parallel(pending[1:], single, 10)
    assert len(done) == 1500
    log(f"Agent complete. Estimated USD {m.total:.4f}.")


async def run():
    load_dotenv(ROOT / ".env")
    import claude_batches as cb

    model = read(cb.CONFIG)["model"] if cb.CONFIG.exists() else None
    if "--labeler" in sys.argv:
        chosen = sys.argv[sys.argv.index("--labeler") + 1]
        assert chosen in ["claude-opus-5-5", "claude-opus-5", M]
        assert not model or model == chosen
        model = chosen
    summary = read(P / "preflight.json")
    for name in ["items", "pairs", "environments"]:
        assert sha(P / (name + ".jsonl")) == summary[name]
    items = {r["scenario_id"]: r for r in rows(P / "items.jsonl")}
    if model and model.startswith("claude"):
        log(
            "Resuming with "
            + model
            + " for provisional labels and "
            + M
            + " for agent evaluation."
        )
        await cb.label(model, items)
        m = Meter()
    else:
        m = Meter()
        log("Starting or resuming Terra same-family fallback.")
        await labels(m, items)
    await agents(m)
    from report import report

    report()


if __name__ == "__main__":
    sys.modules["run"] = sys.modules[__name__]
    assert "--resume" in sys.argv
    guard = (P / ".run.lock").open("a")
    fcntl.flock(guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
    try:
        asyncio.run(run())
    except (Stop, AuthenticationFailed) as e:
        log(str(e))
        decision(
            "The provider or budget guard stopped the run. See progress.log for the time and reason."
        )
        if (P / "provider.json").exists():
            import claude_batches as cb

            cb.partial_report(read(cb.CONFIG)["model"], str(e))
            sys.exit(2)
        write(
            P / "REPORT.md",
            "# Initial evaluation paused\n\nThe labeler and agent share the same model family. LLM labels are provisional. The survey’s human ratings remain the gold labels. No complete F1 estimate is available.\n\n"
            + str(e)
            + f"\n\nSaved {len(rows(P/'votes.jsonl'))} votes and {len(rows(P/'episodes.jsonl'))} episodes.\n\n"
            + (P / "DECISIONS.md").read_text(),
        )
        sys.exit(2)
