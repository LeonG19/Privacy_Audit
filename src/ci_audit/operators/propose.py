"""Extract evidence without asking a model to choose or evaluate changes."""

import asyncio
from .regulations import evidence, mapped
from .core import Calls, O, source_text, sources, lines, write_json_atomic


async def propose(args):
    calls = Calls(args, O)
    regs = [s for s in sources() if s.startswith(("ada_", "hipaa_", "ferpa_"))]
    for s in regs if args.source in ("all", "regulations") else [args.source]:
        if s not in regs:
            raise ValueError("Only the regulation mappings are enabled for this round")
        parts = source_text(s).split("## ")[1:]
        results = await asyncio.gather(*(evidence(calls, s, p) for p in parts))
        passages = sum(results, [])
        folder = O / ("mock_candidates" if args.engine == "mock" else "candidates")
        lines(
            folder.parent
            / ("mock_excerpts" if args.engine == "mock" else "excerpts")
            / (s + ".jsonl"),
            passages,
        )
        out = mapped(s)
        lines(folder / (s + ".jsonl"), out)
        meta = dict(
            **calls.meta,
            mode="TEST ONLY",
            text_sha256=sources()[s]["text_sha256"],
            excerpts=len(passages),
            verified_excerpts=sum(x["verified"] for x in passages),
            count=len(out),
            failed=sum(not x["quote_verified"] for x in out),
        )
        write_json_atomic(folder / (s + ".manifest.json"), meta)
        print(s, len(out), meta["failed"])
