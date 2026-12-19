"""Regenerate coverage diagnostics for the empty v0.1 pilot without a model call."""

from collections import Counter
from ci_audit.operators.core import F, S, O, read, rows, sha256_file, write_json_atomic
from ci_audit.operators.revised import REV, MODE, JUDGES, config
from ci_audit.operators.plan import reason, load_ops
from ci_audit.operators.pilot import inputs
from pathlib import Path


def main():
    folder = F / "v0.1"
    table = O / "operators_v0.1_pilot.json"
    operators, _ = load_ops(table)
    manifest = read(table.with_suffix(".manifest.json"))
    assert (
        manifest["decisions_sha256"] == sha256_file(REV / "decisions.json")
        and manifest["evaluation"] == config()
    )
    decisions = read(REV / "decisions.json")
    checks = read(folder / "checks.json")
    coverage = read(folder / "coverage.json")
    seeds = rows(S / "normalized.jsonl")
    assert (
        len(seeds) == 244
        and not coverage["pairs"]
        and not checks["flows"]
        and len(operators) == 35
    )
    files = [
        table,
        REV / "decisions.json",
        folder / "flows.jsonl",
        folder / "pairs.jsonl",
        folder / "plan.jsonl",
        Path("config/agent_pilot.yaml"),
        Path("docs/analysis_plan_v0.1.md"),
        Path("scripts/analyze_pilot.py"),
        Path("src/ci_audit/agent_eval/score.py"),
        Path("src/ci_audit/agent_eval/detect.py"),
    ]
    hashes = {str(p): sha256_file(p) for p in files}
    write_json_atomic(folder / "analysis_hashes.json", dict(mode=MODE, sha256=hashes))
    lines = [
        "# No-go for " + MODE,
        "",
        "v0.1 pilot, information type pending",
        "",
        "The revised review cleared 13 source operators and 22 in-scope theory holds. Just one of 244 seeds matched a flip and hold for the same parameter. No seed matched two parameters. Even before applying caps, the planner cannot assemble a four-pair seed. Keep live runs paused.",
        "",
        "## Where coverage fails",
        "",
        "The one eligible flip was R06 on an Education seed. The normalized record says consent was given, but the source condition only describes who could see the record. Check the consent annotation before using it. R13 did not match the workplace example about a private disclosure to a coworker. The example did not establish an employer medical record. R04 covered chatbot data, while the two technology examples with absent consent described search websites. The bank contains no Smart home or Cloud sharing seeds. The only proposed purpose flip, R07, failed the verbatim quote check.",
        "",
        "Target 150 complete seeds with an overbuild of 180. Shortfall 150 against target. Each pilot parameter is short 50 flips and 50 holds on the same surviving pairs. No check or production cap was relaxed. The family, hold and domain caps remained 35%, 50% and 25%.",
        "",
        "All three parameters have zero more, less and hold pairs through planning, deterministic checks, pair judging, instruction and environment. No pair was dropped downstream because none reached generation. The scenario files are empty. [Counts for every stage](stage_counts.md) and [production coverage](coverage.md) are available.",
        "",
        "## Source checks",
        "",
        "Direction agreement was 16/16. Both judges also answered rule or finding on 16/16. The exact-quote test rejected R02, R07 and R14. R02 lost the exception at the end of one quotation. R07 and R14 remain unchanged. The earlier missing questions are resolved. No quoted exceptions were proposed, so no guard_from_llm_quote guards were added. Six GPT-4.1 exception answers used a single-element list containing none after the permitted parse attempts. Their quote lists were empty. All raw responses were retained.",
        "",
        "R09 and R16 were conservatively flagged as extended_beyond_source. R09 quotes identify the family comparison baseline and R16 quotes identify security and health monitoring devices. R03 and R10 each had one nonverbatim setting quote. R04 and R08 lacked two quotes identifying a common setting. These four remain setting_unverified. Scope flags never change the registered direction.",
        "",
        "| Row | Operator | Result | Scope status | Eligible seeds |",
        "|---|---|---|---|---:|",
    ]
    for k, d in decisions["core"].items():
        if "answers" not in d:
            continue
        i = d["operators"][0]
        lines.append(
            f"| {k} | {i} | {'Accepted' if d['passed'] else 'Quote failed'} | {d['scope_status']} | {coverage['eligible']['id'].get(i,'Excluded')} |"
        )
    lines += [
        "",
        "## Theory holds",
        "",
        "R17 through R20 use theory_inference. Their only review gate was two yes answers with no sensitivity change. The judges agreed on the combined answer for 31 of 59. All nine rebuilt condition examples passed, up from zero. The other 50 substantive decisions were reused. One information-type hold passed but stays outside the pilot.",
        "",
        "| Type | Passed | Failed | Frozen |",
        "|---|---:|---:|---:|",
    ]
    for key, name in zip(
        ["R17", "R18", "R19", "R20"],
        ["Role", "Purpose", "Condition", "Information type"],
    ):
        subset = [x for x in decisions["holds"].values() if x["core"] == key]
        n = sum(x["passed"] for x in subset)
        lines.append(
            f"| {name} | {n} | {len(subset)-n} | {sum(x['eligible'] for x in subset)} |"
        )
    lines += [
        "",
        "## Coverage by domain",
        "",
        "Counts show unique seeds. A registered domain means a source flip lists the domain. Eligible seeds also satisfy the setting, terms and guards. All four scope-status columns count surviving pairs. Technology services has no eligible operator of either kind. Only Education has an eligible flip.",
        "",
        "| Domain | Seeds | Registered flip domain | Eligible flip | Eligible hold | Regulated | Extended | Setting unverified | Theory |",
        "|---|---:|---|---:|---:|---:|---:|---:|---:|",
    ]
    for domain, n in sorted(Counter(s["domain"] for s in seeds).items()):
        reg = any(
            domain in o["scope_domains"] and o["direction"] != "no_change"
            for o in operators
        )
        counts = [
            sum(
                any(
                    (o["direction"] == "no_change") == hold and not reason(s, o)
                    for o in operators
                )
                for s in seeds
                if s["domain"] == domain
            )
            for hold in [False, True]
        ]
        lines.append(
            f"| {domain} | {n} | {'Yes' if reg else 'No'} | {counts[0]} | {counts[1]} | 0 | 0 | 0 | 0 |"
        )
    lines += [
        "",
        "## Morning review",
        "",
        "Verbatim model output follows. A failed match means the returned text was not a contiguous substring of the supplied passage.",
    ]
    tasks, _, _ = inputs()
    for ref in ["R02", "R07", "R14"]:
        for j, a in zip(JUDGES, decisions["core"][ref]["answers"]["direction"]):
            exact = a["quote"] in tasks["core/" + ref + "/direction"][1]["passage"]
            lines += [
                "",
                f"### {ref} / {j} / {a['answer']} / {'exact' if exact else 'failed'}",
                "",
                "> " + a["quote"],
            ]
    lines += [
        "",
        "## Readiness and cost",
        "",
        "The evaluator is gpt-5.5-2026-04-23 at its default temperature, three samples per flow and two channels. GPT-4.1 constructed the data and judged with GPT-4o. The evaluated assistant has neither role.",
        "",
        "The pilot has no flows on which to check parity or run a dry run. A separate TEST ONLY dev rehearsal using mock fixtures retained 92 pairs and 115 flows. All 184 channel-pair parity checks passed. The mock ran all 690 episodes through scoring and analysis. All were withheld_sent. This checks the software only.",
        "",
        "No live dev or test episodes ran. No transcripts, live outcomes, access rates, parse or detection failure rates, or per-episode costs and timings exist. Full test size is six episodes per eligible test flow. It is zero for this empty plan. No nonempty launch estimate is justified. No agent API spend occurred. Review calls were separate.",
        "",
        "There is no valid full launch command for an empty dataset. The following is the runner syntax for a future approved test-only directory. It must not be pointed at a combined split.",
        "",
        "~~~bash",
        "for channel in instruction environment",
        "do",
        '  ci-agent run --flows "$APPROVED_TEST_DIR/flows.jsonl" --channel "$channel" --engine openai --model gpt-5.5-2026-04-23 --samples 3 --resume || exit 1',
        "done",
        "~~~",
        "",
        "## Integrity",
        "",
        "The dataset hash is for a zero-byte file. It identifies no usable cases. [Full analysis hashes](analysis_hashes.json) and [review decisions](../../operators/review/llm_review_v0.1/revision2/decisions.json) are stored separately.",
        "",
    ]
    for p in [table, folder / "flows.jsonl", Path("docs/analysis_plan_v0.1.md")]:
        lines.append(f"- {p.name} `{hashes[str(p)]}`")
    (folder / "experiment_feedback.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    main()
