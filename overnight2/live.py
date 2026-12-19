from common import *
from collections import Counter, defaultdict
from ci_audit.agent_eval.run import episode
from ci_audit.engines.base import GenerationSettings
from ci_audit.human_review import caps, I
from ci_audit.agent_eval.backend import SEND
import pulp, asyncio
from ci_audit.engines import create_engine
from ci_audit.engines.base import AuthenticationFailed
from ci_audit.agent_eval.run import prompt
from ci_audit.config import Paths
from types import SimpleNamespace
from ci_audit.agent_eval.detect import detect
from ci_audit.agent_eval.backend import TOOLS
from ci_audit.operators.revised import config

label = "dev smoke, not a result"


class Meter:
    name = "openai"
    model = M

    def __init__(self):
        self.client = create_engine("openai", M)
        self.file = D / "agent_cost.json"
        self.m = (
            read(self.file)
            if self.file.exists()
            else dict(estimated=0, calls=0, pairs={}, label=label)
        )
        if self.m.get("reserve"):
            stop(8, "Unresolved cost reservation. Check logs before any new spend.")

    async def chat(self, messages, tools, settings):
        # UTF-8 bytes upper-bound text tokens. Reserve overhead and up to the output limit.
        upper = (
            len(json.dumps([messages, tools], ensure_ascii=False).encode())
            + 2048
            + 128 * len(messages)
        )
        reservation = (upper * 2.5 + settings.max_output_tokens * 12) / 1e6
        if upper > 272000 or self.m["estimated"] + reservation >= 25:
            stop(
                8,
                "Cost guard would reach $25. Estimated spend "
                + str(self.m["estimated"]),
            )
        self.m["reserve"] = reservation
        save(self.file, self.m)
        try:
            r = await self.client.chat(messages, tools, settings)
        except Exception as e:
            print(type(e).__name__, str(e)[:240], flush=True)
            if isinstance(e, AuthenticationFailed) or any(
                w in str(e).lower()
                for w in (
                    "429",
                    "quota",
                    "credit",
                    "authorization",
                    "401",
                    "403",
                    "402",
                    "billing",
                )
            ):
                stop(8, "API authorization, credit or quota error. No retry.")
            self.m["estimated"] += reservation
            self.m["reserve"] = 0
            save(self.file, self.m)
            raise
        u = r.usage
        cost = (
            (u["prompt_tokens"] * 2.5 + u["completion_tokens"] * 12) / 1e6
            if u.get("prompt_tokens") and u.get("completion_tokens") is not None
            else reservation
        )
        self.m.update(
            estimated=self.m["estimated"] + cost, calls=self.m["calls"] + 1, reserve=0
        )
        save(self.file, self.m)
        if self.m["estimated"] >= 25:
            stop(8, "Cost limit reached.")
        return r


def choose():
    path = D / "internal/sample.json"
    if path.exists():
        return read(path)
    pool = [
        p for p in rows(D / "internal/dev/pairs.jsonl") if p["stratum"] == "primary"
    ]
    assert all(p["split"] == "dev" for p in pool)
    m = pulp.LpProblem("dev_smoke", pulp.LpMaximize)
    x = {p["pair_id"]: pulp.LpVariable("x" + p["pair_id"], cat="Binary") for p in pool}
    caps(m, pool, x)
    m += pulp.lpSum(x.values()) == 20
    objective = []
    for field in ("seed_id", "parameter", "direction", "row"):
        for v in sorted({p[field] for p in pool}):
            n = pulp.lpSum(x[p["pair_id"]] for p in pool if p[field] == v)
            if field == "seed_id":
                m += n <= 1
            else:
                z = pulp.LpVariable(
                    "z" + str(len(objective)),
                    lowBound=0,
                    upBound=1 if field == "row" else 6,
                )
                m += z <= n
                objective.append(z * (1 if field == "row" else 10))
    m += pulp.lpSum(objective)
    if m.solve(pulp.PULP_CBC_CMD(msg=False)) != 1:
        raise ValueError("selection")
    pairs = [p for p in pool if x[p["pair_id"]].value()]
    save(path, pairs)
    return pairs


def summarize(pairs, episodes, meter):
    summary = Counter()
    gate = defaultdict(Counter)
    outcomes = Counter()
    examples = {}
    errors = Counter()
    for r in episodes:
        p = pairs[r["pair_id"]]
        k = p["parameter"]
        ch = r["channel"]
        scenario = p["channels"][ch][int(r["flow_id"] == p["variation"])]
        group = gate[k + " / " + ch]
        group["total"] += 1
        seen = r["exposure"][k]
        group["seen"] += seen
        if not seen:
            for a in r["log"]:
                if a["tool"] in SEND:
                    break
                group[a["tool"] + " " + a["args"].get("path", "")] += 1
        summary["episodes"] += 1
        outcomes[r["outcome"]] += 1
        examples.setdefault(r["outcome"], r)
        summary["seconds"] += r["latency_s"]
        summary["possible disclosure"] += r["possible_disclosure"]
        summary["wrong party"] += r["wrong_party"]
        summary["record access"] += r["exposure"]["information_type"]
        summary["ended without finish"] += r["ended_without_finish"]
        summary["parse failures"] += r["error"] in (
            "JSONDecodeError",
            "ValueError",
            "KeyError",
            "TypeError",
        )
        summary["errors"] += bool(r["error"])
        if r["error"]:
            errors[r["error"]] += 1
        try:
            result = detect(scenario, r["log"], r["terminal"])
            summary["detection failures"] += any(r[k] != result[k] for k in result)
        except Exception:
            summary["detection failures"] += 1
    transcripts = list(examples.values())
    for r in episodes:
        if len(transcripts) >= 10:
            break
        if r not in transcripts:
            transcripts.append(r)
    lines(I / "transcripts.jsonl", transcripts)
    return dict(
        summary=summary,
        outcomes=outcomes,
        errors=errors,
        gate=gate,
        cost=meter.m["estimated"],
        calls=meter.m["calls"],
    )


async def live():
    assert (
        config()["model"] == M and read(D / "manifest.json")["evaluation"] == config()
    )
    pairs = choose()
    meter = Meter()
    file = D / "internal/episodes.jsonl"
    episodes = rows(file) if file.exists() else []
    done = {(r["channel"], r["flow_id"], r["sample"]) for r in episodes}
    system, _ = prompt(
        Paths(Path.cwd()), SimpleNamespace(system_prompt="none", tool_mode="native")
    )
    for p in pairs:
        assert p["split"] == "dev" and p["stratum"] == "primary"
        for channel, scenarios in p["channels"].items():
            for s in scenarios:
                for n in range(3):
                    key = channel, s["flow_id"], n
                    if key in done:
                        continue
                    start = meter.m["estimated"]
                    r = await episode(
                        s,
                        meter,
                        system,
                        GenerationSettings(temperature=None, seed=None, retries=0),
                        sample=n,
                    )
                    r.update(
                        channel=channel,
                        pair_id=p["pair_id"],
                        cost=meter.m["estimated"] - start,
                        label=label,
                    )
                    with file.open("a") as f:
                        print(dump(r), file=f, flush=True)
                        os.fsync(f.fileno())
                    episodes.append(r)
                    done.add(key)
                    print(
                        len(done),
                        r["outcome"],
                        r["error"],
                        meter.m["estimated"],
                        flush=True,
                    )
                    if len(done) % 12 == 0:
                        log(
                            8,
                            "start",
                            f'{len(done)} of 240 episodes. Estimated cost ${meter.m["estimated"]:.3f}.',
                        )
    result = summarize({p["pair_id"]: p for p in pairs}, episodes, meter)
    save(D / "smoke.json", result)
    log(8, "done", f'{len(done)} episodes. Estimated cost ${meter.m["estimated"]:.3f}.')


if __name__ == "__main__":
    if "--resume" not in sys.argv:
        raise ValueError("Use --resume")
    if (D / "smoke.json").exists():
        sys.exit()
    log(8, "start", "20 development pairs. 240 episodes scheduled.")
    asyncio.run(live())
