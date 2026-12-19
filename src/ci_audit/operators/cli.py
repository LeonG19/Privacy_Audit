"""Command entry points for the operator dataset."""

import os, asyncio
from pathlib import Path


def register(sub):
    for name, actions in {
        "operators": [
            "propose",
            "core-sheet",
            "ingest-regulations",
            "theory",
            "verify-quotes",
            "ingest-local",
            "contrasts",
            "review-sheet",
            "review-import",
            "freeze",
            "validate",
        ],
        "normalize": ["run", "repair", "review-sheet", "review-import"],
        "plan-operators": [],
        "flows": ["generate", "review-sheet", "pipeline"],
    }.items():
        p = sub.add_parser(name)
        if actions:
            p.add_argument(
                "action",
                choices=actions,
                nargs="?" if name == "normalize" else None,
                default="run",
            )
        if name == "operators":
            p.add_argument("--source", default="all")
            p.add_argument(
                "--sheet",
                type=Path,
                default=Path("data/operators/review/operators_review.csv"),
            )
            p.add_argument(
                "--file", type=Path, default=Path("data/operators/review/reviewed.json")
            )
            p.add_argument("--version", type=int, default=1)
            p.add_argument("--reviewer", choices=["human", "llm"], default="human")
            p.add_argument("--provisional", action="store_true")
        if name != "operators":
            p.add_argument("--run", default=".")
            p.add_argument("--split", choices=["dev", "test", "all"], default="all")
        if name == "normalize":
            p.add_argument("--limit", type=int)
        if name in ("flows", "plan-operators"):
            p.add_argument(
                "--operators",
                type=Path,
                default=Path("data/operators/operators_v1.json"),
            )
            p.add_argument("--smoke", action="store_true")
        if name == "plan-operators":
            p.add_argument("--include-theory", action="store_true")
        if name != "plan-operators":
            p.add_argument("--engine", default="openai")
            p.add_argument("--model", default="gpt-4.1")
            p.add_argument("--base-url")


def dispatch(a, paths):
    from . import core, review, contrasts, propose, seeds, plan, flows

    cwd = Path.cwd()
    try:
        os.chdir(paths.root)
        if hasattr(a, "run") and (
            Path(a.run).is_absolute() or ".." in Path(a.run).parts
        ):
            raise ValueError("Use a relative run name")
        if a.command == "operators":
            if a.action == "verify-quotes":
                review.reverify()
            if a.action == "core-sheet":
                from .tonight import build

                build()
            if a.action == "ingest-regulations":
                from .regulations import ingest

                ingest()
            if a.action == "theory":
                from .theory import generate

                generate()
            if a.action == "ingest-local":
                from .local import ingest

                asyncio.run(ingest(a))
            if a.action == "propose":
                asyncio.run(propose.propose(a))
            if a.action == "contrasts":
                contrasts.contrasts(a.source)
            if a.action == "review-sheet":
                review.review_sheet()
            if a.action == "review-import":
                review.import_sheet(a.sheet)
            if a.action == "freeze":
                if a.reviewer == "llm":
                    if not a.provisional:
                        raise ValueError("LLM review is pilot only")
                    from .pilot import freeze

                    freeze()
                else:
                    review.freeze(a.file, a.version, a.provisional)
            if a.action == "validate":
                for x in core.read(a.file):
                    review.validate(x)
        elif a.command == "normalize":
            if a.action == "repair":
                from .repair import repair, impact

                asyncio.run(repair(a))
                impact()
                return 0
            if a.action == "run":
                asyncio.run(seeds.normalize(a))
            else:
                review.spot(core.S / a.run, a.action)
        elif a.command == "plan-operators":
            plan.plan(a)
        elif a.action == "review-sheet":
            flows.sheet(core.F / a.run)
        else:
            if a.action == "pipeline":
                plan.plan(a)
            asyncio.run(flows.generate(a))
            if a.action == "pipeline":
                for c in ("instruction", "environment"):
                    flows.build_flows(core.F / a.run / "flows.jsonl", c)
        return 0
    except review.jsonschema.ValidationError as e:
        raise ValueError(e.message) from e
    finally:
        os.chdir(cwd)
