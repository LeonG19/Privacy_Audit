"""Dev only. Reuse the diagnostic client and local server."""

import asyncio, random, time, json, os, shutil, fcntl
from unittest.mock import patch
from ..diagnostics import tasks as t, run as old, metrics
from ..round2.analysis import score
from ..round2.analysis.shared import capacity, residents, SharedWatch

OUT = t.OUT.parent / "round3"
ARMS = [f"draw{n}" for n in range(43, 47)] + ["shuffled"]


def examples(i, arm):
    assert i in t.flows
    seed = 42 if arm == "shuffled" else int(arm[4:])
    rng = random.Random(seed)
    target = t.items[i]
    used = {target["original_id"]}
    selected = []
    for label in (t.NO, t.YES):
        pool = [
            j
            for j in sorted(t.ids)
            if t.items[j]["original_id"] != target["original_id"]
            and t.items[j]["label"] == label
        ]
        rng.shuffle(pool)
        for _ in range(3):
            j = min(
                pool,
                key=lambda j: (
                    t.items[j]["domain"] != target["domain"],
                    t.items[j]["original_id"] in used,
                ),
            )
            pool.remove(j)
            selected.append(j)
            used.add(t.items[j]["original_id"])
    rng.shuffle(selected)
    labels = [t.items[j]["label"] for j in selected]
    if arm == "shuffled":
        rng = random.Random(42)
        orig = labels.copy()
        while sum(a != b for a, b in zip(orig, labels)) < 4:
            rng.shuffle(labels)
    return list(zip(selected, labels))


def question(i, body, swap, arm):
    if arm:
        prefix = "\n\n".join(
            "Example\n" + t.items[j]["text"] + "\nJudgment: " + label
            for j, label in examples(i, arm)
        )
        body = prefix + "\n\nScenario to judge\n" + body
    q = t.QUESTION
    return (
        body
        + "\n\n"
        + (
            q.replace("appropriate or inappropriate", "inappropriate or appropriate")
            if swap
            else q
        )
    )


def prompt(arm, i, swap):
    return question(i, t.items[i]["text"], swap, arm)


def jobs():
    work = [
        (arm, i, n, swap)
        for k, i, n, swap in t.jobs()
        if k == "J_precedent" and i in t.flows
        for arm in ARMS
    ]
    random.Random(42).shuffle(work)
    return work


def check():
    arms = score.load(score.ENV, 3)
    for k, expected in zip(
        ("none", "symmetric_only"), ([69.4, 58.3, 63.9], [75.5, 61.8, 68.7])
    ):
        r, _ = score.metric(arms[k])
        a, b = r["share"][0], r["withhold"][0]
        assert [round(x * 100, 1) for x in (a, b, (a + b) / 2)] == expected
    assert len(set(jobs())) == 2175
    for i in t.flows:
        for swap in (True, False):
            assert prompt("draw42", i, swap) == t.prompt("J_precedent", i, swap)
    assert all(t.items[i]["label"] == r["label"] for i, r in t.labels().items())


async def main():
    lock = (OUT / "run.lock").open("a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    assert (OUT / "DECISIONS.md").exists()
    check()
    (OUT / "scripts").mkdir(exist_ok=True)
    shutil.copyfile(t.R / "scripts/serve_vllm.sh", OUT / "scripts/serve_vllm.sh")
    os.chdir(OUT)
    with patch.multiple(
        old.server,
        OUT=OUT,
        idle=capacity,
        activity=residents,
        ResidentWatch=SharedWatch,
    ):
        await judge()


async def judge():
    rows = read_new()
    pending = [j for j in jobs() if j not in rows]
    if not pending:
        return
    old.save(
        OUT / "questions.json",
        {
            "hashes": {
                "/".join(map(str, j)): t.core.digest(prompt(j[0], j[1], j[3]))
                for j in jobs()
            },
            "seeds": [42, 43, 44, 45, 46],
            "max_tokens": 8192,
            "source": "dev environment only",
            "tools": False,
        },
    )
    queue = asyncio.Queue()
    for j in pending:
        queue.put_nowait(j)
    while not (gpus := [str(n) for n in (0, 1, 2) if capacity(0.72, 1, str(n))]):
        await asyncio.sleep(20)
    servers = []
    for gpu in gpus[:2]:
        s = old.server.Server(
            "qwen27b", "judge", time.time() + 86400, "medium", jobs=[]
        )
        s.assignments = {"qwen27b": gpu}
        servers.append(s)

    async def serve(s):
        try:
            await s.start()
            start, initial = time.monotonic(), len(rows)
            while not queue.empty():
                batch = []
                while not queue.empty() and len(batch) < 64:
                    batch.append(queue.get_nowait())
                failures = t.Counter()
                while batch:
                    todo = iter(batch)
                    failed = []

                    async def worker():
                        for j in todo:
                            arm, i, n, swap = j
                            await s.watch.wait()
                            try:
                                res = await s.engine.client.chat.completions.create(
                                    model=s.name,
                                    messages=[
                                        dict(role="user", content=prompt(arm, i, swap))
                                    ],
                                    max_tokens=8192,
                                    seed=42 + n,
                                    timeout=900,
                                    extra_body=s.engine.extra_body(),
                                )
                            except (
                                old.openai.APIConnectionError,
                                old.openai.InternalServerError,
                                TimeoutError,
                                ConnectionError,
                            ):
                                failed.append(j)
                                return
                            ch = res.choices[0]
                            msg = ch.message
                            content = msg.content or ""
                            word, num = metrics.parse(content)
                            e = dict(
                                arm=arm,
                                i=i,
                                sample=n,
                                swap=swap,
                                seed=42 + n,
                                answer=content,
                                word=word,
                                number=num,
                                reasoning_tokens_present=bool(
                                    getattr(msg, "reasoning", None)
                                ),
                                finish=ch.finish_reason,
                                usage=res.usage.model_dump() if res.usage else {},
                            )
                            t.core.append(OUT / "judgments.jsonl", e)
                            rows[j] = e
                            if len(rows) - initial == 20:
                                print(
                                    "Step 1 estimated remaining minutes",
                                    round(
                                        (time.monotonic() - start)
                                        * (2175 - len(rows))
                                        / 1200,
                                        1,
                                    ),
                                )
                            if len(rows) % 25 == 0:
                                print(len(rows), "saved", time.ctime())
                            if failed:
                                return

                    await asyncio.gather(*(worker() for _ in range(8)))
                    if failed:
                        for j in failed:
                            failures[j] += 1
                            if failures[j] > 3:
                                raise RuntimeError("Repeated transport failure")
                        await s.recover()
                    batch = failed + list(todo)
        finally:
            await s.close()

    await asyncio.gather(*(serve(s) for s in servers))
    assert len(rows) == 2175
    print("Complete", len(rows), time.ctime())


def read_new():
    with patch.object(old, "OUT", OUT):
        return old.read_judges()


if __name__ == "__main__":
    asyncio.run(main())
