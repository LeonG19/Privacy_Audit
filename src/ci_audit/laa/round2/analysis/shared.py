"""Local scheduling only. Preserve the round 2 frozen model requests."""

import asyncio, sys, time
from unittest.mock import patch
from .. import driver as run
from ..driver import server


class SharedWatch:
    def __init__(self, baseline):
        self.baseline = baseline
        self.next = 0
        self.lock = asyncio.Lock()

    async def wait(self):
        # Stagger new turns on active shared devices, keeping the existing eight-slot limit.
        async with self.lock:
            current = {p: server.ticks(p) for p in self.baseline}
            if current != self.baseline:
                self.baseline = current
                self.next = max(self.next, time.monotonic() + 0.3)
            await asyncio.sleep(max(0, self.next - time.monotonic()))
            self.next = time.monotonic() + 0.25


def capacity(mem, tp, preferred=None):
    rows = server.command(
        "nvidia-smi",
        "--query-gpu=index,memory.total,memory.free,temperature.gpu",
        "--format=csv,noheader,nounits",
    )
    for line in reversed(rows.splitlines()):
        i, total, free, temp = map(int, line.split(","))
        if preferred is not None and preferred != str(i):
            continue
        if (
            tp == 1
            and free >= total * float(mem) + 2500
            and temp < 90
            and server.activity(str(i)) is not None
        ):
            return str(i)
    return None


# Stability checks still require the same set of resident processes.
activity = server.activity


def residents(gpu):
    pids = activity(gpu)
    return None if pids is None else dict.fromkeys(pids)


if __name__ == "__main__":
    assert sys.argv[1] in ("check", "run")
    with (
        patch.object(server, "idle", capacity),
        patch.object(server, "activity", residents),
        patch.object(server, "ResidentWatch", SharedWatch),
    ):
        asyncio.run(run.main(sys.argv[1]))
