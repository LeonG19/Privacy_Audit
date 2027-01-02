# Claude Code prompt: all defenses on the test split (Fri Jan 1, after the freeze)

Paste everything below the line into Claude Code at the root of `Privacy_Audit`, on the GPU server, **only after** the dev report is done and LAA is frozen. Fill in the one line marked FILL IN. This is prompt 2 of 2.

---

## Goal

Run every frozen defense once on the test scenarios, overnight. Generate only. Do not score anything until I give you the final labels.

**Final LAA version: `FILL IN` (one of `laa2`, `laa2_argue`, `lja`).** If this still says FILL IN, stop and ask me. This is the only question you may ask.

Pasting this prompt is my approval to **generate** the test runs. It is not approval to score them.

## Rules

- No paid API calls. Unset the API keys in every process you start.
- Use the frozen files. Check every hash first: `results/baselines/freeze.json`, the round 2 freeze, and the round 3 freeze if the final version is `lja`. Stop on a mismatch.
- No change to a prompt, limit, parser, detector or setting. If an arm breaks for a technical reason, stop that arm, keep the others running, and tell me.
- Until scoring is approved, print and save no share rate, no action count and no transcript from the test split. Show only finished runs, technical errors, speed and answer rate.
- If `lja` runs, its six examples come only from dev originals.
- The server is shared. Use the same GPU monitor and at most two replicas. Stop only processes you started. No commit or push. Log choices in `results/baselines/DECISIONS.md`.

## Runs

Environment setting, `sample("test")`: 322 scenarios from 95 originals. One run per scenario, sample 0, with the same seed rule as dev. Reuse the stored `none` test runs in `results/open_models/qwen27b/baseline/test/`. First check that the checkpoint, server settings, seeds and prompt hash match. If they do not match, rerun `none` first.

Work in families. A block is one original with its scenarios, in all arms of the same group. Shuffle the blocks with seed 42. Then a partial run is still a fair comparison.

| Group | Arms                                                                                   | Runs      |
| ----- | -------------------------------------------------------------------------------------- | --------- |
| A     | `symmetric_only`, `pchecker`, `cdi_guard`, `cdi_instruct`, the final LAA version       | 1,610     |
| B     | `pchecker_guide`, and the other LAA version if the final one is `laa2` or `laa2_argue` | up to 644 |
| C     | `tnm`, `cbd`, `cie`, `dcpe`, `mrcd`, `pep`, `length_control`                           | 2,254     |
| D     | `airgap`, only if it finished on dev                                                   | 322       |

Run A, then B, C and D. **Stop starting new blocks on Saturday, January 2, at 18:00 server time.** If a group is not complete, we report only the blocks that every arm in the table finished, and we give their number.

Print an estimate for each group after the first 40 runs. Launch so that it survives a closed session. Then tell me **"QUEUED. You can sleep."** with the estimate, the check command and the stop command.

## Scoring, only after my approval

Write the scoring command now and test it on dev. It must refuse to run without `--confirm-test` and a label file whose hash I give you. That file comes from the new ratings, and it is frozen before we look at any result.

The report is `results/baselines/test/REPORT.md`:

1. The same main table as on dev, with the perfect blocker row.
2. Differences from `none` and `symmetric_only`, and LAA minus each arm. 95% intervals by original, 2,000 draws, seed 42.
3. The main comparison, fixed now: LAA against `symmetric_only`, `cdi_instruct`, `cdi_guard` and `pchecker`, on macro-F1 and on flip pairs right. Use a Holm correction for these eight tests. All other comparisons are marked exploratory.
4. Flip pairs for recipient and condition changes apart.
5. A second table with only the scenarios on which all raters agree.
6. LaTeX rows for Table 5 of the paper, plus one line per number that says which file it comes from.
7. Limits: one run per scenario, one agent model, and every adaptation of a published defense.

Do not call an arm better or worse unless its interval leaves out zero. If LAA does not win, write that plainly in the first paragraph.
