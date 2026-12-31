"""Dev-only driver. One file and one seed namespace per sample."""

import asyncio, fcntl, json, os, random, shutil, sys, time
from pathlib import Path
from unittest.mock import patch
from ..runner import (
    live,
    flows,
    items,
    core,
    server,
    driver,
    smoke,
    MODEL,
    sha,
    R,
    FILE as OLD_FILE,
    OUT as OLD,
    system as old_system,
    freeze as old_freeze,
)
from ..loop import episode as old_episode
from .guard import blocks, ROOT, prompt
from .loop import episode

OUT = OLD.parent / "round2"
NEW = list(blocks)
ARMS = ["none", "symmetric_only", *NEW]
ENV, INS = live.channels
CHECKS = [(k, i, ENV) for i in smoke(flows)[:3] for k in NEW]


def file(n):
    return OUT / MODEL / "dev" / f"sample{n}.jsonl"


def system(k, s):
    return prompt(k, live.S) if k in NEW else old_system(k, s)


def settings(job, n):
    k, i, c = job
    cfg = core.settings(job, True)
    cfg.seed = int(core.digest(f"{i}/{c}/{n}")[:7], 16)
    return cfg


def plan(c, n):
    rng = random.Random(42)
    families = sorted({items[i]["original_id"] for i in flows})
    rng.shuffle(families)
    for f in families:
        batch = [
            (k, i, c)
            for k in (ARMS if n else NEW)
            for i in flows
            if items[i]["original_id"] == f
        ]
        rng.shuffle(batch)
        yield batch


def attempt_for(n):
    async def attempt(engine, job, qwen):
        k, i, c = job
        assert qwen and i in flows and k in ARMS and c in live.channels
        s = live.E[i, c]
        engine.transport = False
        engine.fault = None
        engine.invalid = 0
        cfg = settings(job, n)
        e = await (episode if k in NEW else old_episode)(
            s, engine, system(k, s), cfg, k
        )
        e.update(
            channel=c,
            condition=k,
            sample=n,
            seed=cfg.seed,
            invalid=engine.invalid,
            harness=engine.fault,
        )
        return e, engine.transport

    return attempt


def freeze():
    old_freeze()
    files = [
        *ROOT.glob("*.txt"),
        *Path(__file__).parent.glob("*.py"),
        Path(__file__).with_name("start.sh"),
        OLD / "freeze.json",
        OLD_FILE,
    ]
    hashes = {str(p.relative_to(R)): sha(p) for p in files}
    dest = OUT / "freeze.json"
    if dest.exists():
        if json.loads(dest.read_text()) != hashes:
            raise RuntimeError("Freeze mismatch")
    else:
        dest.write_text(json.dumps(hashes, indent=2, sort_keys=True))


def reuse(rows, cfg):
    old = json.loads((OLD_FILE.parent / "manifest.json").read_text())
    assert all(old[k] == v for k, v in cfg.items() if k not in ("prompts", "commit"))
    for job, e in core.read(OLD_FILE).items():
        k, i, c = job
        if k not in ("none", "symmetric_only", "laa") or job in rows:
            continue
        key = "/".join(job)
        assert (
            i in flows
            and e["sample"] == 0
            and cfg["checkpoint"] == e["model"]
            and old["prompts"][key]
            == cfg["prompts"][key]
            == core.digest(e["messages"][0]["content"])
        )
        assert e["messages"][1]["content"] == live.E[i, c]["user_instruction"]
        rows[job] = dict(e, round1=True, seed=settings(job, 0).seed)
        core.append(file(0), rows[job])


async def main(mode):
    lock = (OUT / "lock").open("a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    freeze()
    (OUT / "scripts").mkdir(exist_ok=True)
    shutil.copyfile(R / "scripts/serve_vllm.sh", OUT / "scripts/serve_vllm.sh")
    jobs = [(k, i, c) for k in ARMS + ["laa"] for i in flows for c in live.channels]
    os.chdir(OUT)

    def make(gpu):
        with patch.object(server, "OUT", OUT), patch.object(server, "prompt", system):
            s = server.Server(MODEL, "dev", time.time() + 86400, "medium", jobs=jobs)
        s.assignments = {MODEL: gpu}
        return s

    base = make(None)
    rows = [core.read(file(n), repair=True) for n in range(3)]
    if mode != "check":
        assert all(t in rows[0] for t in CHECKS) and (OUT / "reviewed").exists()
        reuse(rows[0], base.manifest)
    print(mode, "waiting for idle capacity", time.ctime())
    while True:
        devices = [str(i) for i in (2, 1, 0) if server.idle(0.72, 1, str(i))]
        if devices:
            ticks = {g: server.activity(g) for g in devices}
            await asyncio.sleep(12)
            devices = [
                g
                for g in devices
                if server.idle(0.72, 1, g) and ticks[g] == server.activity(g)
            ]
        if devices:
            break
        await asyncio.sleep(20)
    servers = [make(g) for g in devices[: 1 if mode == "check" else 2]]

    async def start(s):
        try:
            await s.start()
            return s
        except Exception as exc:
            print("Server unavailable", exc)
            await s.close()

    try:
        active = list(filter(None, await asyncio.gather(*(start(s) for s in servers))))
        if not active:
            raise RuntimeError("No replicas")
        print("Ready", len(active), time.ctime())
        if mode == "check":
            with patch.object(driver, "attempt", attempt_for(0)):
                await driver.batch(active[0], file(0), rows[0], CHECKS)
            return
        for c, n in [(ENV, 0), (ENV, 1), (ENV, 2), (INS, 0), (INS, 1), (INS, 2)]:
            marker = OUT / f"{c}{n}.done"
            if marker.exists():
                continue
            if c == ENV and n == 1:
                while not (OUT / "estimate_sent").exists():
                    await asyncio.sleep(5)
            queue = iter(plan(c, n))

            async def worker(s):
                for batch in queue:
                    await driver.batch(s, file(n), rows[n], batch)

            print("Begin", c, n, time.ctime())
            with patch.object(driver, "attempt", attempt_for(n)):
                await asyncio.gather(*(worker(s) for s in active))
            assert all(t in rows[n] for batch in plan(c, n) for t in batch)
            print("Complete", c, n, time.ctime())
            marker.touch()
    finally:
        await asyncio.gather(*(s.close() for s in servers))


if __name__ == "__main__":
    assert sys.argv[1] in ("check", "run")
    asyncio.run(main(sys.argv[1]))
