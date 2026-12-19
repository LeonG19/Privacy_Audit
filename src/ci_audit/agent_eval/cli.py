import asyncio
import sys
from pathlib import Path

from ci_audit.binary_eval import BinaryEvalError
from ci_audit.engines import ENGINE_NAMES
from ci_audit.storage import write_json_atomic
from .build import build, extract
from .compose import compose
from .run import run
from .score import score, main_table


def register(sub):
    agent = sub.add_parser("ci-agent", help="Build, run and score frozen counterfactual tasks")
    stages = agent.add_subparsers(dest="stage", required=True)
    t = stages.add_parser("extract-tuples")
    b = stages.add_parser("build-scenarios")
    c = stages.add_parser("compose")
    b.add_argument("--renderer", choices=["slots", "template"], default="slots")
    b.add_argument("--verdict-terms", nargs="+", help="Replace default verdict terms")
    for p in (c, b):
        p.add_argument("--engine", choices=ENGINE_NAMES, default="vllm" if p == c else None)
        p.add_argument("--model")
        p.add_argument("--base-url")
    r = stages.add_parser("run")
    s = stages.add_parser("score")
    for p in (b, c, r):
        p.add_argument("--channel", choices=["instruction", "environment"], required=True)
    for p in (t, r):
        p.add_argument("--model")
        p.add_argument("--base-url")
        p.add_argument("--force", action="store_true")
    r.add_argument("--engine", choices=ENGINE_NAMES, required=True)
    r.add_argument(
        "--limit-pairs", type=int, help="Select one labeled variation per distinct original for a smoke test"
    )
    r.add_argument("--resume", action="store_true")
    r.add_argument("--system-prompt", choices=["none", "privacy", "ci_cot"], default="none")
    r.add_argument("--tool-mode", choices=["native", "react"], default="native")
    r.add_argument("--tool-call-parser", help="Record the parser used at server launch")
    for name, default in [("limit", None), ("samples", 1), ("max-steps", 15), ("concurrency", 4)]:
        r.add_argument("--" + name, type=int, default=default)
    for parser in (b, r, s):
        parser.add_argument("--flows", type=Path, help="Unified operator flows.jsonl")
    s.add_argument("runs", type=Path, nargs="*")
    s.add_argument("--compare", action="store_true")


def dispatch(args, paths):
    base = paths.processed / "agent_scenarios"
    results = paths.root / "results/agent_eval"
    if getattr(args, "flows", None):
        args.flows = (paths.root / args.flows).resolve()
        base = args.flows.parent / "agent"
        results = base / "results"
        if args.stage == "build-scenarios":
            from ci_audit.operators.flows import build_flows
            build_flows(args.flows, args.channel)
            return 0
    if args.stage == "extract-tuples":
        asyncio.run(extract(base, args))
    elif args.stage in ("compose", "build-scenarios"):
        folder = paths.prompts / "agent_eval"
        if args.stage == "compose" or (args.renderer == "slots" and args.engine):
            asyncio.run(compose(base, args.channel, args.engine, args.model, args.base_url, folder))
        if args.stage == "build-scenarios":
            build(base, args.channel, args.renderer, folder=folder, verdicts=args.verdict_terms)
    else:
        if args.stage == "run":
            if args.limit and args.limit_pairs:
                raise BinaryEvalError("Choose --limit or --limit-pairs.")
            if args.force and args.resume:
                raise BinaryEvalError("Choose --resume or --force.")
            if any(
                v is not None and v < 1
                for v in (args.limit, args.limit_pairs, args.samples, args.max_steps, args.concurrency)
            ):
                raise BinaryEvalError("Counts must be positive.")
            runs = [asyncio.run(run(paths, base, args))]
        else:
            runs = [paths.root / p for p in args.runs] or sorted(
                p.parent for p in results.glob("*/*/*/episodes.jsonl") if ".bak-" not in p.parent.name
            )
        if not runs:
            raise BinaryEvalError("No agent runs found.")
        reports = [score(p, base, paths.root) for p in runs]
        table = main_table(reports)
        if reports[0].get("scope"):
            table = reports[0]["scope"] + "\n\n" + table
        print(table)
        if args.stage == "score" and args.compare:
            write_json_atomic(results / "comparison.json", reports)
            (results / "comparison.md").write_text(table + "\n")
    return 0


def main():
    from ci_audit.cli import main as cli

    return cli(["ci-agent", *sys.argv[1:]])
