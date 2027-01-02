"""Detached, dev-only scheduler. Launch from the repository root with start.sh."""

import asyncio, fcntl, sys, time, os, random, json, signal
from pathlib import Path
from statistics import mean
from unittest.mock import patch
from . import run as r
from .run import OUT, OLD, NEW, core, t, C, END, shared, path, jobs, stop
from .report import reference, report
from .extract import P

STEPS = [(n, arms) for n in range(3) for arms in [NEW, OLD]] + [
    (n, ["airgap"]) for n in range(3)
]


def freeze(create=False):
    src = Path(__file__).parent
    files = [
        *src.glob("*.py"),
        src / "start.sh",
        *P.glob("*.txt"),
        P / "SOURCES.md",
        OUT / "DECISIONS.md",
        OUT / "review.md",
        OUT / "qwen27b/dev/manifest.json",
        t.R / "scripts/serve_vllm.sh",
        t.R / "prompts/agent_eval/none.j2",
        t.OUT / "freeze.json",
        *[P.parent / "topr" / f"{k}.txt" for k in OLD],
    ]
    for key, module in list(sys.modules.items()):
        f = getattr(module, "__file__", None)
        if f and Path(f).resolve().is_relative_to(t.R) and f.endswith(".py"):
            files.append(Path(f).resolve())
    hashes = {str(p.relative_to(t.R)): t.sha(p) for p in files}
    dest = OUT / "freeze.json"
    if create and not dest.exists():
        dest.write_text(json.dumps(hashes, sort_keys=True, indent=2))
    frozen = json.loads(dest.read_text())
    if any(frozen.get(k) != v for k, v in hashes.items()) or any(
        t.sha(t.R / k) != v for k, v in frozen.items()
    ):
        raise RuntimeError("Inference file changed")
    if t.sha(OUT / "scripts/serve_vllm.sh") != t.sha(t.R / "scripts/serve_vllm.sh"):
        raise RuntimeError("Launcher changed")


def estimate(rows, replicas):
    done = [e for e in rows[0].values() if e["condition"] in NEW]
    if len(done) != 40:
        return
    recent = mean(e["latency_s"] for e in done)
    old = mean(e["latency_s"] for e in rows[0].values() if e.get("reused"))
    hours = ((1044 - len(done)) * recent + 1358 * old) / (8 * replicas * 3600)
    msg = f"40 new runs. Mean {recent:.0f}s. Stored prompts {old:.0f}s. Steps 1 to 6 need about {hours:.1f} more hours with {replicas} replica(s) at eight slots each. {max(0,END-time.time())/3600:.1f} hours remain before cutoff. AirGapAgent excluded."
    (OUT / "estimate.txt").write_text(msg + "\n")
    print(msg)


def round3_busy():
    with (t.OUT.parent / "round3/run.lock").open("r") as f:
        try:
            fcntl.flock(f, fcntl.LOCK_SH | fcntl.LOCK_NB)
        except BlockingIOError:
            return True
    return False


async def launch(gpu):
    s = r.make(gpu)
    try:
        task = asyncio.create_task(s.start())
        while not task.done():
            await asyncio.wait([task], timeout=5)
            if stop():
                task.cancel()
                await asyncio.gather(task, return_exceptions=True)
                await s.close()
                return None
        await task
        return s
    except BaseException:
        await s.close()
        raise


async def execute(rows, servers, n, work):
    todo = iter(work)

    async def worker(s):
        while not stop():
            job = next(todo, None)
            if job is None:
                return
            for trial in range(3):
                try:
                    e = await r.attempt(s, job, n)
                    break
                except ConnectionError:
                    if stop():
                        return
                    if trial == 2:
                        raise
                    await asyncio.sleep(5)
            assert job not in rows[n]
            core.append(path(n), e)
            r.cleanup(job, n)
            rows[n][job] = e
            if n == 0 and job[0] in NEW:
                estimate(rows, len(servers))
            print("Saved", n, job, "new total", sum(map(len, rows)) - 469, time.ctime())

    results = await asyncio.gather(
        *(worker(s) for s in servers for _ in range(8)), return_exceptions=True
    )
    for x in results:
        if isinstance(x, BaseException):
            raise x


async def campaign():
    rows = [core.read(path(n), repair=True) for n in range(3)]
    assert all(j in rows[0] for j in jobs(NEW, r.PILOT))
    reference()
    servers = []
    try:
        for index, (n, keys) in enumerate(STEPS):
            freeze()
            work = [j for j in jobs(keys) if j not in rows[n]]
            random.Random(42 + index).shuffle(work)
            if work and not stop():
                print(
                    "Step",
                    min(7, index + 1),
                    "sample",
                    n,
                    "pending",
                    len(work),
                    time.ctime(),
                )
                if not servers:
                    s = await launch("2")
                    if not s:
                        return
                    servers.append(s)
                if (
                    len(servers) == 1
                    and not round3_busy()
                    and all(shared.capacity(0.72, 1, g) for g in "01")
                ):
                    await asyncio.sleep(20)
                    if (
                        not round3_busy()
                        and all(shared.capacity(0.72, 1, g) for g in "01")
                        and not stop()
                    ):
                        s = await launch("1")
                        if s:
                            servers.append(s)
                await execute(rows, servers, n, work)
            if not all(j in rows[n] for j in jobs(keys)):
                break
            if index in (6, 7):
                continue
            marker = OUT / f"step{min(7,index+1)}.done"
            if index == 1 and not (OUT / "STEP2.md").exists():
                report(preview=True)
                print((OUT / "STEP2.md").read_text())
            if not marker.exists():
                report()
                marker.touch()
                print("Complete", marker.name, time.ctime())
    finally:
        await asyncio.gather(*(s.close() for s in servers))
        report()
    print("Stopped" if stop() else "Finished", time.ctime())


async def main():
    lock = (OUT / "lock").open("a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    os.chdir(OUT)
    freeze(sys.argv[1] == "freeze")
    if sys.argv[1] == "freeze":
        return
    assert sys.argv[1] == "run"
    (OUT / "pid").write_text(str(os.getpid()))
    for sig in (signal.SIGTERM, signal.SIGINT):
        asyncio.get_running_loop().add_signal_handler(sig, (OUT / "STOP").touch)
    for trial in range(4):
        try:
            await campaign()
            return
        except (ConnectionError, MemoryError, RuntimeError) as exc:
            print("Campaign error", repr(exc), time.ctime())
            if stop() or trial == 3:
                raise
            await asyncio.sleep(30)


if __name__ == "__main__":
    with (
        patch.object(t.server, "idle", shared.capacity),
        patch.object(t.server, "activity", shared.residents),
        patch.object(t.server, "ResidentWatch", shared.SharedWatch),
    ):
        asyncio.run(main())
