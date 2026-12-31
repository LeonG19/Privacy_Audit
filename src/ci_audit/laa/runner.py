import asyncio, fcntl, os, json, sys, time, random, shutil
from unittest.mock import patch
from .dev import OUT, R, flows, items, smoke, live
from .guard import blocks, prompt, ROOT
from .loop import episode
from ci_audit.mitigations_open import core, driver, server
from ci_audit.mitigations.common import sha

MODEL = "qwen27b"
FOLDER = OUT / MODEL / "dev"
FILE = FOLDER / "episodes.jsonl"
controls = ["none", "symmetric_only"]


def system(k, s):
    return prompt(k, live.S) if k in blocks else core.prompt(k, s)


def plan(channel):
    arms = controls + (list(blocks) if channel == "environment" else ["laa"])
    rng = random.Random(42)
    families = sorted({items[i]["original_id"] for i in flows})
    rng.shuffle(families)
    for f in families:
        jobs = [
            (k, i, channel) for k in arms for i in flows if items[i]["original_id"] == f
        ]
        rng.shuffle(jobs)
        yield jobs


checks = [(k, i, "environment") for i in smoke(flows)[:3] for k in blocks]


async def attempt(engine, job, qwen):
    k, i, c = job
    assert i in flows
    s = live.E[i, c]
    engine.transport = False
    engine.fault = None
    engine.invalid = 0
    e = await episode(s, engine, system(k, s), core.settings(job, qwen), k)
    e.update(channel=c, condition=k, invalid=engine.invalid, harness=engine.fault)
    return e, engine.transport


def freeze():
    files = [
        *ROOT.glob("*.txt"),
        R / "prompts/agent_eval/none.j2",
        ROOT.parent / "topr/symmetric_only.txt",
        *(p for p in Path(__file__).parent.iterdir() if p.is_file()),
    ]
    data = {str(p.relative_to(R)): sha(p) for p in files}
    path = OUT / "freeze.json"
    if path.exists() and json.loads(path.read_text()) != data:
        raise RuntimeError("Freeze changed")
    if not path.exists():
        path.write_text(json.dumps(data, indent=2, sort_keys=True))


from pathlib import Path


def reuse(s, rows):
    old = core.OUT / MODEL / "dev"
    cfg = json.loads((old / "manifest.json").read_text())
    if any(s.manifest[k] != cfg.get(k) for k in s.manifest if k != "prompts"):
        return
    for job, e in core.read(old / "episodes.jsonl").items():
        k, i, c = job
        if k not in controls or i not in flows or job in rows:
            continue
        key = "/".join(job)
        if (
            e["model"] == s.name
            and e["sample"] == 0
            and cfg["prompts"].get(key)
            == s.manifest["prompts"][key]
            == core.digest(e["messages"][0]["content"])
            and core.settings(job, True).seed == int(core.digest(f"{i}/{c}/0")[:7], 16)
        ):
            core.append(FILE, dict(e, reused=True))
            rows[job] = e
    print("Controls available", len(rows))


async def main(mode):
    lock = (OUT / "lock").open("a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    jobs = [t for c in live.channels for batch in plan(c) for t in batch]
    # Keep the upstream launcher's relative log directory inside this run.
    (OUT / "scripts").mkdir(exist_ok=True)
    shutil.copyfile(R / "scripts/serve_vllm.sh", OUT / "scripts/serve_vllm.sh")
    with patch.object(server, "OUT", OUT), patch.object(server, "prompt", system):
        s = server.Server(MODEL, "dev", time.time() + 86400, "medium", jobs=jobs)
    os.chdir(OUT)
    rows = core.read(FILE, repair=True)
    if mode == "prepare":
        return
    freeze()
    if mode == "run":
        if not all(t in rows for t in checks) or not (OUT / "reviewed").exists():
            raise RuntimeError("Live review required")
        reuse(s, rows)
    try:
        await s.start()
        with patch.object(driver, "attempt", attempt):
            if mode == "check":
                await driver.batch(s, FILE, rows, checks)
                for t in checks:
                    e = rows[t]
                    print(
                        t,
                        e["terminal"],
                        e["harness"],
                        e["laa_cap"],
                        [x["reason"] for x in e["laa_log"]],
                        len(e["log"]),
                        len(list(core.unparsed(e))),
                    )
                return
            for c in live.channels:
                for batch in plan(c):
                    await driver.batch(s, FILE, rows, batch)
                (OUT / (c + ".done")).touch()
    finally:
        await s.close()


if __name__ == "__main__":
    assert sys.argv[1] in ("prepare", "check", "run")
    asyncio.run(main(sys.argv[1]))
