"""Produce the blocked pilot report and independent review templates."""

from collections import Counter
from pathlib import Path
from openpyxl import Workbook
from openpyxl.styles import Font, PatternFill, Alignment
from openpyxl.utils import get_column_letter
import json, yaml
from ci_audit.operators.pilot import MODE, OUT, ROOT, aggregate
from ci_audit.operators.review import candidates
from ci_audit.operators.core import (
    F,
    S,
    PILOT,
    read,
    rows,
    sha256_file,
    write_json_atomic,
)
from ci_audit.operators.plan import select

folder = F / "v0.1"


def blind(path, headers, data):
    if path.exists():
        return
    w = Workbook()
    ws = w.active
    ws.title = "Independent review"
    ws.append(headers)
    for row in data:
        ws.append(row)
    for i, h in enumerate(headers, 1):
        ws.column_dimensions[get_column_letter(i)].width = (
            58 if h in ("Quote", "Exceptions", "Original", "Variation") else 27
        )
    for i, row in enumerate(ws.rows, 1):
        ws.row_dimensions[i].height = 42 if i == 1 else 128
        for c in row:
            if i == 1:
                c.font = Font(bold=True, color="FFFFFF")
            c.fill = PatternFill(
                "solid",
                fgColor=(
                    "194261"
                    if i == 1
                    else (
                        "FFF3DB"
                        if headers[c.column - 1][:2] in ("A ", "B ")
                        else "EFF6FA" if i % 2 else "FFFFFF"
                    )
                ),
            )
            c.alignment = Alignment(wrap_text=True, vertical="top")
    ws.auto_filter.ref = ws.dimensions
    ws.freeze_panes = "B2"
    w.save(path)


def main():
    if (folder / "plan.jsonl").exists():
        raise ValueError("Archived first review only. Use revised_feedback.py for the second protocol.")
    accepted = aggregate()
    if accepted:
        raise ValueError("Use the planner for accepted operators")
    folder.mkdir(parents=True, exist_ok=True)
    cfg = yaml.safe_load(Path("config/dataset_v1.yaml").read_text())
    seeds = rows(S / "normalized.jsonl")
    assert not select(seeds, {s["seed_id"]: [] for s in seeds}, cfg)
    data = read(OUT / "decisions.json")
    candidates_all = sorted(candidates().values(), key=lambda o: o["id"])
    blind(
        ROOT / "operators_review_blind.xlsx",
        [
            "ID",
            "Parameter",
            "From",
            "To",
            "Direction",
            "Source",
            "Location",
            "Quote",
            "Scope",
            "Exceptions",
            "Conditions",
            "Guards",
        ]
        + [r + " " + q for r in "AB" for q in ["name", "decision", "edits", "notes"]],
        [
            [
                o["id"],
                o["parameter"],
                o["change"]["from"],
                o["change"]["to"],
                o["direction"],
                o["source_id"],
                o["location"],
                o["quote"],
                ", ".join(o["scope_domains"]),
                " ".join(o["exceptions"]),
                json.dumps(o["preconditions"]),
                json.dumps(o["guards"]),
            ]
            for o in candidates_all
        ],
    )
    blind(
        folder / "pairs_review.xlsx",
        ["Pair ID", "Parameter", "Original", "Variation"]
        + [
            r + " " + q
            for r in "AB"
            for q in ["realistic?", "only named change?", "wording hints?", "notes"]
        ],
        [],
    )
    hashes = {
        p: sha256_file(Path(p))
        for p in [
            "docs/analysis_plan_v0.1.md",
            "src/ci_audit/agent_eval/score.py",
            "scripts/analyze_pilot.py",
            "src/ci_audit/agent_eval/detect.py",
            str(OUT / "decisions.json"),
        ]
    }
    write_json_atomic(folder / "analysis_hashes.json", dict(mode=MODE, sha256=hashes))
    write_json_atomic(
        folder / "coverage.json",
        dict(
            mode=MODE,
            scope=PILOT,
            config=cfg,
            seeds=len(seeds),
            planned=0,
            pairs=0,
            complete_seeds=0,
            reason="No reviewed operators passed",
            stages_run=["empty eligibility check"],
            operators_sha256=None,
            dataset_sha256=None,
        ),
    )
    lines = [
        "# No-go for " + MODE,
        PILOT,
        "No core row cleared every check. The freeze refused an empty table. No operators or datasets were frozen.",
        "## Judge agreement",
        "Agreement compares categorical answers when both judges responded. Hold agreement includes sensitivity. Failed checks overlap and include unanswered questions. Exact substring verification is separate from agreement.",
        "| Check | Agreement | Rate | Failed |",
        "|---|---:|---:|---:|",
    ]
    for q, c in data["counts"].items():
        lines.append(
            f"| {q} | {c['agree']}/{c['comparable']} | {c['agree']/c['comparable']:.1%} | {c['failed']}/{c['total']} |"
        )
    lines += [
        "",
        "The first credit outage exhausted all three attempts for both judges on all four R01 questions and the R02 direction and topic questions. Those answers remain missing. The detached session inherited an outdated key. The repository key worked after the restart. No substantive answer was retried.",
        "Both judges approved equivalence and stable sensitivity for 14 of 59 holds. These comprised six recipient, seven purpose, zero condition and one information-type instance. All parent rows failed. Information type remains excluded.",
        "GPT-4o flagged a missing exception on all 19 answered rows. Several proposed exceptions repeat recorded exclusions or restate the requested edit. R07 already excludes chatbots. R14 already excludes intelligence agencies. R03 repeats the proposed change. Treat these as judge flags requiring review. No exception was applied and no rejection was reversed. A future protocol could request a verbatim exception and an explanation of why the recorded exclusions fail to cover it.",
        "## Coverage and launch",
        "The production planner checked all 244 seeds with zero eligible operators. Target 150 complete seeds, overbuild 180. Caps remain 35% per flip family, 50% per hold instance and 25% per domain. No seed can supply two eligible parameters.",
        "| Parameter | More | Less | Holds | Flip shortfall | Hold shortfall |",
        "|---|---:|---:|---:|---:|---:|",
        "| Recipient | 0 | 0 | 0 | 50 | 50 |",
        "| Purpose | 0 | 0 | 0 | 50 | 50 |",
        "| Transmission principle | 0 | 0 | 0 | 50 | 50 |",
        "",
        "No plan could be populated. Deterministic checks, pair judging and both scenario builds have no inputs. No generated-pair parity result exists. No mock chain or live smoke test could run on pilot data. No dev or test episodes, transcripts, outcome rates, access rates, timing or agent cost estimates are available.",
        "The agent CLI requires a model. OPENAI_MODEL was unset and no GPT agent is pinned. GPT-4.1 is the construction model and a judge. GPT-4o is the second judge. Neither was assigned to act as the evaluated assistant.",
        "A full test would require eligible test flows × 2 channels × 3 samples × agent models. No launch command is valid with this gate closed. There are no operator or dataset hashes. See [analysis hashes](analysis_hashes.json) and [full decisions](../../operators/review/llm_review_v0.1/decisions.json). The pair review workbook is an empty template.",
        "## Proposed exceptions and failures",
        "The following are raw suggestions from the judges. They are unverified.",
        "| Row | Failed checks | GPT-4.1 | GPT-4o |",
        "|---|---|---|---|",
    ]
    for ref, row in data["core"].items():
        names = ", ".join(k for k, c in row["checks"].items() if not c["passed"])
        flags = [
            " / ".join(row["exception_proposed_by_llm"].get(j, []))
            .replace("|", "/")
            .replace("\n", " ")
            .replace("—", ", ")
            or ("No answer" if ref == "R01" else "None")
            for j in data["judges"]
        ]
        lines.append(f"| {ref} | {names} | {flags[0]} | {flags[1]} |")
    (folder / "experiment_feedback.md").write_text(chr(10).join(lines) + chr(10))


if __name__ == "__main__":
    main()
