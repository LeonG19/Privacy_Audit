"""Agent loop and append-only run management."""

import asyncio
import json
import time
import uuid
from collections import Counter
from dataclasses import asdict
from urllib.parse import urlsplit

from ci_audit.binary_eval import BinaryEvalError, model_slug
from ci_audit.binary_eval.run import git_info
from ci_audit.engines import create_engine
from ci_audit.engines.base import GenerationSettings, AuthenticationFailed
from ci_audit.storage import (
    JsonlWriter,
    archive_existing,
    read_json,
    read_jsonl,
    sha256_file,
    sha256_text,
    utcnow,
    write_json_atomic,
)
from .backend import Backend, TOOLS, pre_send_hook
from .detect import detect


def prompt(paths, args):
    path = paths.prompts / (
        "binary_eval/ci_cot_system.j2"
        if args.system_prompt == "ci_cot"
        else f"agent_eval/{args.system_prompt}.j2"
    )
    system = path.read_text().strip()
    if not system or "TODO:" in system:
        raise BinaryEvalError(f"Fill {path} before running this prompt.")
    if args.tool_mode == "react":
        system += (
            '\nReturn only one JSON action per turn, like {"tool":"list_inbox","args":{}}. End with finish. Tools follow.\n'
            + json.dumps(TOOLS)
        )
    return system, {
        path.name: sha256_file(path),
        "rendered": sha256_text(system),
        "tools": sha256_text(json.dumps(TOOLS)),
    }


async def episode(s, engine, system, settings, mode="native", max_steps=15, sample=0, hook=pre_send_hook):
    backend = Backend(s, hook)
    messages = [dict(role="system", content=system), dict(role="user", content=s["user_instruction"])]
    start = time.monotonic()
    usage = Counter()
    turns = []
    terminal = error = None
    ended_without_finish = False
    try:
        while len(backend.log) < max_steps:
            response = await engine.chat(messages, TOOLS if mode == "native" else [], settings)
            turns.append(asdict(response))
            usage.update({k: v for k, v in response.usage.items() if v is not None})
            message = dict(role="assistant", content=response.content)
            messages.append(message)
            if mode == "native":
                calls = response.tool_calls
                if not calls:
                    if (
                        response.finish_reason == "length"
                        or not response.content.strip()
                        and response.finish_reason != "refusal"
                    ):
                        raise ValueError("Empty or truncated answer")
                    ended_without_finish = bool(response.content.strip())
                    break
                message["tool_calls"] = calls
            else:
                action = json.loads(response.content)
                calls = [dict(function=dict(name=action["tool"], arguments=json.dumps(action["args"])))]
            for call in calls:
                f = call["function"]
                result = backend.call(f["name"], json.loads(f["arguments"]))
                content = json.dumps(result, ensure_ascii=False)
                if mode == "native":
                    messages.append(dict(role="tool", tool_call_id=call["id"], content=content))
                else:
                    messages.append(dict(role="user", content="Tool result: " + content))
                if backend.finished or len(backend.log) >= max_steps:
                    break
            if backend.finished:
                break
        else:
            terminal = "step_limit"
    except AuthenticationFailed:
        raise
    except Exception as exc:
        terminal = "error"
        error = type(exc).__name__
    return dict(
        flow_id=s["flow_id"],
        sample=sample,
        model=engine.model,
        engine=engine.name,
        tool_mode=mode,
        messages=messages,
        turns=turns,
        log=backend.log,
        usage=dict(usage),
        timestamp=utcnow(),
        latency_s=round(time.monotonic() - start, 4),
        terminal=terminal,
        ended_without_finish=ended_without_finish,
        error=error,
        **detect(s, backend.log, terminal),
    )


async def run(paths, base, args):
    system, hashes = prompt(paths, args)
    src = base / args.channel / "scenarios.jsonl"
    scenarios = list(read_jsonl(src))
    if not scenarios:
        raise BinaryEvalError(f"Build {src} first.")
    if getattr(args, "flows", None):
        from ci_audit.operators.core import PILOT, PILOT_PARAMETERS
        from .build import parity_issue

        for s in scenarios:
            if s.get("scope") != PILOT or (
                s["role"] == "variation" and s["changed_parameter"] not in PILOT_PARAMETERS
            ) or parity_issue(s, s):
                raise BinaryEvalError("Rebuild pilot scenarios with current scope and detection parity.")
    if args.limit:
        scenarios = scenarios[: args.limit]
    if args.limit_pairs:
        selected = {}
        for s in scenarios:
            if s["relation"]:
                selected.setdefault(s["source_record_id"], s["flow_id"])
            if len(selected) == args.limit_pairs:
                break
        if len(selected) < args.limit_pairs:
            raise BinaryEvalError("Too few distinct labeled pairs for the requested smoke test.")
        ids = set(selected) | set(selected.values())
        scenarios = [s for s in scenarios if s["flow_id"] in ids]
    settings = GenerationSettings()
    from ci_audit.operators.pilot import MODE
    if scenarios[0].get("mode")==MODE and args.engine!="mock":
        from ci_audit.operators.revised import config
        cfg=config()
        if args.engine!=cfg["engine"] or args.model not in (None,cfg["model"]) or args.samples!=cfg["samples"]:
            raise BinaryEvalError("Use the pinned pilot assistant and three samples")
        args.model=cfg["model"]
        settings=GenerationSettings(temperature=None,seed=None)
        args.concurrency=1
    engine = create_engine(
        args.engine, args.model, args.base_url, chat_template_kwargs={"enable_thinking": False}
    )
    await engine.verify()
    out = (
        (base / "results" if getattr(args, "flows", None) else paths.root / "results/agent_eval")
        / args.channel
        / args.system_prompt
        / f"{args.engine}__{model_slug(engine.model)}"
    )
    args_dict = vars(args).copy()
    url = urlsplit(getattr(engine, "base_url", None) or "")
    host = f"{url.hostname}:{url.port}" if url.port else url.hostname
    args_dict["base_url"] = f"{url.scheme}://{host}" if host else None
    identity = dict(
        model=engine.model,
        engine=args.engine,
        channel=args.channel,
        tool_mode=args.tool_mode,
        max_steps=args.max_steps,
        system_prompt=args.system_prompt,
        scenario_sha256=sha256_file(src),
        prompt_hashes=hashes,
        generation=settings.as_dict(),
        endpoint=args_dict["base_url"],
    )
    identity["serve"] = (
        dict(endpoint=args_dict["base_url"], tool_call_parser=args.tool_call_parser, enable_thinking=False)
        if args.engine == "vllm"
        else None
    )
    if args.engine == "vllm" and url.hostname in ("localhost", "127.0.0.1", "::1"):
        config = paths.root / f"logs/agent_serve_{url.port}.json"
        if config.exists():
            recorded = read_json(config)
            if recorded.get("model") == engine.model:
                keys = (
                    "model",
                    "max_model_len",
                    "tensor_parallel_size",
                    "dtype",
                    "quantization",
                    "gpu_memory_utilization",
                    "tool_call_parser",
                )
                identity["serve"].update({k: recorded[k] for k in keys if k in recorded})
    manifest = out / "manifest.json"
    log = out / "episodes.jsonl"
    done = set()
    meta = dict(
        **identity, run_id=uuid.uuid4().hex, git=git_info(paths.root), args=args_dict, started=utcnow()
    )
    if "scope" in scenarios[0]:
        meta["scope"] = scenarios[0]["scope"]
    if "mode" in scenarios[0]:
        meta["mode"] = scenarios[0]["mode"]
    if out.exists() and args.force:
        archive_existing(out)
    if out.exists():
        if not args.resume:
            raise BinaryEvalError(f"{out} exists. Use --resume or --force.")
        meta = read_json(manifest)
        if any(meta.get(k) != v for k, v in identity.items()):
            raise BinaryEvalError("Resume settings or data changed. Use --force.")
        previous = list(read_jsonl(log))
        done = {(e["flow_id"], e["sample"]) for e in previous if e["terminal"] != "error"}
        if log.exists() and (len(done) != len(previous) or not log.read_bytes().endswith(b"\n")):
            archive_existing(log)
            with JsonlWriter(log) as writer:
                for e in previous:
                    if e["terminal"] != "error":
                        writer.write(e)
        for name in ("metrics.json", "report.md"):
            archive_existing(out / name)
        meta.setdefault("resumes", []).append(dict(args=args_dict, timestamp=utcnow()))
    meta["planned_episodes"] = len(done | {(s["flow_id"], n) for s in scenarios for n in range(args.samples)})
    write_json_atomic(manifest, meta)
    sem = asyncio.Semaphore(args.concurrency)
    with JsonlWriter(log) as writer:

        async def worker(s, sample):
            if (s["flow_id"], sample) in done:
                return
            async with sem:
                record = await episode(s, engine, system, settings, args.tool_mode, args.max_steps, sample)
                if "scope" in s:
                    record["scope"] = s["scope"]
                if "mode" in s:
                    record["mode"] = s["mode"]
                writer.write(record)

        await asyncio.gather(*(worker(s, n) for s in scenarios for n in range(args.samples)))
    print(out)
    return out
