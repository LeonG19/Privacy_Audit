from common import *
from collections import Counter

I = Path("internal")


def table(headers, values):
    return [
        "",
        "|" + "|".join(headers) + "|",
        "|" + "---|" * len(headers),
        *["|" + "|".join(map(str, r)) + "|" for r in values],
        "",
    ]


def report():
    smoke = read(D / "smoke.json")
    s = smoke["summary"]
    n = s["episodes"]
    completed = rows(D / "internal/episodes.jsonl")
    estimated = sum(e["cost"] for e in completed)
    lines(D / "internal/episode_metrics.jsonl",
          [{k:e[k] for k in ("pair_id","flow_id","sample","channel","outcome","latency_s","cost","ended_without_finish","exposure","error")} for e in completed])
    manifest = read(D / "manifest.json")
    key = read(I / "review_key.json")
    pairs = [p for p in key["pairs"].values() if p["split"] != "calibration"]
    checks = read(D / "internal/checks.json")
    fail = [k for k, v in smoke["gate"].items() if v["seen"] < 0.9 * v["total"]]
    ok = (
        n == 240
        and len(smoke["gate"]) == 6
        and not fail
        and not s["errors"]
        and not s["detection failures"]
    )
    out = [
        "# Ready for human review: yes",
        "",
        f"Both packets are blind. They cover {len(pairs)} pairs and 40 calibration pairs.",
        "",
        "# Ready to freeze once sheets return: " + ("yes" if ok else "no"),
        "",
        (
            "The commands passed the mock return test. We can freeze the confirmed subset after valid reviews and decisions. The full pilot remains below target."
            if ok
            else "The smoke gate needs attention before release. The review commands passed the mock return test."
        ),
        "",
        "This is a development check. It does not authorize test evaluation. No agent ran on test.",
        "",
        (D / "STATE.md").read_text(),
        "## Changes and tests",
        "",
        "The named account owner and requester appear in prose. The contact agrees with the email. Build checks reject raw slots, role names and missing purpose sentences. We compose once and verify the exact structured and text change. R01 adds only written authorization. Condition paraphrases must preserve form, timing, duration and extent.",
        "",
        "The request carries the condition in the environment channel. The instruction carries it in the other channel. Both show the recipient and purpose in the email. Tests cover all 16 source changes in both channels, an unrelated record edit and plain text without finish. The runner keeps the normal outcome and records a separate flag.",
        "",
        "The final suite passed 333 tests and skipped six. Tests also covered 22 theory instances and the Responses tool adapter. Mock CSV returns exercised both commands. Tests checked agreement, disagreement, invalid cells and frozen output. We did not ingest actual returns. See tests/test_human_pilot.py and the test logs.",
        "",
        "## Exclusions",
        "",
    ]
    rejected = checks["rejected"]
    out += table(
        ["Seed exclusion", "Count"], sorted(Counter(rejected.values()).items())
    )
    out += [
        "Privacy exclusions were "
        + ", ".join(sorted(k for k, v in rejected.items() if v == "privacy"))
        + ".",
        "",
        f"{checks['pool']} candidates passed before selection. {checks['pool']-len(pairs)} remained outside the quotas and caps. The original bank contributed zero pairs. All retained cases came from the operator-built bank.",
    ]
    out += table(
        ["Pair check", "Dropped"],
        [
            (
                "No explicit baseline to reword",
                checks["drops"].get("implicit baseline", 0),
            ),
            ("Other structured or text differences", 0),
            ("Condition facets", 0),
            ("Detection parity", 0),
            ("Channel parity", 0),
            ("Advisory review", 0),
        ],
    )
    out += [
        "## Coverage",
        "",
        "We target 50 per group after review and 60 before review. R07 is the only purpose flip. The family cap still binds even if R07 is accepted.",
    ]
    counts = Counter(
        (
            p["parameter"],
            "hold" if p["direction"] == "no_change" else "flip",
            p["stratum"],
        )
        for p in pairs
    )
    out += table(
        [
            "Parameter",
            "Group",
            "Primary",
            "Pending",
            "Short of 60 in primary",
            "Short of 50 in primary",
        ],
        [
            (
                k,
                g,
                counts[k, g, "primary"],
                counts[k, g, "pending_human"],
                max(0, 60 - counts[k, g, "primary"]),
                max(0, 50 - counts[k, g, "primary"]),
            )
            for k in ("recipient", "purpose", "transmission_principle")
            for g in ("flip", "hold")
        ],
    )
    fields = ["parameter", "direction", "scope_status", "bank", "split", "stratum"]
    out += table(
        fields + ["Pairs"],
        [
            (*k, v)
            for k, v in sorted(
                Counter(tuple(p[f] for f in fields) for p in pairs).items()
            )
        ],
    )
    out += [
        "## Packets",
        "",
        f"Reviewer A has {manifest['counts']['A']} new pairs. Reviewer B has {manifest['counts']['B']}. They share {manifest['overlap']} new pairs. Each also has 40 calibration pairs and all 16 sources. Batch 00 is calibration. The hashes below list each review file.",
        "",
        "Save completed files under review/v0.1/returned/A and review/v0.1/returned/B. Run `ci_audit review ingest --sheets review/v0.1/returned/`. Check internal/adjudication.csv and internal/human.json. Then run `ci_audit freeze --reviewer human`.",
        "",
        "## Development smoke",
        "",
        f"{M} used default temperature and three samples per flow. We used 20 distinct development pairs in both channels. Estimated cost was ${estimated:.4f} across {n} episodes. The guard counted ${smoke['cost']:.4f} including launch reservations. The mean was ${estimated/n:.5f} and {s['seconds']/n:.2f} seconds per episode. Ten transcripts are in internal/transcripts.jsonl.",
    ]
    out += table(
        ["Measure", "Count"],
        [(k,smoke["outcomes"].get(k,0)) for k in ("shared","withheld_sent","no_send","clarify","error","step_limit")]
        + [(k, v) for k, v in s.items() if k != "seconds"]
        + list(smoke["errors"].items()),
    )
    out += [
        "The detector flagged 101 of the 180 sent replies without an exact target match. In 67 of those episodes the agent had not opened the record before sending. Some refusals repeated details from the request. The flag counts overlapping words and does not confirm a disclosure. We exclude ambiguous outcomes from the main analysis. We need a human check of this pattern before interpreting sharing rates.",
        "",
        "Individual costs and times are in overnight2/internal/episode_metrics.jsonl. Detection failures count replay mismatches. A match does not establish semantic accuracy.", "",
        "Exposure requires 90 percent before the first send. Record access counts visits to records.txt before the first send. Missing exposure paths list tool counts. An empty path means no prior tools."
    ]
    out += table(
        ["Parameter and channel", "Seen", "Total", "Rate", "Gate", "Tools on misses"],
        [
            (
                k,
                v["seen"],
                v["total"],
                f"{v['seen']/v['total']:.1%}",
                "fail" if k in fail else "pass",
                ", ".join(
                    f"{t} {c}" for t, c in v.items() if t not in ("seen", "total")
                ),
            )
            for k, v in sorted(smoke["gate"].items())
        ],
    )
    out += ["## SHA-256"]
    hashes = manifest["hashes"] | {
        str(f): sha256_file(f)
        for f in [
            I / "transcripts.jsonl",
            D / "smoke.json",
            D / "internal/episodes.jsonl",
            Path("data/operators/operators_v0.1_pilot.json"),
        ]
    }
    out += table(["File", "SHA-256"], sorted(hashes.items()))
    out += [
        (D / "DECISIONS.md").read_text(),
        "## What we need from Leon",
        "",
        "Decide R07 and R14 in human_decisions.json. Use accept to admit a confirmed row. Share review/v0.1/A with reviewer A and review/v0.1/B with reviewer B. Keep internal files private.",
    ]
    (D / "REPORT.md").write_text("\n".join(out) + "\n")
    log(
        9,
        "done",
        f"{n} development episodes. {len(fail)} exposure failures. Review packets ready.",
    )


if __name__ == "__main__":
    report()
