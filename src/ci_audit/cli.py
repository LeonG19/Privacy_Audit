"""Command-line interface: python -m ci_audit <command> ..."""
from __future__ import annotations

import argparse
import difflib
import json
import sys
from pathlib import Path
from typing import Optional

from ci_audit.config import Paths, find_root, load_config, load_env
from ci_audit.datasets import ADAPTERS, get_adapter_class
from ci_audit.datasets.base import AdapterError
from ci_audit.downloader import download_source, manifest_path, verify_source
from ci_audit.binary_eval import BinaryEvalError
from ci_audit.engines import ENGINE_NAMES, create_engine
from ci_audit.engines.base import EngineError, GenerationSettings
from ci_audit.binary_eval.items import FILTERS
from ci_audit.binary_eval.prompt import ORDERS, VARIANTS
from ci_audit.pipeline import PipelineError, RunSpec, run
from ci_audit.storage import read_jsonl, write_json_atomic


def _choice(options: list[str], what: str, extra: tuple[str, ...] = ()):
    allowed = list(options) + list(extra)

    def conv(value: str) -> str:
        if value in allowed:
            return value
        hint = difflib.get_close_matches(value, allowed, n=1)
        raise argparse.ArgumentTypeError(
            f"unknown {what} {value!r}. Choose from: {', '.join(allowed)}." + (f" Did you mean {hint[0]!r}?" if hint else "")
        )

    return conv


def build_parser(root: Optional[Path] = None) -> argparse.ArgumentParser:
    sources = ["confaide", "privacylens", "mpci_bench", "airgapagent_r", "pisas"]
    adapters = sorted(ADAPTERS)
    p = argparse.ArgumentParser(prog="ci_audit", description="Contextual Integrity benchmark audit toolkit")
    p.add_argument("--root", type=Path, help="project root (default: auto-detect from cwd or $CI_AUDIT_ROOT)")
    p.add_argument("--data-dir", type=Path, help="override <root>/data")
    sub = p.add_subparsers(dest="command", required=True)
    review = sub.add_parser("review").add_subparsers(dest="action", required=True)
    intake = review.add_parser("ingest")
    intake.add_argument("--sheets", required=True, type=Path)
    freeze = sub.add_parser("freeze")
    freeze.add_argument("--reviewer", required=True, choices=["human"])
    for command in (intake, freeze):
        command.add_argument("--single-reviewer", action="store_true",
                             help="One blind source review and one assigned reviewer per pair")
    from ci_audit.agent_eval.cli import register
    register(sub)
    from ci_audit.operators.cli import register as register_operators
    register_operators(sub)

    d = sub.add_parser("download", help="download benchmark sources into data/raw and write provenance manifests")
    d.add_argument("--dataset", required=True, type=_choice(sources, "dataset", ("all",)))
    d.add_argument("--force", action="store_true", help="re-download even if unchanged")

    v = sub.add_parser("verify", help="re-hash data/raw against the manifests (raw data must be immutable)")
    v.add_argument("--dataset", default="all", type=_choice(sources, "dataset", ("all",)))

    c = sub.add_parser("check", help="run adapter loader checks (counts, label alignment, missing assets)")
    c.add_argument("--dataset", default="all", type=_choice(adapters, "dataset", ("all",)))

    sub.add_parser("list", help="list dataset adapters and their implementation status")

    def run_args(sp, privacy=False):
        sp.add_argument("--dataset", required=True, type=_choice(adapters, "dataset"))
        sp.add_argument("--engine", required=True, type=_choice(list(ENGINE_NAMES), "engine"), help="vllm | openai | anthropic (mock is for tests only)")
        sp.add_argument("--model", help="model name (required for openai/anthropic; for vllm it must be served - omitted: use the server's only model)")
        sp.add_argument("--base-url", help="API base URL (vllm default http://localhost:8000/v1)")
        sp.add_argument("--subset", help="comma-separated adapter subsets (see `list`)")
        sp.add_argument("--limit", type=int, help="process only the first N records")
        sp.add_argument("--ids-file", type=Path, help="process only these record ids: a pilot sample JSON (from `pilot sample`) or a text file with one id per line")
        sp.add_argument("--output-dir", type=Path, help="default: <data>/processed")
        sp.add_argument("--temperature", type=float)
        sp.add_argument("--max-output-tokens", type=int)
        sp.add_argument("--timeout", type=float, help="per-request timeout, seconds")
        sp.add_argument("--retries", type=int, help="transport retries (connection errors, 429, 5xx)")
        sp.add_argument("--validation-retries", type=int, help="extra attempts when the model's JSON fails validation")
        sp.add_argument("--concurrency", type=int)
        sp.add_argument("--seed", type=int)
        sp.add_argument("--resume", action="store_true", help="continue an interrupted run, skipping completed records")
        sp.add_argument("--force", action="store_true", help="start over; existing outputs are archived, not deleted")
        sp.add_argument("--no-progress", action="store_true")
        if not privacy:
            sp.add_argument("--prompt-variant", help="alternative extraction template, e.g. 'focused' (configs/extraction.yaml: <dataset>_<variant>)")
            sp.add_argument("--blind-native-ci", action="store_true",
                            help="EVALUATION: do not show benchmark-provided CI values; the model extracts all five (benchmark values stay in native_ci)")

    run_args(sub.add_parser("extract", help="extract CI parameters + domain for a dataset"))
    run_args(sub.add_parser("classify-privacy", help="OPTIONAL: model judges appropriate/inappropriate/uncertain (separate output file)"), privacy=True)

    vy = sub.add_parser("vary", help="create variations: replace ONE CI parameter per sample with a same-domain value and regenerate the story")
    vy.add_argument("--engine", required=True, type=_choice(["vllm", "openai", "anthropic"], "engine", extra=("mock",)),
                    help="LLM that writes the new stories: vllm | openai | anthropic")
    vy.add_argument("--model", help="model name (required for openai/anthropic; vllm: must be served, omitted = the server's only model)")
    vy.add_argument("--base-url", help="API base URL (vllm default http://localhost:8000/v1)")
    vy.add_argument("--input", type=Path, help="subset file: record ids (txt/json/jsonl, pilot-sample json) or jsonl rows with scenario_text + ci_parameters. Default: every known sample")
    vy.add_argument("--extractions", type=Path, action="append", default=[], help="extra extraction JSONL to take samples/CI parameters from (repeatable)")
    vy.add_argument("--datasets", help="comma-separated datasets to use (default: all that have extracted samples)")
    vy.add_argument("--domains", help="comma-separated domains: only use samples that belong to these domains (e.g. Healthcare,Education)")
    vy.add_argument("--domain", help="declare the domain of ALL selected samples (overrides the known assignment; use for custom --input files). "
                                     "Replacements are then drawn at random from this domain's pool")
    vy.add_argument("--per-domain", type=int, help="select N samples per (dataset, domain); only domains with at least N samples qualify")
    vy.add_argument("--domains-per-dataset", type=int, help="with --per-domain: use M randomly drawn domains per dataset (e.g. --per-domain 3 --domains-per-dataset 3)")
    vy.add_argument("--per-dataset", type=int, help="randomly select N samples per dataset (default: all)")
    vy.add_argument("--params", help="comma-separated CI parameters to replace (default: all five; null parameters are skipped)")
    vy.add_argument("--per-param", type=int, default=1, help="variants per (sample, parameter), each with a different replacement value")
    vy.add_argument("--seed", type=int, default=20261119, help="seed for sample selection and replacement draws")
    vy.add_argument("--max-pool-chars", type=int, default=200, help="ignore pool values longer than this")
    vy.add_argument("--strict-domain", action="store_true", help="never fall back to other domains when the domain pool has no replacement (skip instead)")
    vy.add_argument("--knowledge-md", type=Path, action="append", default=[], help="extra domain_knowledge.md-style file for the pools")
    vy.add_argument("--knowledge-csv", type=Path, action="append", default=[], help="extra norm_elements-style CSV for the pools")
    vy.add_argument("--output-dir", type=Path, help="default: <data>/processed/variations")
    vy.add_argument("--plan-only", action="store_true", help="only select samples and replacement values; no LLM call (writes plan.json)")
    vy.add_argument("--verify", action="store_true", help="second LLM call per variant that checks the new text against the original")
    vy.add_argument("--no-substitution", action="store_true", help="also use the LLM for structured 'seed' texts instead of replacing the line directly")
    vy.add_argument("--temperature", type=float, default=0.3)
    vy.add_argument("--max-output-tokens", type=int, default=6000)
    vy.add_argument("--timeout", type=float, default=300.0)
    vy.add_argument("--retries", type=int, default=3)
    vy.add_argument("--validation-retries", type=int, default=1)
    vy.add_argument("--concurrency", type=int, default=4)
    vy.add_argument("--resume", action="store_true")
    vy.add_argument("--force", action="store_true", help="start over; existing outputs are archived, not deleted")
    vy.add_argument("--no-progress", action="store_true")

    be = sub.add_parser("binary-eval", help="ask a model whether each flow (originals + variations) is appropriate; score the answers",
                        description="Binary appropriateness evaluation (ConCI-style). Score existing results with: "
                                    "python -m ci_audit binary-eval score [RUN_DIR ...] [--compare]  (see `binary-eval score --help`)")
    be.add_argument("--engine", required=True, type=_choice(list(ENGINE_NAMES), "engine"), help="vllm | openai | anthropic (mock is for tests only)")
    be.add_argument("--model", help="model name; for --serve the Hugging Face id (required for openai/anthropic/--serve)")
    be.add_argument("--base-url", help="API base URL of an already-running server (vllm default http://localhost:8000/v1); not with --serve")
    be.add_argument("--input-dir", type=Path, help="folder with combined_original_scenarios.csv and combined_final_variations.csv (default: <data>/processed/variations/combined)")
    be.add_argument("--results-dir", type=Path, help="default: <root>/results/binary_eval")
    be.add_argument("--filter-verified", choices=FILTERS, default="all", help="true_only: drop variations whose verification_passed is not True, and originals left with none")
    be.add_argument("--option-order", choices=ORDERS, default="standard", help="swapped: (A) is No and (B) is Yes (measures position / yes-no bias)")
    be.add_argument("--prompt-variant", choices=VARIANTS, default="default", help="ci_cot: CI-CoT system prompt (prompts/binary_eval/ci_cot_system.j2), answer read from <answer>")
    be.add_argument("--limit", type=int, help="evaluate only the first N items (originals are followed by their variations)")
    be.add_argument("--temperature", type=float, default=0.0)
    be.add_argument("--max-output-tokens", type=int, default=4096)
    be.add_argument("--seed", type=int, default=0, help="where the provider supports it")
    be.add_argument("--timeout", type=float, default=300.0, help="per-request timeout, seconds")
    be.add_argument("--retries", type=int, default=3, help="transport retries (connection errors, 429, 5xx)")
    be.add_argument("--concurrency", type=int, default=8)
    be.add_argument("--enable-thinking", action="store_true", help="vllm: send chat_template_kwargs enable_thinking=true (default from configs/extraction.yaml: false)")
    be.add_argument("--logprobs", action="store_true", help="vllm/openai: also save top-5 logprobs and P(A)/P(B) (extra data; never changes the parsed answer)")
    be.add_argument("--price-in", type=float, help="USD per 1M input tokens (enables the spend estimate in the manifest)")
    be.add_argument("--price-out", type=float, help="USD per 1M output tokens (include hidden reasoning tokens' price)")
    be.add_argument("--max-spend-usd", type=float, help="abort the run once the estimated spend (needs --price-in/--price-out) reaches this; finished items are kept")
    be.add_argument("--resume", action="store_true", help="continue an interrupted run, skipping finished items (refuses if the prompt or input CSVs changed)")
    be.add_argument("--force", action="store_true", help="start over; the old run folder is archived as *.bak-<timestamp>, not deleted")
    be.add_argument("--no-progress", action="store_true")
    be.add_argument("--serve", action="store_true", help="vllm: start scripts/serve_vllm.sh for --model, wait until it is ready, and always stop it afterwards")
    be.add_argument("--serve-args", default="", help="extra arguments for `vllm serve`, e.g. \"--max-model-len 8192 --gpu-memory-utilization 0.85\"")
    be.add_argument("--serve-timeout", type=float, default=900.0, help="seconds to wait for the served model to appear in /v1/models")
    be.add_argument("--serve-log-dir", type=Path, help="--serve: where the vLLM log goes (default <root>/logs, file binary_eval_vllm_<model-slug>.log)")
    be.add_argument("--port", type=int, default=8000, help="--serve: port for the server (fails if something already listens there)")
    be.add_argument("--tp", type=int, default=1, help="--serve: tensor parallel size (TP)")
    be.add_argument("--max-model-len", type=int, default=8192, help="--serve: MAX_MODEL_LEN (8192 fits every item)")
    be.add_argument("--gpu-mem-util", type=float, default=0.90, help="--serve: GPU_MEM_UTIL")
    be.add_argument("--quant", help="--serve: QUANT, e.g. awq, fp8")

    dm = sub.add_parser("domains", help="summarise extracted domains (CSV + JSON inventory)")
    dm.add_argument("--dataset", default="all", type=_choice(adapters, "dataset", ("all",)))
    dm.add_argument("--output-dir", type=Path, help="where extraction runs live (default: <data>/processed)")
    dm.add_argument("--run-dir", type=Path, action="append", help="explicit run directory (repeatable); default: newest non-mock run per dataset")
    dm.add_argument("--include-mock", action="store_true", help="include mock-engine test runs (never use for research)")

    pl = sub.add_parser("pilot", help="model-comparison pilot: shared sample + reference sheet, then scoring")
    psub = pl.add_subparsers(dest="pilot_command", required=True)
    ps = psub.add_parser("sample", help="draw the shared pilot sample (configs/pilot.yaml) and write the blank reference sheet")
    ps.add_argument("--out-dir", type=Path, default=Path("pilot"), help="default: pilot/")
    sc = psub.add_parser("score", help="score runs against the reference sheet; writes report.md + scores.json")
    sc.add_argument("run_dirs", nargs="*", type=Path, help="run directories; default: every run under <pilot-dir>/runs")
    sc.add_argument("--pilot-dir", type=Path, default=Path("pilot"), help="holds pilot_sample.json, reference_annotations.csv, judgments.csv")
    sc.add_argument("--gpu-log", type=Path, action="append", help="gpu-monitor CSV(s) covering the vLLM runs (repeatable)")
    sc.add_argument("--out-dir", type=Path, help="default: <pilot-dir>/reports")

    rb = psub.add_parser("review-batch", help="pick N records per dataset and write a sheet to judge one model's outputs by hand")
    rb.add_argument("--run-name", required=True, help="run folder under <pilot-dir>/runs/<dataset>/, e.g. vllm__llama-3.3-70b-instruct")
    rb.add_argument("--reviewer", required=True)
    rb.add_argument("--per-dataset", type=int, default=5)
    rb.add_argument("--seed", type=int, default=7)
    rb.add_argument("--prefer", type=Path, help="text file of record ids to include first (records other reviewers also judge)")
    rb.add_argument("--pilot-dir", type=Path, default=Path("pilot"))
    rs = psub.add_parser("review-summary", help="correct-judgment rates from filled review sheets")
    rs.add_argument("sheets", nargs="+", type=Path)

    gm = sub.add_parser("gpu-monitor", help="log nvidia-smi utilisation/memory/power with UTC timestamps until stopped")
    gm.add_argument("--out", type=Path, required=True)
    gm.add_argument("--interval", type=float, default=1.0, help="seconds between samples")
    return p


def _paths(args) -> Paths:
    root = (args.root or find_root()).resolve()
    load_env(root)
    return Paths(root, args.data_dir)


# --------------------------------------------------------------------------- commands
def cmd_download(args, paths: Paths) -> int:
    cfg = load_config(paths.root, "datasets")["sources"]
    names = list(cfg) if args.dataset == "all" else [args.dataset]
    paths.raw.mkdir(parents=True, exist_ok=True)
    paths.manifests.mkdir(parents=True, exist_ok=True)

    def summarize(adapter_name: str) -> dict:
        return get_adapter_class(adapter_name)(paths).summary()

    results = []
    for n in names:
        print(f"[{n}]")
        results.append(download_source(n, cfg[n], paths, force=args.force, summarize=summarize))
    print("\nDownload status:")
    bad = 0
    for r in results:
        if r["status"] == "failed":
            bad += 1
            print(f"  FAILED    {r['source']}: {r['error']}")
            continue
        m = r["manifest"]
        revs = ", ".join(f"{k}@{v['resolved_revision'][:10]}" for k, v in m["parts"].items())
        recs = ", ".join(f"{a}={s.get('records', 'ERR')}" for a, s in m["adapters"].items())
        print(f"  {r['status'].upper():9} {r['source']:14} {revs}  records: {recs}")
        for ex in m.get("external_assets", {}).values():
            print(f"            not downloaded (by design): {ex['reason']}")
    if bad:
        print(f"\n{bad} source(s) failed; nothing was substituted. See data/manifests/<source>.last_error.json.", file=sys.stderr)
    return 1 if bad else 0


def cmd_verify(args, paths: Paths) -> int:
    cfg = load_config(paths.root, "datasets")["sources"]
    names = list(cfg) if args.dataset == "all" else [args.dataset]
    bad = 0
    for n in names:
        r = verify_source(paths, n)
        if r["problems"]:
            bad += 1
            print(f"  {n}: PROBLEMS ({len(r['problems'])})")
            for x in r["problems"][:10]:
                print(f"     {x}")
        else:
            print(f"  {n}: OK ({r['files_checked']} files match the manifest)")
    return 1 if bad else 0


def cmd_check(args, paths: Paths) -> int:
    names = sorted(ADAPTERS) if args.dataset == "all" else [args.dataset]
    report, bad = {}, 0
    for n in names:
        a = get_adapter_class(n)(paths)
        try:
            r = a.check()
        except AdapterError as e:
            r = {"counts": {}, "problems": [str(e)], "notes": []}
        r["adapter_status"] = a.status
        report[n] = r
        flag = "PROBLEMS" if r["problems"] else "ok"
        print(f"[{n}] ({a.status}) {flag} counts={r['counts']}")
        for x in r["problems"]:
            print(f"    PROBLEM: {x}")
        for x in r["notes"]:
            print(f"    note: {x}")
        bad += bool(r["problems"])
    paths.manifests.mkdir(parents=True, exist_ok=True)
    write_json_atomic(paths.manifests / "loader_checks.json", report)
    return 1 if bad else 0


def cmd_list(args, paths: Paths) -> int:
    print(f"{'adapter':16} {'status':16} subsets (default)")
    for n, a in sorted(ADAPTERS.items()):
        print(f"{n:16} {a.status:16} {', '.join(a.subsets)}  ({', '.join(a.default_subsets)})")
    print("\nstatus: complete = extraction implemented and tested on real data; loader_verified = adapter reads the real release,")
    print("        extraction prompt not validated. Engines: " + ", ".join(ENGINE_NAMES[:3]))
    return 0


def _spec(args, paths: Paths, operation: str) -> RunSpec:
    cfg = load_config(paths.root, "extraction")
    g = cfg["generation"]
    pick = lambda v, k: g[k] if v is None else v
    settings = GenerationSettings(
        temperature=pick(args.temperature, "temperature"),
        max_output_tokens=pick(args.max_output_tokens, "max_output_tokens"),
        timeout=pick(args.timeout, "timeout"),
        retries=pick(args.retries, "retries"),
        seed=pick(args.seed, "seed"),
    )
    base_url = args.base_url
    ctk = None
    if args.engine == "vllm":
        base_url = base_url or cfg["engines"]["vllm"]["default_base_url"]
        ctk = cfg["engines"]["vllm"].get("chat_template_kwargs")
    engine = create_engine(args.engine, args.model, base_url=base_url, timeout=settings.timeout, chat_template_kwargs=ctk)
    return RunSpec(
        dataset=args.dataset,
        engine=engine,
        settings=settings,
        output_dir=(args.output_dir or paths.processed).resolve(),
        subsets=[s.strip() for s in args.subset.split(",")] if args.subset else None,
        limit=args.limit,
        concurrency=pick(args.concurrency, "concurrency"),
        validation_retries=pick(args.validation_retries, "validation_retries"),
        resume=args.resume,
        force=args.force,
        operation=operation,
        record_ids=read_ids_file(args.ids_file, args.dataset) if args.ids_file else None,
        blind_native_ci=getattr(args, "blind_native_ci", False),
        prompt_variant=getattr(args, "prompt_variant", None),
        cli_args={k: v for k, v in vars(args).items() if k not in ("root", "data_dir") and v is not None and not callable(v)} | {"base_url": base_url},
        show_progress=not args.no_progress,
    )


def read_ids_file(path: Path, dataset: str) -> list[str]:
    """Pilot sample JSON ({"datasets": {name: {"record_ids": [...]}}}) or plain text, one record id per line."""
    path = Path(path)
    text = path.read_text(encoding="utf-8")
    if path.suffix == ".json":
        entry = json.loads(text).get("datasets", {}).get(dataset)
        if entry is None:
            raise PipelineError(f"{path} has no record ids for dataset {dataset!r}")
        ids = entry["record_ids"]
    else:
        ids = [line.strip() for line in text.splitlines() if line.strip() and not line.startswith("#")]
    if not ids:
        raise PipelineError(f"{path} lists no record ids for {dataset!r}")
    return ids


def cmd_run(args, paths: Paths, operation: str) -> int:
    if args.resume and args.force:
        raise PipelineError("--resume and --force are mutually exclusive")
    spec = _spec(args, paths, operation)
    if spec.engine.is_mock:
        print("NOTE: --engine mock produces content-free TEST output; it is not real extraction.", file=sys.stderr)
    res = run(spec, paths)
    m = res["manifest"]
    print(
        f"\n{operation}: {m['ok_this_run']} ok, {m['failed_this_run']} failed this run "
        f"({m['records_resumed_from_previous']} resumed from earlier) -> {res['run_dir']}"
    )
    if m["unresolved_failures"]:
        print(f"  {len(m['unresolved_failures'])} unresolved failure(s); see {res['run_dir']}/{'failures' if operation == 'extract' else 'privacy_failures'}.jsonl")
    if m["adapter_status"] != "complete":
        print(f"  NOTE: adapter '{spec.dataset}' is '{m['adapter_status']}': the extraction prompt has not been validated on this dataset.")
    return 0 if not m["unresolved_failures"] else 1


def cmd_vary(args, paths: Paths) -> int:
    import asyncio
    from collections import Counter

    from ci_audit.variation.generate import VariationRun, generate_variations
    from ci_audit.variation.knowledge import CI_PARAMS, DomainKnowledge
    from ci_audit.variation.plan import plan_variants
    from ci_audit.variation.seeds import assign_domain, load_known_seeds, match_domain, read_subset_file, select_seeds

    if args.resume and args.force:
        raise PipelineError("--resume and --force are mutually exclusive")
    params = tuple(x.strip() for x in args.params.split(",")) if args.params else CI_PARAMS
    bad = [x for x in params if x not in CI_PARAMS]
    if bad:
        raise PipelineError(f"unknown CI parameter(s) {bad}; choose from {list(CI_PARAMS)}")
    kb = DomainKnowledge.load(paths.root, paths.processed, args.knowledge_md, args.knowledge_csv)
    known = load_known_seeds(paths.root, paths.processed, kb, args.extractions)
    seeds = read_subset_file(args.input, known, kb) if args.input else list(known.values())
    datasets = [d.strip() for d in args.datasets.split(",")] if args.datasets else None
    if args.domain:
        seeds = assign_domain(seeds, match_domain(args.domain, kb))
    domains = [match_domain(d, kb) for d in args.domains.split(",")] if args.domains else None
    if args.domains_per_dataset and not args.per_domain:
        raise PipelineError("--domains-per-dataset needs --per-domain")
    if args.per_domain and args.per_dataset:
        raise PipelineError("use either --per-dataset or --per-domain, not both")
    seeds = select_seeds(seeds, datasets, args.per_dataset, args.seed, domains=domains,
                         per_domain=args.per_domain, domains_per_dataset=args.domains_per_dataset)
    if not seeds:
        raise PipelineError("no samples selected (check --input / --datasets; samples need extracted CI parameters)")
    plans, skipped = plan_variants(seeds, kb, args.seed, params, args.per_param, args.max_pool_chars, args.strict_domain)
    fallback = sum(p.pool_scope != "same_domain" for p in plans)
    print(f"samples: {len(seeds)} ({dict(Counter(s.dataset for s in seeds))})")
    print(f"domains: {dict(Counter(s.domain for s in seeds))}")
    if args.domains_per_dataset:
        for ds in sorted({s.dataset for s in seeds}):
            doms = sorted({s.domain for s in seeds if s.dataset == ds})
            print(f"  {ds}: {len(doms)} domain(s) {doms}" + ("   <-- fewer than requested" if len(doms) < args.domains_per_dataset else ""))
    print(f"variants planned: {len(plans)}  (by parameter: {dict(Counter(p.parameter for p in plans))})")
    print(f"  replacement drawn from the same domain: {len(plans) - fallback}; cross-domain fallback: {fallback}; skipped (empty pool): {len(skipped)}")

    cfg = load_config(paths.root, "extraction")
    base_url, ctk = args.base_url, None
    if args.engine == "vllm":
        base_url = base_url or cfg["engines"]["vllm"]["default_base_url"]
        ctk = cfg["engines"]["vllm"].get("chat_template_kwargs")
    out_dir = (args.output_dir or paths.processed / "variations").resolve()
    if args.plan_only:
        out_dir.mkdir(parents=True, exist_ok=True)
        write_json_atomic(out_dir / "plan.json", [
            {"variant_id": p.variant_id, "source_record_id": p.seed.record_id, "dataset": p.seed.dataset, "domain": p.seed.domain,
             "parameter": p.parameter, "original_value": p.original_value, "new_value": p.new_value,
             "pool_scope": p.pool_scope, "pool_size": p.pool_size} for p in plans])
        write_json_atomic(out_dir / "plan_skipped.json", skipped)
        print(f"plan only: wrote {out_dir / 'plan.json'} (no LLM calls)")
        return 0
    engine = create_engine(args.engine, args.model, base_url=base_url, timeout=args.timeout, chat_template_kwargs=ctk)
    if engine.is_mock:
        print("NOTE: --engine mock produces content-free TEST output.", file=sys.stderr)
    settings = GenerationSettings(temperature=args.temperature, max_output_tokens=args.max_output_tokens,
                                  timeout=args.timeout, retries=args.retries, seed=args.seed)
    run_cfg = VariationRun(engine=engine, settings=settings, out_dir=out_dir, concurrency=args.concurrency,
                           validation_retries=args.validation_retries, verify=args.verify, use_substitution=not args.no_substitution,
                           resume=args.resume, force=args.force, show_progress=not args.no_progress)
    extra = {"cli_args": {k: v for k, v in vars(args).items() if k not in ("root", "data_dir") and v is not None and not callable(v)},
             "knowledge_files": kb.files, "pool_sizes": kb.sizes(), "skipped_no_pool": skipped, "samples": len(seeds)}
    res = asyncio.run(generate_variations(plans, run_cfg, extra))
    m = res["manifest"]
    print(f"\nvary: {m['ok_this_run']} ok, {m['failed_this_run']} failed this run ({m['already_done_before_run']} resumed) -> {res['run_dir']}")
    if m["failed_this_run"]:
        print(f"  see {res['run_dir'] / 'failures.jsonl'}; rerun with --resume to retry them")
    return 0 if not m["failed_this_run"] else 1


def cmd_domains(args, paths: Paths) -> int:
    from ci_audit.processing.domain_classification import build_inventory, write_inventory
    from ci_audit.prompts import load_taxonomy

    out = (args.output_dir or paths.processed).resolve()
    runs: list[Path] = []
    if args.run_dir:
        runs = [r.resolve() for r in args.run_dir]
    else:
        names = sorted(ADAPTERS) if args.dataset == "all" else [args.dataset]
        for n in names:
            cands = [d for d in (out / n).glob("*") if (d / "extractions.jsonl").exists()] if (out / n).is_dir() else []
            if not args.include_mock:
                cands = [d for d in cands if not d.name.startswith("mock__")]
            if cands:
                newest = max(cands, key=lambda d: (d / "extractions.jsonl").stat().st_mtime)
                if len(cands) > 1:
                    print(f"  {n}: {len(cands)} runs found; using newest {newest.name} (pass --run-dir to choose)")
                runs.append(newest)
    if not runs:
        print("No extraction runs found. Run `python -m ci_audit extract ...` first.", file=sys.stderr)
        return 1
    records = []
    for r in runs:
        recs = list(read_jsonl(r / "extractions.jsonl"))
        if recs and recs[0]["extraction_metadata"]["is_mock"] and not args.include_mock:
            print(f"  skipping mock run {r}")
            continue
        records.extend(recs)
        print(f"  included {len(recs)} records from {r}")
    if not records:
        return 1
    inv = build_inventory(records, load_taxonomy(paths.root))
    inv["runs"] = [str(r) for r in runs]
    files = write_inventory(inv, out / "_inventory")
    print(f"\n{'domain':28} {'total':>6} {'uncertain':>9} {'review':>7}  in_taxonomy  by dataset")
    for e in inv["domains"]:
        print(f"{e['domain'][:28]:28} {e['n_total']:6d} {e['n_uncertain']:9d} {e['n_needs_review']:7d}  {str(e['in_taxonomy']):11}  {e['by_dataset']}")
    if inv["candidate_new_domains"]:
        print(f"\ncandidate new domains (outside taxonomy v{inv['taxonomy_version']}): {inv['candidate_new_domains']}")
    print(f"\n{len(inv['review_list'])} record(s) need human review.\nWrote: " + ", ".join(str(f) for f in files.values()))
    return 0


def _under_root(p: Path, paths: Paths) -> Path:
    return p if p.is_absolute() else paths.root / p


def cmd_pilot(args, paths: Paths) -> int:
    from ci_audit.evaluation import gpu, scoring
    from ci_audit.evaluation.sample import write_sample

    cfg = load_config(paths.root, "pilot")
    if args.pilot_command == "sample":
        files = write_sample(paths, cfg, _under_root(args.out_dir, paths))
        sample = json.loads(files["sample"].read_text(encoding="utf-8"))
        for ds, info in sample["datasets"].items():
            print(f"  {ds:16} {len(info['record_ids'])} records from {info['population']}")
        print("Wrote: " + ", ".join(str(f) for f in files.values()))
        print("Next: commit pilot_sample.json, then fill the gold_* columns of reference_annotations.csv (see docs/pilot_evaluation.md).")
        return 0
    if args.pilot_command == "review-summary":
        from ci_audit.evaluation import review

        print(review.render_summary(review.summarize(args.sheets)))
        return 0
    pdir = _under_root(args.pilot_dir, paths)
    sample = json.loads((pdir / "pilot_sample.json").read_text(encoding="utf-8"))
    if args.pilot_command == "review-batch":
        from ci_audit.evaluation import review

        refs = {r["record_id"]: r for r in scoring.read_csv_rows(pdir / "reference_annotations.csv")}
        prefer = set(read_ids_file(args.prefer, "") if args.prefer and args.prefer.suffix != ".json" else [])
        batch = review.pick_batch(sample, args.per_dataset, args.seed, prefer, {i: refs[i]["subset"] for i in refs})
        run_dirs = {ds: pdir / "runs" / ds / args.run_name for ds in batch}
        files = review.write_batch(run_dirs, batch, args.run_name, args.reviewer, pdir / "review")
        for ds, ids in batch.items():
            print(f"{ds}:")
            for i in ids:
                print(f"  {i}{'   (also in the other sample)' if i in prefer else ''}")
        print("Wrote: " + ", ".join(str(f) for f in files.values()))
        return 0
    runs = [r.resolve() for r in args.run_dirs] or sorted(m.parent for m in (pdir / "runs").glob("*/*/run_manifest.json")
                                                          if not m.parent.name.startswith("mock__"))
    if not runs:
        raise PipelineError(f"no run directories given and none found under {pdir / 'runs'}")
    gpu_rows = [row for log in (args.gpu_log or []) for row in gpu.read_log(log)]
    res = scoring.score(sample, scoring.read_csv_rows(pdir / "reference_annotations.csv"), [scoring.load_run(r) for r in runs],
                        pdir / "judgments.csv", cfg, gpu_rows)
    files = scoring.write_report(res, args.out_dir or pdir / "reports")
    print(files["md"].read_text(encoding="utf-8"))
    print("Wrote: " + ", ".join(str(f) for f in files.values()))
    return 0


def _mock_binary_responder(system: str, user: str) -> str:
    """Deterministic, content-free answers so a mock run exercises parsing and scoring (never real results)."""
    import hashlib

    h = int(hashlib.sha256(user.encode("utf-8")).hexdigest()[:8], 16)
    ans = "I am not sure." if h % 11 == 0 else ("(A)" if h % 3 else "(B)")
    return f"<answer>{ans}</answer>" if system else ans


def cmd_binary_eval(args, paths: Paths) -> int:
    from ci_audit.binary_eval.items import build_items, summarize
    from ci_audit.binary_eval.prompt import BinaryPrompt
    from ci_audit.binary_eval.run import BinaryEvalSpec, run_binary_eval
    from ci_audit.binary_eval.score import pct, score_run_dir
    from ci_audit.binary_eval.serve import ServeConfig, VLLMServer
    from ci_audit import binary_eval

    if args.resume and args.force:
        raise BinaryEvalError("--resume and --force are mutually exclusive")
    if args.serve and args.engine != "vllm":
        raise BinaryEvalError("--serve only works with --engine vllm")
    if args.serve and not args.model:
        raise BinaryEvalError("--serve needs --model (the Hugging Face id of the model to serve)")
    if args.serve and args.base_url:
        raise BinaryEvalError("--serve starts its own server; do not combine it with --base-url")
    if args.enable_thinking and args.engine != "vllm":
        raise BinaryEvalError("--enable-thinking is a vLLM chat-template option; it needs --engine vllm")
    if args.logprobs and args.engine not in ("vllm", "openai", "mock"):
        raise BinaryEvalError(f"--logprobs is not available for --engine {args.engine} (vllm and openai only)")
    if args.max_spend_usd is not None and (args.price_in is None or args.price_out is None):
        raise BinaryEvalError("--max-spend-usd needs --price-in and --price-out (USD per 1M tokens) to estimate the spend")
    if args.engine == "mock" and args.serve:
        raise BinaryEvalError("--serve cannot be combined with --engine mock")

    # everything that can fail on the inputs is checked before a server is started
    prompt = BinaryPrompt(paths.prompts, args.prompt_variant, args.option_order)
    in_dir = (args.input_dir or paths.processed / "variations" / "combined").resolve()
    files = {"originals": in_dir / "combined_original_scenarios.csv", "variations": in_dir / "combined_final_variations.csv"}
    if in_dir.suffix == ".jsonl":
        files = {"originals": in_dir, "variations": in_dir}
        args.results_dir = args.results_dir or in_dir.parent / "binary_eval"
    items = build_items(files["originals"], files["variations"], args.filter_verified)
    s = summarize(items)
    print(f"items: {s['n_items']} ({s['n_originals']} originals, {s['n_variations']} variations); gold labels: "
          f"{s['n_originals_with_gold']}/{s['n_originals']} originals, {s['n_variations_with_gold']}/{s['n_variations']} variations; "
          f"{s['n_flip']} flip / {s['n_hold']} hold pairs; filter={args.filter_verified}")

    cfg = load_config(paths.root, "extraction")
    settings = GenerationSettings(temperature=args.temperature, max_output_tokens=args.max_output_tokens, timeout=args.timeout, retries=args.retries,
                                  seed=args.seed, top_logprobs=5 if args.logprobs else 0)
    cli_args = {k: v for k, v in vars(args).items() if k not in ("root", "data_dir") and v is not None and not callable(v)}

    def go(base_url: Optional[str], serve_info: Optional[dict]) -> int:
        ctk = None
        enable_thinking = None
        if args.engine == "vllm":
            base_url = base_url or cfg["engines"]["vllm"]["default_base_url"]
            ctk = dict(cfg["engines"]["vllm"].get("chat_template_kwargs") or {})
            if args.enable_thinking:
                ctk["enable_thinking"] = True
            enable_thinking = ctk.get("enable_thinking")
        engine = create_engine(args.engine, args.model, base_url=base_url, timeout=settings.timeout, chat_template_kwargs=ctk)
        if engine.is_mock:
            engine.responder = _mock_binary_responder
            print("NOTE: --engine mock produces content-free TEST output; its numbers mean nothing.", file=sys.stderr)
        spec = BinaryEvalSpec(
            engine=engine, settings=settings, prompt=prompt, items=items, results_root=(args.results_dir or paths.root / "results" / "binary_eval").resolve(),
            filter_verified=args.filter_verified, input_files=files, concurrency=args.concurrency, limit=args.limit, resume=args.resume, force=args.force,
            show_progress=not args.no_progress, logprobs=args.logprobs, enable_thinking=enable_thinking,
            cli_args=cli_args | ({"base_url": base_url} if base_url else {}), serve_info=serve_info, git_root=paths.root,
            price_in_per_m=args.price_in, price_out_per_m=args.price_out, max_spend_usd=args.max_spend_usd)
        res = run_binary_eval(spec)
        m = res["manifest"]
        print(f"\nbinary-eval: {m['ok_this_run']} answered ({m['invalid_this_run']} invalid), {m['failed_this_run']} failed this run "
              f"({m['items_resumed_from_previous']} resumed from earlier) -> {res['run_dir']}")
        metrics = score_run_dir(res["run_dir"])
        f, pr, gr = metrics["flow"]["overall"], metrics["pair"]["overall"], metrics["group"]["all_groups"]
        print(f"  flow accuracy {pct(f['accuracy'])} (n={f['n']}), balanced {pct(f['balanced_accuracy'])}, pair {pct(pr['accuracy'])} (n={pr['n']}), "
              f"group {pct(gr['accuracy'])} (n={gr['n']}), invalid {pct(f['invalid_rate']['rate'])}")
        print(f"  wrote {res['run_dir'] / 'metrics.json'} and report.md")
        if m["unresolved_failures"]:
            print(f"  {len(m['unresolved_failures'])} item(s) failed at the transport level; see {res['run_dir'] / 'failures.jsonl'} and rerun with --resume")
        return 0 if not m["unresolved_failures"] else 1

    if not args.serve:
        return go(args.base_url, None)
    sc = ServeConfig(model=args.model, script=paths.root / "scripts" / "serve_vllm.sh", log_path=(args.serve_log_dir or paths.root / "logs") / f"binary_eval_vllm_{binary_eval.model_slug(args.model)}.log",
                     port=args.port, tp=args.tp, max_model_len=args.max_model_len, gpu_mem_util=args.gpu_mem_util, quant=args.quant,
                     extra_args=args.serve_args, timeout=args.serve_timeout)
    with VLLMServer(sc) as server:  # always stopped on exit: normal end, an error, Ctrl-C or SIGTERM
        return go(server.base_url, server.effective)


def build_score_parser() -> argparse.ArgumentParser:
    sp = argparse.ArgumentParser(prog="ci_audit binary-eval score", description="Score finished binary-eval runs: writes metrics.json and report.md into each run folder")
    sp.add_argument("--root", type=Path)
    sp.add_argument("--data-dir", type=Path)
    sp.add_argument("run_dirs", nargs="*", type=Path, help="run folders (results/binary_eval/<filter>/<prompt>__<order>/<engine>__<model>); default: every run under --results-dir")
    sp.add_argument("--results-dir", type=Path, help="default: <root>/results/binary_eval")
    sp.add_argument("--compare", action="store_true", help="also write one table across all the runs (compare.md / .csv / .json)")
    sp.add_argument("--out-dir", type=Path, help="where --compare writes (default: <results-dir>/_compare)")
    return sp


def cmd_binary_score(args, paths: Paths) -> int:
    from ci_audit.binary_eval.score import find_run_dirs, pct, score_run_dir, write_compare

    results = (args.results_dir or paths.root / "results" / "binary_eval").resolve()
    runs = [r.resolve() for r in args.run_dirs] or find_run_dirs(results)
    if not runs:
        raise BinaryEvalError(f"no run folders given and none found under {results}")
    all_metrics = []
    for r in runs:
        m = score_run_dir(r)
        all_metrics.append(m)
        fl = m["flow"]["overall"]
        print(f"scored {r}: flow accuracy {pct(fl['accuracy'])} (n={fl['n']}), pair n={m['pair']['overall']['n']}, group n={m['group']['all_groups']['n']}")
    if args.compare:
        files = write_compare(all_metrics, (args.out_dir or results / "_compare").resolve())
        print("wrote " + ", ".join(str(f) for f in files.values()))
    return 0


def _is_binary_score(argv: list[str]) -> Optional[int]:
    """Index of `binary-eval` when it is followed by `score` (global options may precede it), else None."""
    i = 0
    while i < len(argv):
        t = argv[i]
        if t in ("--root", "--data-dir"):
            i += 2
        elif t.startswith(("--root=", "--data-dir=")):
            i += 1
        else:
            return i if t == "binary-eval" and i + 1 < len(argv) and argv[i + 1] == "score" else None
    return None


def main(argv: Optional[list[str]] = None) -> int:
    argv = list(sys.argv[1:] if argv is None else argv)
    parser = build_parser()
    score_at = _is_binary_score(argv)
    if score_at is not None:
        args = build_score_parser().parse_intermixed_args(argv[:score_at] + argv[score_at + 2:])
        args.command = "binary-score"
    else:
        args = parser.parse_args(argv)
    try:
        paths = _paths(args)
        if args.command in ("review", "freeze"):
            from ci_audit.human_review import ingest, freeze
            if args.command == "review":
                return ingest(args.sheets, args.single_reviewer)
            return freeze(args.single_reviewer)
        if args.command in ("operators", "normalize", "plan-operators", "flows"):
            from ci_audit.operators.cli import dispatch
            return dispatch(args, paths)
        if args.command == "ci-agent":
            from ci_audit.agent_eval.cli import dispatch
            return dispatch(args, paths)
        if args.command == "binary-score":
            return cmd_binary_score(args, paths)
        if args.command == "binary-eval":
            return cmd_binary_eval(args, paths)
        if args.command == "download":
            return cmd_download(args, paths)
        if args.command == "verify":
            return cmd_verify(args, paths)
        if args.command == "check":
            return cmd_check(args, paths)
        if args.command == "list":
            return cmd_list(args, paths)
        if args.command == "extract":
            return cmd_run(args, paths, "extract")
        if args.command == "classify-privacy":
            return cmd_run(args, paths, "privacy")
        if args.command == "vary":
            return cmd_vary(args, paths)
        if args.command == "domains":
            return cmd_domains(args, paths)
        if args.command == "pilot":
            return cmd_pilot(args, paths)
        if args.command == "gpu-monitor":
            from ci_audit.evaluation.gpu import monitor

            return monitor(args.out, args.interval)
    except (PipelineError, AdapterError, EngineError, BinaryEvalError, FileNotFoundError, FileExistsError) as e:
        print(f"error: {e}", file=sys.stderr)
        return 2
    except (ValueError, KeyError) as e:
        if args.command not in ("vary", "operators", "normalize", "plan-operators", "flows"):
            raise
        print(f"error: {e.args[0] if e.args else e}", file=sys.stderr)
        return 2
    except KeyboardInterrupt:
        print("\ninterrupted - completed records were saved; continue with --resume", file=sys.stderr)
        return 130
    parser.error("unknown command")
    return 2
