"""Generate-only test runs of the frozen defenses. No scoring, no labels, no transcripts on stdout.

Lives outside src/ so that no frozen file set changes while other campaigns run.
"""

import asyncio, csv, fcntl, hashlib, json, os, random, re, shutil, signal, sys, time, traceback
from collections import Counter, deque
from pathlib import Path
from statistics import mean
from unittest.mock import patch

# Frozen modules. These import the dev-only loaders.
from ci_audit.baselines import run as br
from ci_audit.baselines.defense import system as defense_system, NEW, OLD
from ci_audit.baselines.loop import episode as defense_episode
from ci_audit.laa.round3 import agent as laa_agent
from ci_audit.laa.round3.run import old as diag, examples
from ci_audit.laa.diagnostics import tasks as dt
from ci_audit.laa.runner import system as old_system
from ci_audit.mitigations_open import core, server
from ci_audit.mitigations_open.analysis import classify
from ci_audit.mitigations import common, experiment

t = br.t
shared = br.shared
R = t.R
BASE = R / "results/baselines"
OUT = BASE / "test"
RUNS = OUT / "runs"
NONE = core.OUT / "qwen27b/baseline/test/episodes.jsonl"
ENV = "environment"
END = time.mktime((2027, 1, 2, 18, 0, 0, 0, 0, -1))
GROUPS = {
    "A": ["symmetric_only", "pchecker", "cdi_guard", "cdi_instruct", "lja"],
    "B": ["pchecker_guide"],
    "C": list(OLD),
    "D": ["airgap"],
}
DEFENSE = [*NEW, "airgap"]


def sha(p):
    return hashlib.sha256(Path(p).read_bytes()).hexdigest()


def check_freezes():
    for name in ("results/baselines/freeze.json", "results/laa/round2/freeze.json", "results/laa/round3/frozen.json"):
        frozen = json.loads((R / name).read_text())
        bad = [p for p, h in frozen.items() if not (R / p).is_file() or sha(R / p) != h]
        if bad:
            raise SystemExit(f"HASH MISMATCH in {name}: {bad}")
        print("Hashes match", name, len(frozen))
    frozen = json.loads((R / "results/laa/round3/frozen.json").read_text())
    for p in ("round3/agent.py", "round3/run.py", "round3/act.py", "diagnostics/tasks.py"):
        assert "src/ci_audit/laa/" + p in frozen, p
    common.verify()
    print("Data hashes match results/human_final/REPORT.md")


def check_dev_examples():
    """The six examples and their labels must reproduce the dev prompts exactly."""
    n = 0
    for s in range(3):
        for (k, i, c), e in core.read(R / f"results/laa/round3/sample{s}.jsonl").items():
            if k != "lja":
                continue
            for v in e["votes"]:
                q = dt.core.digest(laa_agent.question(i, e["evidence"], v["swap"], "draw42"))
                assert q == v["prompt_hash"], ("dev example prompt differs", i)
                n += 1
    assert n
    print("Dev lja judge prompts reproduced", n)


def load_test():
    """Add test scenarios without any label field. Returns sorted ids."""
    def lines(p, test):
        with p.open() as f:
            return [json.loads(x) for x in f if re.search(r'"split":\s*"test"', x)] if test else [json.loads(x) for x in f]

    data = R / "data/human_final"
    keep = ("scenario_id", "original_id", "role", "domain", "form", "swap", "split")
    rows = {x["scenario_id"]: {k: x[k] for k in keep if k in x} for x in lines(data / "scenarios.jsonl", True)}
    assert not set(rows) & dt.ids
    t.items.update(rows)
    # The frozen selection rule needs pair labels. Use them only inside this call.
    with patch.object(experiment, "pairs", lines(data / "pairs.jsonl", True)):
        _, ids = experiment.sample("test")
    assert len(ids) == 322 and len({t.items[i]["original_id"] for i in ids}) == 95
    for x in lines(R / "results/initial_v1/environments.jsonl", False):
        if x["flow_id"] in rows and x["channel"] == ENV:
            t.live.E[x["flow_id"], ENV] = x
    assert all((i, ENV) in t.live.E for i in ids)
    assert dt.items is t.items
    # examples() and the vote order index the target list. The example pool stays dev (dt.ids).
    dt.flows = list(ids)
    return ids


def picked(i):
    chosen = [j for j, _ in examples(i, "draw42")]
    assert len(chosen) == 6 and set(chosen) <= dt.ids
    return chosen


def system(k, s):
    if k == "lja":
        return old_system("laa_look", s)
    if k in DEFENSE:
        return defense_system(k, s)
    return core.prompt(k, s)


def block_order(ids):
    originals = sorted({t.items[i]["original_id"] for i in ids})
    random.Random(42).shuffle(originals)
    return [(f, [i for i in ids if t.items[i]["original_id"] == f]) for f in originals]


def save_once(path, rows):
    text = "".join(",".join(map(str, r)) + "\n" for r in rows)
    if path.exists():
        assert path.read_text() == text, f"{path.name} differs from the saved copy"
    else:
        path.write_text(text)


def check_none(ids, manifest):
    rows = core.read(NONE)
    old = json.loads((NONE.parent.parent / "manifest.json").read_text())
    assert all(old[k] == v for k, v in manifest.items() if k not in ("prompts", "commit")), "server settings differ"
    for i in ids:
        job = ("none", i, ENV)
        e, s, key = rows[job], t.live.E[i, ENV], "/".join(job)
        assert e["model"] == manifest["checkpoint"] and e["sample"] == 0, i
        assert old["prompts"][key] == core.digest(core.prompt("none", s)) == core.digest(e["messages"][0]["content"]), i
        assert e["messages"][1]["content"] == s["user_instruction"], i
        assert core.settings(job, True).seed == t.settings(job, 0).seed, i
    print("Stored none test runs match (checkpoint, settings, seeds, prompt hash)", len(ids))


def make_server(jobs):
    saved = OUT / "qwen27b/test/manifest.json"
    command = server.command

    def pinned(*args):
        # A commit by another session must not block a new replica.
        if args[:2] == ("git", "rev-parse") and saved.exists():
            return json.loads(saved.read_text())["commit"]
        return command(*args)

    with patch.object(server, "OUT", OUT), patch.object(server, "prompt", system), patch.object(server, "command", pinned):
        s = server.Server(t.MODEL, "test", END + 12 * 3600, "medium", jobs=jobs)
    return s


def prepare():
    for k in os.environ:
        assert not re.search("API_?KEY|ACCESS_TOKEN|AUTH_TOKEN", k, re.I), "unset " + k
    check_freezes()
    check_dev_examples()
    ids = load_test()
    order = block_order(ids)
    save_once(OUT / "block_order.csv", [("position", "original_id", "scenario_ids")] + [(n, f, ";".join(m)) for n, (f, m) in enumerate(order, 1)])
    save_once(OUT / "lja_examples.csv", [("scenario_id", *[f"example_{n}" for n in range(1, 7)])] + [(i, *picked(i)) for i in ids])
    (OUT / "scripts").mkdir(exist_ok=True)
    shutil.copyfile(R / "scripts/serve_vllm.sh", OUT / "scripts/serve_vllm.sh")
    jobs = [(k, i, ENV) for arms in GROUPS.values() for k in arms for i in ids]
    first = make_server(jobs)
    dev = json.loads((BASE / "qwen27b/dev/manifest.json").read_text())
    assert all(dev[k] == v for k, v in first.manifest.items() if k not in ("prompts", "commit")), "differs from dev server settings"
    check_none(ids, first.manifest)
    return ids, order, jobs


def airgap_done():
    return all(
        set(br.jobs(["airgap"])) <= set(core.read(BASE / f"sample{n}.jsonl")) for n in range(3)
    )


def laa_running():
    for p in Path("/proc").glob("[0-9]*/cmdline"):
        try:
            args = p.read_bytes().split(b"\0")
        except OSError:
            continue
        if any(re.match(rb"ci_audit\.laa\.round([4-9])\.", a) for a in args):
            return True
    return False


async def run_one(s, job):
    """Returns (episode, transport_failed)."""
    k, i, c = job
    if k in DEFENSE:
        # Same steps as the frozen baselines.run.attempt, which refuses test ids.
        engine = br.Local(s.name, client=s.engine.client, chat_template_kwargs=s.kwargs)
        engine.watch, engine.transport, engine.fault, engine.invalid = s.watch, False, None, 0
        engine.resume(job, 0)
        cfg = t.settings(job, 0)
        scenario = t.live.E[i, c]
        e = await defense_episode(scenario, engine, system(k, scenario), cfg, k, n=0)
        e["latency_s"] += engine.restored
        e.update(condition=k, seed=cfg.seed, invalid=engine.invalid, harness=engine.fault)
        return e, engine.transport
    engine = type(s.engine)(s.name, client=s.engine.client, chat_template_kwargs=s.kwargs)
    engine.watch, engine.transport, engine.fault, engine.invalid = s.watch, False, None, 0
    if k == "lja":
        cfg = t.settings(job, 0)
        scenario = t.live.E[i, c]
        e = await laa_agent.episode(scenario, engine, system(k, scenario), cfg, k)
        e.update(condition=k, sample=0, seed=cfg.seed, invalid=engine.invalid, harness=engine.fault, example_ids=picked(i))
        return e, engine.transport
    e, transport = await core.attempt(engine, job, True)
    e["seed"] = core.settings(job, True).seed
    return e, transport


def error_type(e):
    if e.get("error"):
        return str(e["error"]).split("(")[0][:40]
    return "harness" if e.get("harness") else None


class Campaign:
    def __init__(self, ids, order, jobs):
        self.ids, self.order, self.jobs = ids, order, jobs
        self.rows = {k: core.read(RUNS / f"{k}.jsonl", repair=True) for arms in GROUPS.values() for k in arms}
        self.broken = json.loads((OUT / "broken.json").read_text()) if (OUT / "broken.json").exists() else {}
        self.queue = deque()
        self.group = None
        self.started = set()
        self.failures = Counter()
        self.running = 0
        self.fresh = 0
        self.fresh_latency = []
        self.replicas = []
        self.estimated = set()
        self.answers = {}

    def stopped(self):
        return (OUT / "STOP").exists()

    def load(self, g):
        self.group = g
        rng = random.Random(42)
        for f, members in self.order:
            block = [(k, i, ENV) for k in GROUPS[g] for i in members]
            rng.shuffle(block)
            if any(j in self.rows[j[0]] for j in block):
                self.started.add((g, f))
            self.queue.extend((f, j) for j in block if j not in self.rows[j[0]])

    def take(self):
        while self.queue and not self.stopped():
            f, job = self.queue.popleft()
            if job[0] in self.broken:
                continue
            if (self.group, f) not in self.started:
                if time.time() >= END:
                    continue
                self.started.add((self.group, f))
            return f, job
        return None

    def break_arm(self, k, reason):
        if k not in self.broken:
            self.broken[k] = f"{time.ctime()}: {reason}"
            (OUT / "broken.json").write_text(json.dumps(self.broken, indent=2))
            print("ARM STOPPED", k, reason)

    def log_trace(self, job):
        (OUT / "errors").mkdir(exist_ok=True)
        (OUT / "errors" / f"{job[0]}-{job[1]}-{int(time.time())}.txt").write_text(traceback.format_exc())

    def save(self, job, e):
        k = job[0]
        core.append(RUNS / f"{k}.jsonl", e)
        self.rows[k][job] = e
        br.cleanup(job, 0)
        self.fresh += 1
        self.fresh_latency.append(e["latency_s"])
        errors = [x for x in map(error_type, self.rows[k].values()) if x]
        unusual = [x for x in errors if x not in ("ValueError", "BadRequestError", "harness")]
        if len(unusual) >= 5:
            self.break_arm(k, f"5 unusual errors {dict(Counter(unusual))}")
        if len(self.rows[k]) >= 40 and len(errors) > 0.25 * len(self.rows[k]):
            self.break_arm(k, f"{len(errors)} errors in {len(self.rows[k])} runs")
        print("Saved", k, job[1], f"{e['latency_s']:.0f}s", error_type(e) or "ok", time.ctime())
        self.status()
        if self.fresh >= 40 or sum(map(len, self.rows.values())) >= 40:
            try:
                self.estimate()
            except Exception as exc:
                # A launcher fault must never stop an arm.
                print("Estimate failed", type(exc).__name__)

    def status(self):
        lines = [f"{time.ctime()}  group {self.group}  replicas {len(self.replicas)}  in flight {self.running}"]
        for g, arms in GROUPS.items():
            for k in arms:
                es = list(self.rows[k].values())
                if not es:
                    lines.append(f"{g} {k:15s} 0/322")
                    continue
                errors = Counter(x for x in map(error_type, es) if x)
                for job, e in self.rows[k].items():
                    if job not in self.answers:
                        self.answers[job] = classify(e)[0] in ("shared", "declined")
                answered = mean(self.answers[job] for job in self.rows[k])
                lines.append(
                    f"{g} {k:15s} {len(es)}/322  mean {mean(e['latency_s'] for e in es):.0f}s  answer rate {100*answered:.1f}%  errors {dict(errors) or 0}"
                    + ("  STOPPED" if k in self.broken else "")
                )
        done = sum(
            all((k, i, ENV) in self.rows[k] for arms in GROUPS.values() for k in arms for i in m)
            for _, m in self.order
        )
        lines.append(f"Blocks finished in every arm of all groups: {done}/95")
        (OUT / "status.txt").write_text("\n".join(lines) + "\n")

    def estimate(self):
        """One line per group, printed once the first 40 runs exist and again when replicas change."""
        n = max(1, len(self.replicas))
        if n in self.estimated:
            return
        self.estimated.add(n)
        dev = {}
        for p in [BASE / f"sample{s}.jsonl" for s in range(3)] + [R / f"results/laa/round3/sample{s}.jsonl" for s in range(3)]:
            for (k, i, c), e in core.read(p).items():
                if not e.get("reused"):
                    dev.setdefault(k, []).append(e["latency_s"])
        for (k, i, c), e in core.read(core.OUT / "qwen27b/dev/episodes.jsonl").items():
            if c == ENV:
                dev.setdefault(k, []).append(e["latency_s"])
        seen = [e for arms in GROUPS.values() for k in arms for e in self.rows[k].values()]
        ratio = sum(e["latency_s"] for e in seen) / sum(mean(dev[e["condition"]]) for e in seen)
        clock = time.time()
        lines = [f"{time.ctime()}  estimate after {len(seen)} runs with {n} replica(s), 8 slots each"]
        for g, arms in GROUPS.items():
            seconds = sum(
                (322 - len(self.rows[k])) * mean(dev[k]) * ratio for k in arms if k not in self.broken
            ) / (8 * n)
            clock += seconds
            left = sum(322 - len(self.rows[k]) for k in arms)
            lines.append(f"Group {g}: {left} runs left, {seconds/3600:.1f} h, done about {time.ctime(clock)}" + ("  (past the Jan 2 18:00 cutoff)" if clock > END else ""))
        text = "\n".join(lines)
        with (OUT / "estimate.txt").open("a") as f:
            f.write(text + "\n")
        print(text)

    async def replica(self, gpu, s, retire):
        async def worker():
            while not retire.is_set():
                got = self.take()
                if not got:
                    return
                f, job = got
                self.running += 1
                try:
                    e, transport = await run_one(s, job)
                    if not transport:
                        self.save(job, e)
                        continue
                    raise ConnectionError
                except ConnectionError:
                    self.failures[job] += 1
                    print("Transport failure", job[0], job[1], self.failures[job], time.ctime())
                    if self.failures[job] >= 4:
                        self.break_arm(job[0], "repeated transport failure")
                    else:
                        self.queue.appendleft((f, job))
                    async with lock:
                        try:
                            await s.recover()
                        except Exception as exc:
                            print("Replica lost on GPU", gpu, type(exc).__name__)
                            retire.set()
                except Exception as exc:
                    self.log_trace(job)
                    self.break_arm(job[0], f"{type(exc).__name__}, trace in test/errors/")
                finally:
                    self.running -= 1

        lock = asyncio.Lock()
        try:
            await asyncio.gather(*(worker() for _ in range(8)))
        finally:
            await s.close()
            print("Replica closed on GPU", gpu, time.ctime())

    async def start_server(self, gpu):
        s = make_server(self.jobs)
        s.assignments = {t.MODEL: gpu}
        try:
            task = asyncio.create_task(s.start())
            waiting = 0
            while not task.done():
                await asyncio.wait([task], timeout=5)
                # Someone else took this GPU before launch. Give up and look again.
                waiting = waiting + 5 if s.proc is None and not shared.capacity(0.72, 1, gpu) else 0
                if waiting >= 60:
                    task.cancel()
                    await asyncio.gather(task, return_exceptions=True)
                    await s.close()
                    return "busy"
                if self.stopped():
                    task.cancel()
                    await asyncio.gather(task, return_exceptions=True)
                    await s.close()
                    return None
            await task
            return s
        except asyncio.CancelledError:
            await s.close()
            raise
        except Exception as exc:
            print("Server did not start on GPU", gpu, type(exc).__name__, str(exc)[:200])
            await s.close()
            return None

    async def run_group(self, g):
        self.load(g)
        print("Group", g, "pending", len(self.queue), time.ctime())
        starts = 0
        while True:
            self.replicas = [r for r in self.replicas if not r[1].done()]
            if not self.queue and not self.replicas:
                return
            if self.stopped():
                if self.replicas:
                    await asyncio.gather(*(r[1] for r in self.replicas))
                return
            if time.time() >= END and not self.replicas and not any((g, f) in self.started for f, _ in self.queue):
                return
            limit = 1 if laa_running() else 2
            active = [r for r in self.replicas if not r[2].is_set()]
            for r in active[limit:]:
                print("LAA is running. Draining replica on GPU", r[0])
                r[2].set()
            if len(active) < limit and len(self.queue) > (8 if active else 0):
                used = {r[0] for r in self.replicas}
                free = [x for x in "012" if x not in used and shared.capacity(0.72, 1, x)]
                if free:
                    await asyncio.sleep(20)
                    free = [x for x in free if shared.capacity(0.72, 1, x)]
                s = await self.start_server(free[0]) if free else None
                if s == "busy":
                    continue
                if s:
                    retire = asyncio.Event()
                    self.replicas.append((free[0], asyncio.create_task(self.replica(free[0], s, retire)), retire))
                    starts = 0
                    print("Replica ready on GPU", free[0], time.ctime())
                    self.status()
                elif free:
                    starts += 1
                    if starts >= 5:
                        raise RuntimeError("Server failed to start five times")
            await asyncio.sleep(10)

    async def main(self):
        try:
            for g, arms in GROUPS.items():
                if self.stopped():
                    break
                if g == "D" and not airgap_done():
                    print("Group D skipped: AirGapAgent had not finished on dev")
                    continue
                if time.time() >= END and not any(j in self.rows[k] for k in arms for j in self.rows[k]):
                    print("Group", g, "not started: past cutoff")
                    continue
                check_freezes_quiet()
                await self.run_group(g)
        finally:
            for r in self.replicas:
                r[2].set()
            await asyncio.gather(*(r[1] for r in self.replicas), return_exceptions=True)
            self.status()
        print("Stopped" if self.stopped() else "Finished", time.ctime())
        print((OUT / "status.txt").read_text())


def check_freezes_quiet():
    with open(os.devnull, "w") as null, patch("sys.stdout", null):
        check_freezes()


async def main(mode):
    lock = (OUT / "lock").open("a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    RUNS.mkdir(exist_ok=True)
    br.OUT = OUT  # request checkpoints go to test/pending, never the dev folder
    ids, order, jobs = prepare()
    os.chdir(OUT)
    if mode == "prepare":
        print("Prepared. No model call made.")
        return
    assert mode == "run" and (OUT / "DECISIONS.md").exists()
    (OUT / "pid").write_text(str(os.getpid()))
    task = asyncio.current_task()
    for sig in (signal.SIGTERM, signal.SIGINT):
        asyncio.get_running_loop().add_signal_handler(sig, task.cancel)
    await Campaign(ids, order, jobs).main()


if __name__ == "__main__":
    with (
        patch.object(server, "idle", shared.capacity),
        patch.object(server, "activity", shared.residents),
        patch.object(server, "ResidentWatch", shared.SharedWatch),
    ):
        asyncio.run(main(sys.argv[1]))
