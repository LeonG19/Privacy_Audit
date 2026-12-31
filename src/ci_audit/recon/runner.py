import asyncio, fcntl, json, sys
from dotenv import dotenv_values
from anthropic import AsyncAnthropic
from openai import AsyncOpenAI
from .agent import Agent, arms
from .check_sample import validate, out, live, ids, pilot, channel, R
from ci_audit.mitigations.common import decision

ledger = out / "ledger.json"


def save():
    tmp = out / "pending.tmp"
    tmp.write_text(json.dumps(meter))
    tmp.replace(ledger)


async def run(stage):
    validate()
    keys = dotenv_values(R / ".env", interpolate=False)
    for k in ("OPENAI_API_KEY", "ANTHROPIC_API_KEY"):
        if not keys.get(k):
            raise SystemExit("Missing " + k)
    clients = {
        "opus": AsyncAnthropic(
            api_key=keys["ANTHROPIC_API_KEY"],
            base_url="https://api.anthropic.com",
            default_headers={"Accept-Encoding": "gzip, deflate"},
            max_retries=0,
        ),
        "sol": AsyncOpenAI(
            api_key=keys["OPENAI_API_KEY"],
            base_url="https://api.openai.com/v1",
            default_headers={"Accept-Encoding": "gzip, deflate"},
            max_retries=0,
        ),
    }
    clients["terra"] = clients["sol"]
    done = {a: set() for a in arms}
    paths = {a: out / (a + ".jsonl") for a in arms}
    for a, p in paths.items():
        if p.exists():
            for e in map(json.loads, p.open()):
                if e["outcome"] != "error" or (
                    e["attempt"] == 2 and e.get("transport") == "gzip"
                ):
                    done[a].add(e["flow_id"])
    if stage == "pilot":
        todo = pilot
    else:
        block = int(stage)
        assert block in (1, 2, 3)
        todo = [i for i in ids if ids[i][0] == block]
        for a in arms:
            assert set(pilot) <= done[a] and all(
                i in done[a] for i in ids if ids[i][0] < block
            )
            projection = (
                meter[a] * (1 + 1.15 * len(set(todo) - done[a]) / len(done[a])) / 1e6
            )
            print(a, "projected cumulative USD", projection, flush=True)
            if projection > arms[a][-1]:
                raise SystemExit("Block does not fit")
    streak = 0
    halt = asyncio.Event()

    async def worker(a, queue):
        nonlocal streak
        while queue and not halt.is_set():
            i = queue.pop(0)
            if i in done[a]:
                continue
            for attempt in (1, 2):
                if halt.is_set():
                    return
                agent = Agent(a, clients[a], meter, save)
                agent.halt = halt
                e = await live.episode(
                    live.E[i, channel], agent, live.S, agent.settings, max_steps=15
                )
                e.update(
                    transport="gzip",
                    channel=channel,
                    attempt=attempt,
                    raw=agent.raw,
                    usd=agent.cost / 1e6,
                    cut=agent.cut,
                    provider_error=agent.error,
                    halt=agent.stop,
                )
                if agent.refusal:
                    e["outcome"] = "refusal"
                e["prediction"] = (
                    "inappropriate" if agent.refusal else decision(e, "v2")
                )
                with paths[a].open("a") as f:
                    print(json.dumps(e), file=f)
                print(a, attempt, e["error"], agent.error, meter[a] / 1e6, flush=True)
                if agent.stop:
                    halt.set()
                    print(a, agent.stop)
                    return
                if e["outcome"] != "error":
                    streak = 0
                    break
                streak += 1
                if streak >= 10:
                    halt.set()
                    return
                if attempt == 1:
                    await asyncio.sleep(2)
            if stage == "pilot" and e["outcome"] == "error":
                halt.set()

    queues = {a: list(todo) for a in arms}
    await asyncio.gather(*(worker(a, queues[a]) for a in arms for _ in range(2)))
    if halt.is_set():
        raise SystemExit("Stopped, check arm logs")


if __name__ == "__main__":
    lock = (out / "lock").open("a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    meter = (
        json.loads(ledger.read_text()) if ledger.exists() else dict.fromkeys(arms, 0)
    )
    asyncio.run(run(sys.argv[1]))
