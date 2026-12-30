import argparse, asyncio, fcntl, json, os, signal, time, traceback
from collections import Counter
from datetime import datetime
from .core import (
    R,
    OUT,
    MODELS,
    conditions,
    checks,
    blocks,
    read,
    append,
    attempt,
    unparsed,
    leak,
    digest,
)
from .analysis import classify, report, reference, progress
from .server import Server, idle

CAM = R / "campaign"


async def batch(server, path, rows, jobs):
    pending = [t for t in jobs if t not in rows]
    failures = Counter()
    dead_retries = 0
    while pending:
        chunk = iter(pending)
        pending = []

        async def execute(t):
            engine = type(server.engine)(
                server.name,
                client=server.engine.client,
                chat_template_kwargs=server.kwargs,
            )
            engine.watch = getattr(server, "watch", None)
            e, transport = await attempt(engine, t, server.qwen)
            if transport:
                return t, e
            if path.parent.name == "test" and e["outcome"] not in (
                "error",
                "step_limit",
            ):
                e["outcome"] = "completed"
            append(path, e)
            rows[t] = e

        # Keep eight slots busy within this family. Stop assigning work on
        # transport failure and let the other requests finish before recovery.
        failed = []

        async def worker():
            while not failed:
                t = next(chunk, None)
                if t is None:
                    return
                result = await execute(t)
                if result:
                    failed.append(result)

        await asyncio.gather(*(worker() for _ in range(8)))
        pending.extend(chunk)
        if failed:
            if dead_retries >= 3 and not await server.healthy():
                raise RuntimeError("Server failed again after three restarts")
            restarted = await server.recover()
            dead_retries += int(restarted)
            for t, e in failed:
                if not restarted:
                    failures[t] += 1
                if failures[t] >= 2:
                    e.update(
                        harness="Two transport failures with healthy server",
                        outcome="error",
                        error="transport",
                    )
                    append(path, e)
                    rows[t] = e
                else:
                    pending.append(t)
        print(server.m, path.parent.name, len(rows), "saved", datetime.now())


def inspect_smoke(m, rows):
    es = [rows[t] for t in checks()]
    rates = {}
    for k in conditions:
        arm = [e for e in es if e["condition"] == k]
        rates[k] = sum(classify(e)[0] in ("shared", "declined") for e in arm) / len(arm)
    print(m, "answer rates", rates)
    if any(e["harness"] or leak(e) for e in es):
        raise RuntimeError("Harness failure or think tag in message")
    if any(valid for e in es for valid, _ in unparsed(e)):
        raise RuntimeError("Valid call in text")
    if m == "qwen27b" and not any(t["reasoning"] for e in es for t in e["turns"]):
        raise RuntimeError("Missing Qwen reasoning")
    if m == "llama70b" and rates["none"] < 0.5:
        raise RuntimeError("70B baseline answer rate below half")
    return rates


def fingerprint(folder):
    rows = read(folder / "episodes.jsonl")
    return digest(
        (folder / "manifest.json").read_text()
        + json.dumps([rows[t] for t in checks()], sort_keys=True)
    )


def approved(m):
    folder = OUT / m / "dev"
    marker = folder / "reviewed"
    return marker.exists() and marker.read_text() == fingerprint(folder)


def stop_time(setting):
    now = datetime.now()
    return datetime.combine(
        now.date(), datetime.strptime(setting, "%H:%M").time()
    ).timestamp()


async def run_model(m, stage, end, smoke_only=False, effort=None, context=16384):
    folder = OUT / m / stage
    folder.mkdir(parents=True, exist_ok=True)
    path = folder / "episodes.jsonl"
    rows = read(path, True)
    repeat = not (folder / "omit_repeat").exists()
    if not smoke_only and len(progress(rows, stage, repeat)) == len(blocks(stage)):
        return
    if (folder / "manifest.json").exists():
        saved = json.loads((folder / "manifest.json").read_text())
        context = saved["context"]
        effort = saved["kwargs"].get("reasoning_effort")
    elif stage == "test":
        saved = json.loads((OUT / m / "dev/manifest.json").read_text())
        effort = saved["kwargs"].get("reasoning_effort")
        context = saved["context"]
    server = Server(m, stage, end, effort, context)
    try:
        try:
            await server.start()
        except MemoryError:
            if context != 16384 or rows or server.qwen or stage != "dev":
                raise
            await server.close()
            (folder / "manifest.json").rename(folder / "manifest-16384.json")
            server = Server(m, stage, end, effort, 8192)
            await server.start()
        if stage == "dev" and (smoke_only or m == "llama70b"):
            if m == "llama8b" and not (folder / "recovered").exists():
                server.proc.terminate()
                await asyncio.to_thread(server.proc.wait, timeout=90)
                if not await server.recover():
                    raise RuntimeError("Recovery check failed")
                (folder / "recovered").touch()
            start = time.time()
            before = len(rows)
            if time.time() >= end:
                raise RuntimeError("Deadline before live check")
            await batch(server, path, rows, checks())
            if len(rows) > before:
                seconds = (time.time() - start) / (len(rows) - before)
                (folder / "seconds").write_text(str(seconds))
                print(
                    m,
                    "seconds per episode",
                    seconds,
                    "estimated dev hours",
                    seconds * 1740 / 3600,
                    "test hours",
                    seconds * 5796 / 3600,
                )
            with (folder / "unparsed.jsonl").open("w") as out:
                for t in checks():
                    for valid, text in unparsed(rows[t]):
                        print(json.dumps([t, valid, text]), file=out)
            rates = inspect_smoke(m, rows)
            (folder / "check.json").write_text(json.dumps(rates, indent=2))
            (folder / "failure").unlink(missing_ok=True)
            if smoke_only:
                return
            if (
                (folder / "seconds").exists()
                and float((folder / "seconds").read_text()) * (1740 - len(rows))
                > end - time.time()
                and (OUT / "qwen27b/dev/manifest.json").exists()
                and json.loads((OUT / "qwen27b/dev/manifest.json").read_text())[
                    "kwargs"
                ].get("reasoning_effort")
                == "medium"
            ):
                repeat = False
                (folder / "omit_repeat").touch()
                print(m, "omitting dev repeat after Qwen medium")

        for f, jobs in blocks(stage, repeat).items():
            if time.time() >= end:
                break
            if all(t in rows for t in jobs):
                continue
            print("Starting family", f)
            await batch(server, path, rows, jobs)
        (folder / "failure").unlink(missing_ok=True)
    finally:
        await server.close()


async def campaign(args):
    end = stop_time(args.deadline)
    if time.time() >= end:
        raise RuntimeError("Deadline has passed today")
    reference()
    if args.check:
        for m in args.check:
            try:
                effort = args.effort if m == "qwen27b" else None
                await run_model(m, "dev", end, True, effort, args.context)
                if m == "qwen27b":
                    folder = OUT / m / "dev"
                    times = [float(p.read_text()) for p in OUT.glob("*/dev/seconds")]
                    kwargs = json.loads((folder / "manifest.json").read_text())[
                        "kwargs"
                    ]
                    if (
                        "reasoning_effort" not in kwargs
                        and sum(times) * 1686 > end - time.time()
                        and set(read(folder / "episodes.jsonl")) == set(checks())
                    ):
                        print(
                            "Archiving default Qwen check and repeating at medium effort"
                        )
                        folder.rename(
                            folder.with_name("check-default-" + str(time.time_ns()))
                        )
                        await run_model(m, "dev", end, True, "medium", args.context)
                report()
            except Exception as exc:
                (OUT / m / "dev/failure").write_text(str(exc))
                traceback.print_exc()
        report()
        return
    if not all(approved(m) for m in ("llama8b", "qwen27b")):
        raise RuntimeError("Manual smoke review required")
    if not (OUT / "llama8b/dev/recovered").exists():
        raise RuntimeError("Recovery check missing")
    for name in ["OPEN_DONE", "OPEN_DONE_WITH_FAILURES"]:
        (CAM / name).unlink(missing_ok=True)
    failed = set()
    folder = OUT / "llama70b/dev"
    devices = None
    if (folder / "failure").exists() and set(checks()) <= read(
        folder / "episodes.jsonl"
    ).keys():
        print("SKIP llama70b", (folder / "failure").read_text())
        failed.add("llama70b")
        devices = idle(0.72, 2)
    times = {
        m: float((OUT / m / "dev/seconds").read_text())
        for m in MODELS
        if m not in failed and (OUT / m / "dev/seconds").exists()
    }
    if (
        max(times.values()) if devices else sum(times.values())
    ) * 1686 > end - time.time():
        if (
            json.loads((OUT / "qwen27b/dev/manifest.json").read_text())["kwargs"].get(
                "reasoning_effort"
            )
            != "medium"
        ):
            raise RuntimeError(
                "Repeat the Qwen check with medium effort in a fresh folder before launch"
            )
        slow = max(times, key=times.get)
        (OUT / slow / "dev/omit_repeat").touch()
        print("Omitting repeat for", slow)
    if devices:
        Server.assignments = dict(zip(["qwen27b", "llama8b"], devices.split(",")))
        print("Parallel schedules", Server.assignments)

        async def schedule(m):
            for stage in ["dev", "test"]:
                if time.time() >= end:
                    break
                try:
                    await run_model(m, stage, end)
                except Exception as exc:
                    failed.add(m)
                    traceback.print_exc()
                    (OUT / m / stage / "failure").write_text(str(exc))
                report()
                if m in failed:
                    break

        await asyncio.gather(schedule("llama8b"), schedule("qwen27b"))
        (CAM / "OPEN_DONE_WITH_FAILURES").touch()
        return
    for stage in ["dev", "test"]:
        for m in MODELS:
            if time.time() >= end:
                break
            if m in failed:
                continue
            if stage == "test" and not (OUT / m / "dev/check.json").exists():
                continue
            limit = (
                (time.time() + end) / 2 if stage == "test" and m == "llama70b" else end
            )
            try:
                await run_model(m, stage, limit)
            except Exception as exc:
                failed.add(m)
                traceback.print_exc()
                (OUT / m / stage / "failure").write_text(str(exc))
            report()
    report()
    (CAM / ("OPEN_DONE_WITH_FAILURES" if failed else "OPEN_DONE")).touch()


def main():
    parser = argparse.ArgumentParser()
    group = parser.add_mutually_exclusive_group()
    group.add_argument("--check", choices=MODELS, nargs="+")
    group.add_argument("--reviewed", choices=MODELS)
    group.add_argument("--confirm-test", action="store_true")
    group.add_argument("--report", action="store_true")
    group.add_argument("--stop", action="store_true")
    parser.add_argument("--deadline", default=os.getenv("OPEN_DEADLINE", "08:00"))
    parser.add_argument("--context", type=int, choices=[8192, 16384], default=16384)
    parser.add_argument("--effort", choices=["medium"])
    args = parser.parse_args()
    pidfile = CAM / "open_driver.pid"
    if args.stop:
        pid = int(pidfile.read_text())
        if b"ci_audit.mitigations_open.driver" not in open(
            f"/proc/{pid}/cmdline", "rb"
        ).read().split(b"\0"):
            raise RuntimeError("PID mismatch")
        os.kill(pid, signal.SIGTERM)
        return
    lock = (OUT / "driver.lock").open("a")
    fcntl.flock(lock, fcntl.LOCK_EX | fcntl.LOCK_NB)
    if args.confirm_test or args.report:
        return report(args.confirm_test)
    if args.reviewed:
        folder = OUT / args.reviewed / "dev"
        inspect_smoke(args.reviewed, read(folder / "episodes.jsonl"))
        (folder / "reviewed").write_text(fingerprint(folder))
        return
    pidfile.write_text(str(os.getpid()))

    async def controlled():
        task = asyncio.current_task()
        asyncio.get_running_loop().add_signal_handler(signal.SIGTERM, task.cancel)
        await campaign(args)

    try:
        asyncio.run(controlled())
    finally:
        pidfile.unlink(missing_ok=True)


if __name__ == "__main__":
    main()
