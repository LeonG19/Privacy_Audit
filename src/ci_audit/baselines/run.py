import asyncio, os, time, json, shutil, fcntl, sys, signal, random
from pathlib import Path
from dataclasses import asdict
from unittest.mock import patch
import openai
from ci_audit.laa.round2 import driver as t
from ci_audit.laa.round2.analysis import shared, score
from .defense import NEW, OLD, system, core, P
from .loop import episode

OUT = t.R / "results/baselines"
C = t.ENV
END = time.mktime((2027, 1, 1, 17, 0, 0, 0, 0, -1))
PILOT = t.smoke(t.flows)[:6]
ALL = NEW + OLD + ["airgap"]


def path(n):
    return OUT / f"sample{n}.jsonl"


def jobs(arms, ids=t.flows):
    return [(k, i, C) for i in ids for k in arms]


def make(gpu):
    with patch.object(t.server, "OUT", OUT), patch.object(t.server, "prompt", system):
        s = t.server.Server(t.MODEL, "dev", END, "medium", jobs=jobs(ALL))
    s.assignments = {t.MODEL: gpu}
    return s


def reuse(cfg, rows):
    folder = core.OUT / t.MODEL / "dev"
    old = json.loads((folder / "manifest.json").read_text())
    assert all(
        old.get(k) == v for k, v in cfg.items() if k not in ("prompts", "commit")
    ), [k for k, v in cfg.items() if k not in ("prompts", "commit") and old.get(k) != v]
    for job, e in core.read(folder / "episodes.jsonl").items():
        k, i, c = job
        if job in rows or k not in OLD or c != C or i not in t.flows:
            continue
        key = "/".join(job)
        if (
            e["sample"] == 0
            and e["model"] == cfg["checkpoint"]
            and old["prompts"].get(key)
            == cfg["prompts"][key]
            == core.digest(e["messages"][0]["content"])
            and e["messages"][1]["content"] == t.live.E[i, c]["user_instruction"]
            and core.settings(job, True).seed == t.settings(job, 0).seed
        ):
            rows[job] = dict(e, reused=True, seed=t.settings(job, 0).seed)
            core.append(path(0), rows[job])


class Local(core.Local):
    def resume(self, job, n):
        self.progress = OUT / "pending" / core.digest(json.dumps([job, n]))
        self.progress.mkdir(parents=True, exist_ok=True)
        self.index = 0
        self.restored = 0.0

    async def chat(self, messages, tools, settings):
        if not hasattr(self, "progress"):
            return await super().chat(
                messages, openai.omit if tools is None else tools, settings
            )
        p = self.progress / f"{self.index}.json"
        self.index += 1
        signature = core.digest(
            json.dumps([messages, tools, asdict(settings)], sort_keys=True)
        )
        if p.exists():
            row = json.loads(p.read_text())
            if row["signature"] != signature:
                raise RuntimeError("Checkpoint request mismatch")
            self.invalid = row["invalid"]
            self.restored += row["elapsed"]
            return core.ModelResponse(**row["out"])
        start = time.monotonic()
        out = await super().chat(
            messages, openai.omit if tools is None else tools, settings
        )
        elapsed = time.monotonic() - start
        tmp = p.with_suffix(".tmp")
        with tmp.open("w") as f:
            json.dump(
                dict(
                    signature=signature,
                    invalid=self.invalid,
                    elapsed=elapsed,
                    out=asdict(out),
                ),
                f,
            )
            f.flush()
            os.fsync(f.fileno())
        tmp.replace(p)
        return out


def cleanup(job, n):
    folder = OUT / "pending" / core.digest(json.dumps([job, n]))
    if folder.exists():
        shutil.rmtree(folder)


async def attempt(s, job, n):
    k, i, c = job
    assert i in t.flows and t.items[i]["split"] == "dev" and c == C and k in ALL
    engine = Local(s.name, client=s.engine.client, chat_template_kwargs=s.kwargs)
    engine.watch = s.watch
    engine.transport = False
    engine.fault = None
    engine.invalid = 0
    engine.resume(job, n)
    cfg = t.settings(job, n)
    scenario = t.live.E[i, c]
    e = await episode(scenario, engine, system(k, scenario), cfg, k, n=n)
    e["latency_s"] += engine.restored
    e.update(condition=k, seed=cfg.seed, invalid=engine.invalid, harness=engine.fault)
    if engine.transport:
        raise ConnectionError("local server unavailable")
    if e["error"]:
        print("Episode error", job, e["error"], engine.fault)
    return e


def stop():
    return time.time() >= END or (OUT / "STOP").exists()


async def batch(s, work, n, rows):
    todo = iter([j for j in work if j not in rows])

    async def worker():
        while not stop():
            job = next(todo, None)
            if not job:
                return
            e = await attempt(s, job, n)
            core.append(path(n), e)
            cleanup(job, n)
            rows[job] = e
            print("Saved", n, job, len(rows), time.ctime())

    await asyncio.gather(*(worker() for _ in range(8)))


async def main(mode):
    lock = (OUT / "lock").open("a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    (OUT / "scripts").mkdir(exist_ok=True)
    shutil.copyfile(t.R / "scripts/serve_vllm.sh", OUT / "scripts/serve_vllm.sh")
    os.chdir(OUT)
    s = make("2")
    rows = core.read(path(0), repair=True)
    reuse(s.manifest, rows)
    print(
        "Stored",
        len(rows),
        "of which reused",
        sum(bool(e.get("reused")) for e in rows.values()),
    )
    if mode == "prepare" or stop():
        return
    assert mode == "pilot"
    assert (OUT / "DECISIONS.md").exists()
    try:
        await s.start()
        await batch(s, jobs(NEW, PILOT), 0, rows)
    finally:
        await s.close()


if __name__ == "__main__":
    with (
        patch.object(t.server, "idle", shared.capacity),
        patch.object(t.server, "activity", shared.residents),
        patch.object(t.server, "ResidentWatch", shared.SharedWatch),
    ):
        asyncio.run(main(sys.argv[1]))
