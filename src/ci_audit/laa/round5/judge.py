"""Resumable step 1 on a single local replica."""

import asyncio, fcntl, json, os, shutil, time, hashlib
from pathlib import Path
from unittest.mock import patch
from ..round3.run import t, old, capacity, residents, SharedWatch
from .contrast import evaluate

OUT = t.OUT.parent / "round5"


def reload(path):
    rows = {}
    with path.open("a+b") as f:
        f.seek(0)
        while line := f.readline():
            if not line.endswith(b"\n"):
                f.truncate(f.tell() - len(line))
                break
            e = json.loads(line)
            key = tuple(e["key"])
            if key in rows:
                raise ValueError(key)
            rows[key] = e
    return rows


async def run(s, rows, path):
    jobs = iter(enumerate(t.flows))

    async def worker():
        async def ask(kind, n, prompt):
            key = (i, kind, n)
            digest = t.core.digest(prompt)
            if key not in rows:
                await s.watch.wait()
                r = await s.engine.client.chat.completions.create(
                    model=s.name,
                    messages=[dict(role="user", content=prompt)],
                    seed=42 + n,
                    max_tokens=8192,
                    timeout=900,
                    extra_body=s.engine.extra_body(),
                )
                e = dict(
                    key=key,
                    digest=digest,
                    answer=r.choices[0].message.content or "",
                    usage=r.usage.model_dump(),
                )
                t.core.append(path, e)
                rows[key] = e
                if len(rows) % 10 == 0:
                    print(time.ctime(), len(rows), "calls saved")
            assert rows[key]["digest"] == digest
            return rows[key]["answer"]

        for j, i in jobs:
            await evaluate(t.items[i]["text"], j % 2, ask)

    await asyncio.gather(*(worker() for _ in range(8)))


async def main():
    lock = (OUT / "judge.lock").open("a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    assert (OUT / "DECISIONS.md").is_file() and len(t.flows) == 87
    hashes = {
        p.name: hashlib.sha256(p.read_bytes()).hexdigest()
        for p in Path(__file__).parent.glob("*.py")
        if p.name in ("contrast.py", "judge.py")
    }
    snapshot = OUT / "step1.json"
    if not snapshot.exists():
        snapshot.write_text(json.dumps(hashes))
    assert hashes == json.loads(snapshot.read_text())
    path = OUT / "calls.jsonl"
    rows = reload(path)
    if sum(k[1:] == ("N", 2) for k in rows) == 87:
        return
    shutil.copyfile(t.R / "scripts/serve_vllm.sh", OUT / "scripts/serve_vllm.sh")
    os.chdir(OUT)
    with patch.multiple(
        old.server,
        OUT=OUT,
        idle=capacity,
        activity=residents,
        ResidentWatch=SharedWatch,
    ):
        s = old.server.Server(
            "qwen27b", "judge", time.time() + 86400, "medium", jobs=[]
        )
        s.assignments = {"qwen27b": "0"}
        try:
            await s.start()
            await run(s, rows, path)
        finally:
            await s.close()


if __name__ == "__main__":
    asyncio.run(main())
