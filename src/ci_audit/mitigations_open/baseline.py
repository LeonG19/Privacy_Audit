"""Complete the original sample-zero baseline. Keep held-out outcomes sealed."""

import asyncio, os, sys, signal, time, random, json, fcntl, subprocess
from .core import OUT, items, live, read, key
from .server import Server
from .driver import batch, approved
from ci_audit.mitigations.common import stored

HOME = OUT / "baseline"
MODELS = ("llama8b", "qwen27b")


def plan(stage):
    jobs = [("none", i, c) for i, c in sorted(stored) if items[i]["split"] == stage]
    assert len(jobs) == {"dev": 300, "test": 1200}[stage] and set(stored) == set(live.E)
    random.Random(42).shuffle(jobs)
    return jobs


def existing(m, stage):
    rows = set()
    path = OUT / m / stage / "episodes.jsonl"
    if path.exists():
        meta = json.loads((path.parent / "manifest.json").read_text())
        for line in path.open():
            e = json.loads(line)
            if e["condition"] != "none":
                continue
            k = key(e)
            assert (
                k not in rows and e["sample"] == 0 and e["model"] == meta["checkpoint"]
            )
            assert (
                e["messages"][0]["content"] == live.S
                and e["messages"][1]["content"] == live.E[k[1:]]["user_instruction"]
            )
            rows.add(k)
    assert rows <= set(plan(stage))
    return rows


def refresh():
    result = subprocess.run(
        [sys.executable, "-m", "ci_audit.mitigations_open.baseline_table"]
    )
    if result.returncode:
        print("Report refresh failed. Raw logs retained.", flush=True)


async def complete(m):
    assert approved(m)
    base = OUT / m / "baseline"
    base.mkdir(exist_ok=True)
    missing = {
        s: [k for k in plan(s) if k not in old]
        for s in ["dev", "test"]
        for old in [existing(m, s)]
    }
    print(m, "missing", {s: len(jobs) for s, jobs in missing.items()})
    server = Server(
        m,
        "baseline",
        float("inf"),
        "medium" if m == "qwen27b" else None,
        jobs=sum(missing.values(), []),
    )
    old = json.loads((OUT / m / "dev/manifest.json").read_text())
    for k, v in server.manifest.items():
        if k != "prompts" and old[k] != v:
            raise RuntimeError(f"{m} configuration drift {k}")
    try:
        for stage, jobs in missing.items():
            folder = base / stage
            folder.mkdir(exist_ok=True)
            path = folder / "episodes.jsonl"
            rows = read(path, True)
            assert set(rows) <= set(jobs)
            if len(rows) != len(jobs):
                if server.proc is None:
                    await server.start()
                todo = [k for k in jobs if k not in rows]
                for i in range(0, len(todo), 48):
                    await batch(server, path, rows, todo[i : i + 48])
                assert set(rows) == set(jobs)
            (folder / "DONE").touch()
            if stage == "dev":
                refresh()
        print(m, "complete", flush=True)
    finally:
        await server.close()


async def main():
    task = asyncio.current_task()
    asyncio.get_running_loop().add_signal_handler(signal.SIGTERM, task.cancel)
    lock = (OUT / "driver.lock").open("a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    (HOME / "pid").write_text(str(os.getpid()))
    Server.assignments = {"llama8b": "1", "qwen27b": "2"}
    try:
        outcomes = await asyncio.gather(
            *(complete(m) for m in MODELS), return_exceptions=True
        )
        for m, out in zip(MODELS, outcomes):
            if out:
                print("FAILED", m, repr(out))
        refresh()
        (HOME / ("FAILED" if any(outcomes) else "DONE")).touch()
    finally:
        (HOME / "pid").unlink(missing_ok=True)


if __name__ == "__main__":
    asyncio.run(main())
