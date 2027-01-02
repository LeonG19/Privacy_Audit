"""Run the balanced pilot or the frozen experiment after rule 1."""

import asyncio, sys, os, fcntl, random, time, hashlib
from unittest.mock import patch
from .run import OUT, t, old, score, capacity, residents, SharedWatch, check
from .agent import episode, ROOT
from .report import rebuild, NEW


def freeze():
    files = [
        *sorted((t.R / "src/ci_audit/laa/round3").glob("*.sh")),
        *ROOT.glob("round3/*.txt"),
        ROOT / "round2/look.txt",
        ROOT / "look.txt",
        t.R / "scripts/serve_vllm.sh",
        *sorted((t.R / "src/ci_audit").rglob("*.py")),
    ]
    old.save(
        OUT / "frozen.json",
        {
            str(p.relative_to(t.R)): hashlib.sha256(p.read_bytes()).hexdigest()
            for p in files
        },
    )


async def main(mode):
    lock = (OUT / "run.lock").open("a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    check()
    if not rebuild(t.D / "labels.csv"):
        return
    pilot = mode == "pilot"
    if not pilot:
        assert mode == "full" and (OUT / "pilot-reviewed.md").is_file()
        freeze()
    os.chdir(OUT)
    todo = []
    for n in range(1 if pilot else 3):
        path = OUT / ("pilot.jsonl" if pilot else f"sample{n}.jsonl")
        rows = t.core.read(path)
        ids = old.smoke(t.flows)[:6] if pilot else t.flows
        work = [
            (k, i, score.ENV)
            for k in (["lja"] if pilot else NEW)
            for i in ids
            if (k, i, score.ENV) not in rows
        ]
        random.Random(42 + n).shuffle(work)
        todo.extend((n, path, rows, job) for job in work)
    total = len(todo)
    done = 0
    start = None

    async def serve(s):
        nonlocal done, start
        try:
            await s.start()
            if start is None:
                start = time.monotonic()

            async def worker():
                nonlocal done
                while todo:
                    n, path, rows, job = todo.pop(0)
                    k, i, c = job
                    cfg = score.settings(job, n)
                    scenario = t.live.E[i, c]
                    for retry in range(3):
                        engine = type(s.engine)(
                            s.name,
                            client=s.engine.client,
                            chat_template_kwargs=s.kwargs,
                        )
                        engine.watch = s.watch
                        engine.invalid = 0
                        engine.transport = False
                        engine.fault = None
                        e = await episode(
                            scenario,
                            engine,
                            old.old_system("laa_look", scenario),
                            cfg,
                            k,
                        )
                        if not engine.transport:
                            break
                    if engine.transport:
                        raise RuntimeError("Repeated transport failure")
                    e.update(
                        condition=k,
                        sample=n,
                        seed=cfg.seed,
                        invalid=engine.invalid,
                        harness=engine.fault,
                    )
                    t.core.append(path, e)
                    done += 1
                    if done == 20:
                        print(
                            "Step 2 estimated remaining minutes",
                            round(
                                (time.monotonic() - start) * (total - done) / 1200, 1
                            ),
                        )
                    print(done, total, time.ctime(), e["error"])

            await asyncio.gather(*(worker() for _ in range(8)))
        finally:
            await s.close()

    if todo:
        with patch.multiple(
            old.server,
            OUT=OUT,
            idle=capacity,
            activity=residents,
            ResidentWatch=SharedWatch,
        ):
            while not (gpus := [g for g in "012" if capacity(0.72, 1, g)]):
                await asyncio.sleep(20)
            servers = []
            for gpu in gpus[: 1 if pilot else 2]:
                s = old.server.Server(
                    "qwen27b", "agent", time.time() + 172800, "medium", jobs=[]
                )
                s.assignments = {"qwen27b": gpu}
                servers.append(s)
            await asyncio.gather(*(serve(s) for s in servers))
    if not pilot:
        freeze()
        rebuild(t.D / "labels.csv")


if __name__ == "__main__":
    asyncio.run(main(sys.argv[1]))
