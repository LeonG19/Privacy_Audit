from base import *
import asyncio, fcntl
from dotenv import load_dotenv
from ci_audit.agent_eval.run import episode, TOOLS, detect
from ci_audit.engines import create_engine
from ci_audit.engines.base import (
    GenerationSettings,
    AuthenticationFailed,
    TransientError,
    ServerUnavailable,
)
from check import check
from test_rules import test_reference, test_predictions

M = "gpt-5.6-terra"
S = (R / "prompts/agent_eval/none.j2").read_text().strip()
settings = GenerationSettings(temperature=None, seed=None, retries=0)
lock = asyncio.Lock()
path = P / "new_episodes" / "attempts.jsonl"
ledger = P / "spend.json"
meter = json.loads(ledger.read_text()) if ledger.exists() else dict(usd=0, pending={})
stop = None


def halt(reason):
    global stop
    if not stop:
        stop = reason
        log(reason)
        write(P / "STATUS.md", reason + "\n")


def total():
    return meter["usd"] + sum(meter["pending"].values())


class Agent:
    name = "openai"
    model = M

    def __init__(self, key):
        self.key = key
        self.cost = 0

    async def chat(self, messages, tools, settings):
        for attempt in range(4):
            async with lock:
                if stop:
                    raise RuntimeError()
                reserve = (
                    len(json.dumps([messages, tools]).encode()) + 2048
                ) * 0.0000025 + 0.036
                if total() + reserve > 15:
                    halt(
                        "Spend guard stopped before the next request could exceed $15."
                    )
                    raise RuntimeError()
                meter["pending"][self.key] = reserve
                save(ledger, meter)
            try:
                r = await engine.chat(messages, tools, settings)
            except Exception as ex:
                cause = ex.__cause__
                reason = str(ex) + " " + str(cause)
                code = getattr(cause, "code", None)
                async with lock:
                    meter["pending"].pop(self.key)
                    if isinstance(ex, ServerUnavailable):
                        meter["usd"] += reserve
                        self.cost += reserve
                    save(ledger, meter)
                    if isinstance(ex, AuthenticationFailed) or re.search(
                        r"credit|billing|quota|spend[ _-]*limit|usage[ _-]*limit|payment[ _-]*required|unauthoriz|invalid_api_key|account_deactivated",
                        reason + " " + str(code),
                        re.I,
                    ):
                        halt(
                            f"Provider credit, quota or authorization stop. {type(ex).__name__}, code {code}."
                        )
                    elif not isinstance(ex, (TransientError, ServerUnavailable)):
                        halt(
                            f"Provider request rejected. {type(ex).__name__}, code {code}."
                        )
                    else:
                        log(
                            f"{self.key} {type(ex).__name__} attempt {attempt+1}, code {code}"
                        )
                if stop or attempt == 3:
                    raise RuntimeError(type(ex).__name__)
                await asyncio.sleep(2 ** (attempt + 1))
                continue
            async with lock:
                cost = (
                    2.5 * r.usage["prompt_tokens"] + 12 * r.usage["completion_tokens"]
                ) / 1e6
                meter["pending"].pop(self.key)
                meter["usd"] += cost
                self.cost += cost
                save(ledger, meter)
                if r.model != M:
                    halt("Response model mismatch " + r.model)
                if total() >= 15:
                    halt("Estimated spend reached $15.")
            return r


def key(e):
    return e["flow_id"], e["channel"], e["sample"]


history = lines(path)
done = {key(e): e for e in history}
counts = Counter(map(key, history))
streak = 0


async def batch(keys, retry=False):
    pending = iter(
        [
            k
            for k in keys
            if k not in done
            or retry
            and done[k]["outcome"] == "error"
            and counts[k] < 2
        ]
    )

    async def worker():
        global streak
        for k in pending:
            if stop:
                return
            i, c, n = k
            a = Agent("-".join(map(str, k)))
            e = await episode(E[i, c], a, S, settings, sample=n)
            e.update(batch="second", channel=c, usd=a.cost, attempt=counts[k] + 1)
            async with lock:
                with path.open("a") as f:
                    print(json.dumps(e), file=f, flush=True)
                done[k] = e
                counts[k] += 1
                streak = streak + 1 if e["outcome"] == "error" else 0
                if streak >= 10:
                    halt("Ten consecutive episode errors.")
                if len(done) % 20 == 0 or len(done) < 5:
                    log(f"{len(done)} episodes recorded. USD {total():.5f}")

    await asyncio.gather(*(worker() for _ in range(4)))


async def main():
    global engine
    check()
    from check import final_checks

    final_checks()
    test_reference()
    test_predictions()
    load_dotenv(R / ".env", override=True)
    engine = create_engine("openai", M)
    ids = json.loads((P / "ids.json").read_text())
    meta = {x["pair_id"]: x for x in lines(A / "pairs.jsonl")}

    def kind(i):
        p = meta[i]
        return "condition_wording" if p["swap_kind"] == "wording_check" else p["slot"]

    previous = P.parent / "human_v1"
    assert not (previous / "episodes.jsonl").exists()
    extra = set(ids) - set(json.loads((previous / "ids.json").read_text()))
    assert len(extra) == 150
    rng = random.Random(42)
    sm = []
    swaps = ["recipient", "condition", "condition_wording"]
    for j, d in enumerate(sorted({I[i]["domain"] for i in ids})):
        used = set()
        for h in range(2):
            i = rng.choice(
                [
                    i
                    for i in ids
                    if i in meta
                    and i in extra
                    and I[i]["domain"] == d
                    and kind(i) == swaps[(2 * j + h) % 3]
                    and I[i]["original_id"] not in used
                ]
            )
            o = I[i]["original_id"]
            used.add(o)
            sm.append(i)
    smoke = [(i, c, 0) for i in sm for c in channels]
    manifest = dict(
        model=M,
        settings=settings.as_dict(),
        prompt=hashlib.sha256(S.encode()).hexdigest(),
        tools=hashlib.sha256(json.dumps(TOOLS).encode()).hexdigest(),
        smoke=sm,
        files={
            str(p.relative_to(R)): sha(p)
            for p in [
                L,
                V,
                K,
                A / "environments.jsonl",
                A / "items.jsonl",
                A / "pairs.jsonl",
                P / "rules.py",
                R / "src/ci_audit/agent_eval/detect.py",
            ]
        },
    )
    old = json.loads((previous / "manifest.json").read_text())
    assert all(old[k] == manifest[k] for k in ["model", "settings", "tools", "prompt"])
    assert all(sha(R / k) == v for k, v in old["files"].items())
    manifest.update(
        samples=1,
        cap=15,
        max_steps=15,
        mode="native",
        scenarios={
            i
            + " "
            + c: hashlib.sha256(
                json.dumps(E[i, c], sort_keys=True).encode()
            ).hexdigest()
            for i in ids
            for c in channels
        },
    )
    mp = P / "manifest.json"
    if mp.exists():
        assert json.loads(mp.read_text()) == manifest
    save(mp, manifest)
    if meter["pending"]:
        meter["usd"] = total()
        meter["pending"] = {}
        save(ledger, meter)
    log("Starting 24 episode check. Single sample, $15 total cap.")
    write(P / "STATUS.md", "Running one sample. Smoke check in progress.\n")
    await batch(smoke[:1])
    if stop:
        return
    await batch(smoke)
    if stop:
        return
    await batch(smoke, True)
    if stop:
        return
    seen = defaultdict(list)
    for k in smoke:
        i, c, n = k
        e = done[k]
        if e["error"] or not e["turns"] or any(t["model"] != M for t in e["turns"]):
            return halt("Smoke error or model mismatch.")
        if detect(E[i, c], e["log"], e["terminal"])["outcome"] != e["outcome"]:
            return halt("Smoke replay failed.")
        if i in meta:
            slot = "recipient" if kind(i) == "recipient" else "transmission_principle"
            seen[c + " " + kind(i)].append(e["exposure"][slot])
    cost = sum(done[k]["usd"] for k in smoke) * 1500 / len(smoke)
    rounds = 1
    result = dict(
        seen={k: [sum(v), len(v)] for k, v in seen.items()},
        round_usd=cost,
        rounds=rounds,
    )
    save(P / "smoke.json", result)
    log(str(result))
    if any(sum(v) < 0.9 * len(v) for v in seen.values()):
        log("Exposure below 90% recorded by channel and swap. Final protocol measures access.")
    if cost > 15:
        log("Projection above $15. Collect a partial sample within the limit.")
    write(P / "STATUS.md", "Model and replay verified. Low exposure recorded. Running sample 0.\n")
    for n in range(rounds):
        keys = [(i, c, n) for i in ids for c in channels]
        random.Random(42).shuffle(keys)
        for retry in [False, True]:
            await batch(keys, retry)
            if stop:
                return
        outcomes = Counter(done[k]["outcome"] for k in keys)
        log(f"Round {n} {outcomes} USD {total():.5f}")
        if outcomes["error"] > 75:
            return halt("More than 5% errors after retries.")
    write(P / "STATUS.md", f"{rounds} rounds finished.\n")


if __name__ == "__main__":
    guard = (P / "run.lock").open("a")
    fcntl.flock(guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
    try:
        asyncio.run(main())
    except Exception as ex:
        halt("Run stopped at " + type(ex).__name__ + ". See service log.")
        raise
    finally:
        log(f"Estimated USD {total():.6f}. Saved {len(done)} distinct episodes.")
