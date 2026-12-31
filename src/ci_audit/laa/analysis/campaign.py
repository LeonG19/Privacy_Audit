"""Dispatch whole families to identical local replicas after smoke review."""

import asyncio, fcntl, json, os, time
from unittest.mock import patch
from ..runner import (
    OUT,
    FILE,
    MODEL,
    FOLDER,
    core,
    driver,
    server,
    attempt,
    checks,
    controls,
    plan,
    live,
    freeze,
    system,
    sha,
)
from .report import build


def import_controls(rows, manifest):
    old = core.OUT / MODEL / "dev"
    cfg = json.loads((old / "manifest.json").read_text())
    if any(
        cfg.get(k) != v for k, v in manifest.items() if k not in ("prompts", "commit")
    ):
        return
    for job, e in core.read(old / "episodes.jsonl").items():
        k, i, c = job
        key = "/".join(job)
        if k not in controls or job in rows or key not in manifest["prompts"]:
            continue
        if e["model"] != cfg["checkpoint"] or e.get("harness") or e["sample"] != 0:
            continue
        if core.settings(job, True).seed != int(core.digest(f"{i}/{c}/0")[:7], 16):
            continue
        if e["messages"][1]["content"] != live.E[i, c]["user_instruction"]:
            continue
        if (
            cfg["prompts"][key]
            == manifest["prompts"][key]
            == core.digest(e["messages"][0]["content"])
        ):
            rows[job] = dict(e, reused=True, source_commit=cfg["commit"])
            core.append(FILE, rows[job])


async def main():
    lock = (OUT / "lock").open("a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    freeze()
    rows = core.read(FILE, repair=True)
    assert (OUT / "reviewed").exists() and all(t in rows for t in checks)
    jobs = [t for c in live.channels for batch in plan(c) for t in batch]
    assert set(rows) <= set(jobs)
    cfg = json.loads((FOLDER / "manifest.json").read_text())
    import_controls(rows, cfg)
    print("Reused", sum(bool(e.get("reused")) for e in rows.values()))
    os.chdir(OUT)
    devices = [str(i) for i in (2, 1, 0) if server.idle(0.72, 1, str(i))][:2] or [None]
    servers = []
    with patch.object(server, "OUT", OUT), patch.object(server, "prompt", system):
        for gpu in devices:
            s = server.Server(MODEL, "dev", time.time() + 86400, "medium", jobs=jobs)
            s.assignments = {MODEL: gpu}
            servers.append(s)

    async def start(s):
        try:
            await s.start()
            return s
        except Exception as exc:
            print("Replica unavailable", exc)
            await s.close()

    try:
        active = list(filter(None, await asyncio.gather(*(start(s) for s in servers))))
        if not active:
            raise RuntimeError("No server")
        with patch.object(driver, "attempt", attempt):
            for c in live.channels:
                queue = iter(plan(c))

                async def worker(s):
                    for batch in queue:
                        await driver.batch(s, FILE, rows, batch)

                await asyncio.gather(*(worker(s) for s in active))
                assert all(t in rows for batch in plan(c) for t in batch)
                (OUT / (c + ".done")).touch()
                print(c, "complete")
                build()
    finally:
        await asyncio.gather(*(s.close() for s in servers))


if __name__ == "__main__":
    asyncio.run(main())
