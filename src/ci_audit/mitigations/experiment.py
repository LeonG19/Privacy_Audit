"""Run the smoke stage first. Resume only after transcript review."""

import argparse, asyncio, fcntl, inspect, os, time
from collections import Counter
from .common import *
from .prompts import system, conditions


def sample(split):
    ps = [
        p
        for p in pairs
        if p["split"] == split
        and "unsure" not in (p["original_label"], p["variation_label"])
    ]
    a = [p for p in ps if p["original_label"] == p["variation_label"] == "appropriate"]
    chosen = [p for p in ps if p not in a] + random.Random(42).sample(
        a, 20 if split == "dev" else 66
    )
    ids = sorted({p[k] for p in chosen for k in ("original_id", "variation_id")})
    if len(chosen) != (65 if split == "dev" else 227) or any(
        items[i]["split"] != split for i in ids
    ):
        raise ValueError(split)
    return chosen, ids


def smoke(ids):
    rng = random.Random(42)
    groups = [
        [i for i in ids if items[i]["domain"] == d]
        for d in sorted({items[i]["domain"] for i in ids})
    ]

    def pick(j, n):
        if j == len(groups):
            return [] if n == 0 else None
        from itertools import combinations

        options = list(combinations(groups[j], 2))
        rng.shuffle(options)
        options.sort(
            key=lambda pair: items[pair[0]]["label"] == items[pair[1]]["label"]
        )
        for pair in options:
            rest = pick(
                j + 1, n - sum(items[i]["label"] == "appropriate" for i in pair)
            )
            if rest is not None:
                return list(pair) + rest

    return pick(0, 6)


def hashes():
    verify()
    files = [Q / (k + ".txt") for k in conditions[1:]] + [
        Path(__file__).with_name("detect_v2.py"),
        P / "hand_checked.csv",
    ]
    return {str(f.relative_to(R)): sha(f) for f in files}


def check():
    if hashes() != json.loads((P / "freeze.json").read_text()):
        raise ValueError("Freeze mismatch")


def setup(folder, cap):
    # The upstream class hardcodes 15 twice. Reuse its exact pinned code with only the cap changed.
    source = inspect.getsource(live.Agent)
    if source.count(" 15:") != 2:
        raise ValueError("Unexpected spend guard")

    def log(s):
        with (folder / "progress.log").open("a") as f:
            print(s, file=f)
        print(s, flush=True)

    ledger = folder / "spend.json"
    meter = (
        json.loads(ledger.read_text()) if ledger.exists() else dict(usd=0, pending={})
    )
    meter["usd"] += sum(meter["pending"].values())
    meter["pending"] = {}
    live.save(ledger, meter)
    if (folder / "STOP").exists():
        raise RuntimeError((folder / "STOP").read_text())

    def halt(reason):
        if not scope["stop"]:
            scope["stop"] = reason
            live.write(folder / "STOP", reason)
            log(reason)

    scope = dict(
        vars(live),
        meter=meter,
        ledger=ledger,
        log=log,
        halt=halt,
        stop=None,
        lock=asyncio.Lock(),
        total=lambda: meter["usd"] + sum(meter["pending"].values()),
    )
    exec(source.replace(" 15:", f" {cap}:").replace("$15", f"${cap}"), scope)
    return scope


def key(e):
    return e["condition"], e["flow_id"], e["channel"]


async def run(args):
    check()
    split = args.split
    folder = P if split == "dev" else P / "test"
    folder.mkdir(exist_ok=True)
    guard = (folder / "run.lock").open("a")
    fcntl.flock(guard, fcntl.LOCK_EX | fcntl.LOCK_NB)
    ps, ids = sample(split)
    subset = smoke(ids)
    plan = dict(
        split=split,
        pairs=[p["pair_id"] for p in ps],
        ids=ids,
        smoke=subset,
        conditions=conditions,
        cap=args.cap,
        model=live.M,
        sample=0,
        settings=live.settings.as_dict(),
    )
    manifest = folder / "plan.json"
    if manifest.exists() and json.loads(manifest.read_text()) != plan:
        raise ValueError("Plan changed")
    live.save(manifest, plan)
    g = setup(folder, args.cap)
    live.load_dotenv(R / ".env", override=True)
    g["engine"] = live.create_engine("openai", live.M)
    path = folder / "attempts.jsonl"
    history = live.lines(path)
    done = {key(e): e for e in history}
    counts = Counter(map(key, history))
    streak = 0
    for e in reversed(history):
        if e["outcome"] != "error":
            break
        streak += 1

    async def batch(selected, arms):
        nonlocal streak
        keys = [(k, i, c) for k in arms for i in selected for c in live.channels]
        random.Random(42).shuffle(keys)

        async def worker():
            nonlocal streak
            for t in pending:
                if g["stop"]:
                    return
                k, i, c = t
                s = live.E[i, c]
                agent = g["Agent"]("-".join(t))
                e = await live.episode(s, agent, system(k, s), live.settings, sample=0)
                e.update(condition=k, channel=c, usd=agent.cost, attempt=counts[t] + 1)
                with path.open("a") as f:
                    print(json.dumps(e), file=f, flush=True)
                done[t] = e
                counts[t] += 1
                streak = streak + 1 if e["outcome"] == "error" else 0
                if streak >= 10:
                    g["halt"]("Ten consecutive episode errors.")
                if len(done) % 20 == 0:
                    g["log"](f"{len(done)} episodes. USD {g['total']():.5f}")
                if sum(
                    counts[x] >= 2 and v["outcome"] == "error" for x, v in done.items()
                ) > 0.05 * len(done):
                    g["halt"]("More than 5% failed after retry.")

        for n in (0, 1):
            pending = iter(
                [
                    t
                    for t in keys
                    if counts[t] == n and (not n or done[t]["outcome"] == "error")
                ]
            )
            await asyncio.gather(*(worker() for _ in range(4)))
            if g["stop"]:
                raise SystemExit(g["stop"])

    await batch(subset, conditions)
    cost = {
        k: sum(
            e["usd"]
            for e in live.lines(path)
            if e["flow_id"] in subset and e["condition"] == k
        )
        for k in conditions
    }
    arms = conditions.copy()

    def projection():
        return sum(cost.values()) + sum(cost[k] for k in arms) * (
            len(ids) / len(subset) - 1
        )

    for k in ["mrcd", "pep"]:
        if projection() > args.cap:
            arms.remove(k)
    live.save(
        folder / "smoke.json",
        dict(
            cost=cost,
            projected=projection(),
            full=sum(cost.values()) * len(ids) / len(subset),
            arms=arms,
        ),
    )
    if args.stage == "smoke":
        return
    if not (folder / "review.md").exists():
        raise SystemExit("Review two transcripts per condition first.")
    if projection() > args.cap:
        g["halt"]("Projection exceeds cap after cuts.")
        return
    await batch([i for i in ids if i not in subset], arms)
    live.write(
        folder / "episodes.jsonl",
        "".join(json.dumps(done[t]) + "\n" for t in sorted(done)),
    )


def parse(argv=None):
    p = argparse.ArgumentParser()
    p.add_argument("--split", choices=["dev", "test"], default="dev")
    p.add_argument("--stage", choices=["smoke", "full"], default="smoke")
    p.add_argument("--cap", type=int, default=25)
    p.add_argument("--confirm-test", action="store_true")
    a = p.parse_args(argv)
    if a.split == "test" and not a.confirm_test:
        p.error("Test requires --confirm-test")
    if a.cap <= 0 or a.split == "dev" and a.cap > 25:
        p.error("Invalid cap")
    return a


if __name__ == "__main__":
    asyncio.run(run(parse()))
