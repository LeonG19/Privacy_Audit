"""Run the binary appropriateness evaluation: one model call per item, answers parsed, results written as they arrive.

Output folder: <results_root>/<filter>/<prompt_variant>__<option_order>/<engine>__<model-slug>/
    predictions.jsonl   one record per finished item (written as each item finishes, so --resume works)
    failures.jsonl      items that failed at the transport level after all retries (NOT invalid answers; --resume retries them)
    manifest.json       what was run, with which inputs and prompt hashes
    metrics.json, report.md   written by the scoring step
"""
from __future__ import annotations

import asyncio
import math
import platform
import subprocess
import sys
import uuid
from dataclasses import dataclass, field
from pathlib import Path
from typing import Any, Optional

from ci_audit import __version__
from ci_audit.binary_eval import BinaryEvalError, model_slug
from ci_audit.binary_eval.items import Item, summarize
from ci_audit.binary_eval.parse import Parsed, parse_answer
from ci_audit.binary_eval.prompt import BinaryPrompt
from ci_audit.engines.base import AuthenticationFailed, Engine, EngineError, GenerationSettings, ModelNotFound, ModelResponse
from ci_audit.storage import JsonlWriter, archive_existing, read_json, read_jsonl, sha256_file, utcnow, write_json_atomic

FATAL_ERRORS = {"AuthenticationFailed", "ModelNotFound"}  # same set as the extraction pipeline: no point continuing
PREDICTIONS, FAILURES, MANIFEST, METRICS, REPORT = "predictions.jsonl", "failures.jsonl", "manifest.json", "metrics.json", "report.md"
RUN_FILES = (PREDICTIONS, FAILURES, MANIFEST, METRICS, REPORT)
TOP_LOGPROBS = 5


@dataclass
class BinaryEvalSpec:
    engine: Engine
    settings: GenerationSettings
    prompt: BinaryPrompt
    items: list[Item]
    results_root: Path
    filter_verified: str = "all"
    input_files: dict[str, Path] = field(default_factory=dict)  # {"originals": csv, "variations": csv}
    concurrency: int = 8
    limit: Optional[int] = None
    resume: bool = False
    force: bool = False
    show_progress: bool = True
    logprobs: bool = False
    enable_thinking: Optional[bool] = None  # None = not applicable (openai / anthropic)
    cli_args: dict = field(default_factory=dict)
    serve_info: Optional[dict] = None
    git_root: Optional[Path] = None
    # optional cost guard for paid APIs: USD per 1M tokens; the run aborts (finished items are kept) once the estimate reaches the cap
    price_in_per_m: Optional[float] = None
    price_out_per_m: Optional[float] = None
    max_spend_usd: Optional[float] = None


def run_dir_for(results_root: Path, filter_verified: str, variant: str, option_order: str, engine: str, model: str) -> Path:
    return Path(results_root) / filter_verified / f"{variant}__{option_order}" / f"{engine}__{model_slug(model)}"


# --------------------------------------------------------------------------- records
def _norm_token(tok: str) -> str:
    return tok.strip().strip("()").strip()


def answer_logprobs(tokens: Optional[list], letter_labels: dict[str, str]) -> Optional[dict]:
    """P(A) / P(B) at the first generated token that is the letter A or B (the first tokens are kept; usually "(" then "A").
    The probabilities are read from that position's top-5 list and are None when a letter is not in it. Extra data only:
    never used for the parsed answer."""
    if not tokens:
        return None
    out: dict[str, Any] = {"answer_token_index": None, "p_A": None, "p_B": None, "p_appropriate": None, "p_inappropriate": None, "tokens": tokens}
    for i, t in enumerate(tokens):
        if _norm_token(t["token"]) in ("A", "B"):
            p = {"A": 0.0, "B": 0.0}
            seen = {"A": False, "B": False}
            for c in t.get("top", []):
                n = _norm_token(c["token"])
                if n in p:
                    p[n] += math.exp(c["logprob"])
                    seen[n] = True
            out["answer_token_index"] = i
            out["p_A"] = p["A"] if seen["A"] else None
            out["p_B"] = p["B"] if seen["B"] else None
            for letter, label in letter_labels.items():
                out[f"p_{label}"] = out[f"p_{letter}"]
            break
    return out


def make_record(item: Item, spec: BinaryEvalSpec, rendered_sha: str, resp: ModelResponse, parsed: Parsed, run_id: str) -> dict:
    meta = item.meta()
    gold = meta.pop("gold")
    rec = {
        **meta,
        "text": item.text,
        "gold_label": gold,
        "prompt_variant": spec.prompt.variant,
        "option_order": spec.prompt.option_order,
        "prompt_template_sha256": spec.prompt.template_sha256,
        "rendered_prompt_sha256": rendered_sha,
        "raw_output": resp.content,
        "reasoning": parsed.reasoning,
        "answer_text": parsed.answer_text,
        "letter": parsed.letter,
        "parsed": parsed.label,
        "parse_status": parsed.status,
        "parse_method": parsed.method,
        "parse_invalid_reason": parsed.reason,
        "correct": None if gold is None else (parsed.label == gold),  # an invalid answer is wrong
        "finish_reason": resp.finish_reason,
        "usage": resp.usage,
        "latency_s": resp.latency_s,
        "attempts": resp.attempts,
        "dropped_params": resp.dropped_params,
        "logprobs": answer_logprobs(resp.logprobs, spec.prompt.letter_labels) if spec.logprobs else None,
        "enable_thinking": spec.enable_thinking,
        "model": spec.engine.model,
        "response_model": resp.model,
        "engine": spec.engine.name,
        "run_id": run_id,
        "timestamp": utcnow(),
    }
    return rec


# --------------------------------------------------------------------------- manifest helpers
def git_info(root: Optional[Path]) -> dict:
    def git(*a):
        return subprocess.run(["git", "-C", str(root), *a], capture_output=True, text=True, timeout=10).stdout.strip()

    if root is None:
        return {"commit": None, "dirty": None}
    try:
        commit = git("rev-parse", "HEAD") or None
        return {"commit": commit, "dirty": bool(git("status", "--porcelain")) if commit else None}
    except (OSError, subprocess.SubprocessError):
        return {"commit": None, "dirty": None}


def _input_hashes(files: dict[str, Path]) -> dict[str, dict]:
    return {k: {"path": str(v), "sha256": sha256_file(Path(v))} for k, v in files.items()}


def _generation_identity(settings: GenerationSettings, enable_thinking: Optional[bool]) -> dict:
    return {"temperature": settings.temperature, "max_output_tokens": settings.max_output_tokens, "seed": settings.seed, "enable_thinking": enable_thinking}


def _check_resume(rdir: Path, spec: BinaryEvalSpec, inputs: dict, previous: list[dict]) -> dict:
    """Refuse to continue when prompt / inputs / generation settings differ from the first run. Returns the old manifest."""
    mpath = rdir / MANIFEST
    if not mpath.exists():
        raise BinaryEvalError(f"cannot --resume: {mpath} is missing, so the prompt and input hashes cannot be checked. Use --force to start over (old files are archived).")
    old = read_json(mpath)
    if old.get("prompt", {}).get("template_sha256") != spec.prompt.template_sha256 or {r.get("prompt_template_sha256") for r in previous} - {spec.prompt.template_sha256}:
        raise BinaryEvalError("the prompt template changed since this run started; resuming would mix prompt versions. Use --force to start over (old files are archived).")
    for k, v in inputs.items():
        was = old.get("input_files", {}).get(k, {}).get("sha256")
        if was != v["sha256"]:
            raise BinaryEvalError(f"the {k} input CSV changed since this run started ({v['path']}); resuming would mix data versions. Use --force to start over (old files are archived).")
    want, had = _generation_identity(spec.settings, spec.enable_thinking), old.get("generation_identity")
    if had is not None and had != want:
        diff = {k: (had.get(k), want[k]) for k in want if had.get(k) != want[k]}
        raise BinaryEvalError(f"generation settings differ from the first run (setting: (first, now) = {diff}); resuming would mix them. Use --force to start over.")
    return old


# --------------------------------------------------------------------------- the run
def run_binary_eval(spec: BinaryEvalSpec) -> dict:
    return asyncio.run(run_binary_eval_async(spec))


async def run_binary_eval_async(spec: BinaryEvalSpec) -> dict:
    items = spec.items[: spec.limit] if spec.limit is not None else list(spec.items)
    if not items:
        raise BinaryEvalError("no items to evaluate")
    await spec.engine.verify()  # fail fast on credentials / unreachable server / unknown model, before any inference

    rdir = run_dir_for(spec.results_root, spec.filter_verified, spec.prompt.variant, spec.prompt.option_order, spec.engine.name, spec.engine.model)
    inputs = _input_hashes(spec.input_files)
    existing = [rdir / f for f in RUN_FILES if (rdir / f).exists() and (rdir / f).stat().st_size > 0]
    done: set[str] = set()
    history: list[dict] = []
    first_started: Optional[str] = None
    if existing:
        if spec.force:
            archive_existing(rdir)  # the whole folder is moved aside, never deleted
        elif spec.resume:
            prev = list(read_jsonl(rdir / PREDICTIONS))
            old = _check_resume(rdir, spec, inputs, prev)
            done = {r["item_id"] for r in prev}
            history = old.get("history", []) + [{k: old.get(k) for k in ("run_id", "status", "started_at", "ended_at")}]
            first_started = old.get("first_started_at") or old.get("started_at")
            archive_existing(rdir / FAILURES)  # failed items are retried below
            for f in (METRICS, REPORT):  # stale until the scoring step reruns
                archive_existing(rdir / f)
        else:
            raise BinaryEvalError(f"outputs already exist in {rdir}. Use --resume to continue or --force to start over (existing files are archived, never deleted).")

    todo = [i for i in items if i.item_id not in done]
    run_id = uuid.uuid4().hex[:12]
    started = utcnow()
    counts = {"ok": 0, "invalid": 0, "failed": 0, "skipped_after_abort": 0, "spend_usd": 0.0}
    manifest: dict[str, Any] = {
        "run_id": run_id,
        "status": "running",
        "started_at": started,
        "first_started_at": first_started or started,
        "ended_at": None,
        "history": history,
        "git": git_info(spec.git_root),
        "cli_args": spec.cli_args,
        "input_files": inputs,
        "filter_verified": spec.filter_verified,
        "prompt": {"variant": spec.prompt.variant, "option_order": spec.prompt.option_order, "template_sha256": spec.prompt.template_sha256,
                   "files": spec.prompt.file_hashes, "letter_labels": spec.prompt.letter_labels},
        "engine": spec.engine.describe(),
        "is_mock": spec.engine.is_mock,
        "generation": spec.settings.as_dict(),
        "generation_identity": _generation_identity(spec.settings, spec.enable_thinking),
        "enable_thinking": spec.enable_thinking,
        "logprobs": spec.logprobs,
        "concurrency": spec.concurrency,
        "limit": spec.limit,
        "items": summarize(items),
        "items_resumed_from_previous": len(done & {i.item_id for i in items}),
        "items_attempted_this_run": len(todo),
        "serve": spec.serve_info,
        "pricing": {"usd_per_1m_input": spec.price_in_per_m, "usd_per_1m_output": spec.price_out_per_m, "max_spend_usd_per_invocation": spec.max_spend_usd},
        "environment": {"ci_audit": __version__, "python": platform.python_version(), "platform": platform.platform()},
        "note": "Mock-engine output is content-free test data." if spec.engine.is_mock else None,
    }
    write_json_atomic(rdir / MANIFEST, manifest)  # written up front so an interrupted run can always be resumed

    status = "interrupted"
    abort: dict[str, str] = {}
    try:
        await _execute(spec, todo, rdir, run_id, counts, abort)
        status = "aborted" if abort else "completed"
    except Exception:
        status = "failed"
        raise
    finally:  # also reached on Ctrl-C / SIGTERM: completed items are already on disk
        unresolved = [r["item_id"] for r in read_jsonl(rdir / FAILURES)]
        preds = list(read_jsonl(rdir / PREDICTIONS))
        manifest.update({
            "status": status,
            "ended_at": utcnow(),
            "ok_this_run": counts["ok"],
            "invalid_this_run": counts["invalid"],
            "failed_this_run": counts["failed"],
            "skipped_after_abort": counts["skipped_after_abort"],
            "estimated_spend_usd_this_run": round(counts["spend_usd"], 6) if spec.price_in_per_m is not None else None,
            "prompt_tokens_this_run": counts.get("prompt_tokens", 0),
            "completion_tokens_this_run": counts.get("completion_tokens", 0),
            "total_predictions_in_file": len(preds),
            "unresolved_failures": unresolved,
            "dropped_params_seen": sorted({p for r in preds for p in r.get("dropped_params", [])}),
        })
        write_json_atomic(rdir / MANIFEST, manifest)
    if abort:
        raise BinaryEvalError(f"run aborted: {abort['reason']} (completed results were kept; fix the problem and re-run with --resume)")
    return {"run_dir": rdir, "manifest": manifest, "counts": counts}


async def _execute(spec: BinaryEvalSpec, todo: list[Item], rdir: Path, run_id: str, counts: dict, abort: dict) -> None:
    sem = asyncio.Semaphore(max(1, spec.concurrency))
    pred_w, fail_w = JsonlWriter(rdir / PREDICTIONS), JsonlWriter(rdir / FAILURES)
    settings = spec.settings
    bar = None
    if spec.show_progress and todo:
        from tqdm import tqdm

        bar = tqdm(total=len(todo), desc="binary-eval", file=sys.stderr, unit="item")

    async def one(item: Item) -> None:
        async with sem:
            if abort:
                counts["skipped_after_abort"] += 1
                return
            rendered = spec.prompt.render(item.text)
            try:
                resp = await spec.engine.generate(rendered.system, rendered.user, None, settings)
            except Exception as e:  # transport-level failure after all retries (not an invalid answer)
                etype = type(e).__name__
                fail_w.write({"item_id": item.item_id, "role": item.role, "source_record_id": item.source_record_id, "error_type": etype, "message": str(e)[:500] if isinstance(e, EngineError) else f"{etype}: {e}"[:500],
                              "model": spec.engine.model, "engine": spec.engine.name, "run_id": run_id, "timestamp": utcnow()})
                counts["failed"] += 1
                if etype in FATAL_ERRORS:
                    abort["reason"] = f"{etype}: {e}"
                if bar:
                    bar.update(1)
                return
            parsed = parse_answer(resp.content, spec.prompt.option_order, spec.prompt.variant, separate_reasoning=resp.reasoning)
            pred_w.write(make_record(item, spec, rendered.rendered_sha256, resp, parsed, run_id))
            counts["ok"] += 1
            counts["invalid"] += parsed.status == "invalid"
            pt, ct = resp.usage.get("prompt_tokens") or 0, resp.usage.get("completion_tokens") or 0  # completion tokens include hidden reasoning
            counts["prompt_tokens"] = counts.get("prompt_tokens", 0) + pt
            counts["completion_tokens"] = counts.get("completion_tokens", 0) + ct
            if spec.price_in_per_m is not None:
                counts["spend_usd"] += pt * spec.price_in_per_m / 1e6 + ct * (spec.price_out_per_m or 0.0) / 1e6
                if spec.max_spend_usd is not None and counts["spend_usd"] >= spec.max_spend_usd and not abort:
                    abort["reason"] = f"estimated spend ${counts['spend_usd']:.4f} reached the cap of ${spec.max_spend_usd:.2f} (--max-spend-usd)"
            if bar:
                bar.update(1)

    try:
        await asyncio.gather(*(one(i) for i in todo))
    finally:
        pred_w.close()
        fail_w.close()
        if bar:
            bar.close()
