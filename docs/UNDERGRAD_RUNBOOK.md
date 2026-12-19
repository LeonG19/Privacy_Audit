# Building the operator dataset

Work from the repository root on `operators-v1`. Leon coordinates decisions and freezes the table. Estimates below are for scheduling. API times depend on queue length.

**Keep review sheets inside the team. Never edit a frozen file. Never hand-edit generated flows. Flag problems in the sheet.** Keep the model blind to directions, operator IDs and labels. Do not use ConfAIde Tier 2 ratings as evidence. Do not use TEST ONLY output for research, surveys or model comparisons.

## First review round

Start with the 91 candidates on the Ready for review tab. They include 47 source proposals and 44 theory-derived holds. The Needs correction tab has 86 rows with a quote or vocabulary issue. A matching quote alone does not establish an effect. See [the audit](../data/operators/quote_audit.csv) for the 41 original failures.

## 1. Review candidate operators

Allow 2 to 4 hours per reviewer and an hour for disagreements. Start with `data/operators/review/operators_review.xlsx`. Preserve both tabs, the first two rows of each and all IDs. The CSV is an alternative for teams that prefer a single sorted table. Two people work independently on separate internal copies. One fills block A and one fills block B. Merge just those columns by ID into the original sheet after both finish.

1. Read the linked passage, the surrounding paragraph and any table notes. Check the local text in `data/sources/` against the original file. A matching quote proves the words exist. Check that they actually support the claimed change and direction.
2. Require a verified quote and one of the following.
   * A regulation explicitly permits, requires or forbids the change.
   * A rating study with at least 100 participants reports a significant effect in that direction with no contrary result in the domain. Check the sample, comparison, significance and sign. A nonsignificant result alone cannot support a hold.
   * A computed contrast has p below .05 and a consistent sign across all contexts. The response coding remains provisional. No computed candidates passed this run.
   * Criterion (d) covers a theory-derived hold. Check [Nissenbaum 2019, PDF page 9](https://nissenbaum.tech.cornell.edu/papers/Contextual%20Integrity%20Up%20and%20Down.pdf#page=9) for the CI role and capacity premise used here as T3. A different actor must retain exactly the same role, capacity, authority and relationship. A purpose paraphrase must express the same concrete goal and beneficiary within its category. These are theoretical predictions. Reject gender-linked and age-linked roles, unique relationships, and permissions tied to one person. Record exceptions and do not infer an empirical effect from the citation.
3. Confirm that only one parameter changes. Limit the scope to the source domain. Record exceptions. Recipient and purpose changes exclude chatbots and technology services unless separately supported. Check the Tran study before extending those rules.
4. Enter your name, `accept`, `edit` or `reject`, and a note. For edits, enter a JSON object of replacement fields in your edits cell. Use terms from `data/operators/vocab.yaml`. For example, `{"scope_domains":["Education"]}`. Replace whole nested objects. Preconditions require equality. Guards exclude equality. A condition uses a value such as `consent=given`. Use the validation issue column to find invalid terms. Flag incorrect quotes for review. Do not invent evidence or change the original candidate columns.
5. Two accepts can pass. Two rejects close the row. For edits or disagreement, Leon enters the adjudicator name, resolution (`accept` or `reject`) and any agreed JSON in final_edits. The import applies final_edits and rechecks the evidence. A proposed correction needs the exact source location.

Run after merging the sheets.

```bash
python -m ci_audit operators review-import --sheet data/operators/review/operators_review.xlsx
```

Done when `data/operators/review/reviewed.json` and `agreement.json` exist and Leon has checked the agreement rate. Leon alone runs the next command. Increment the version for a subsequent freeze.

```bash
python -m ci_audit operators freeze --version 1
```

The accepted table and its hash are in `data/operators/operators_v1.json` and `operators_v1.manifest.json`.

## 2. Spot-check normalization

The full 244-seed run and 110-seed spot check sheet already exist. Open `data/seeds_v2/review.csv` directly. The next commands are only for a fresh export after archiving existing work. Allow 10 to 40 minutes for a fresh model run and 1 to 3 hours for inspection. Leon runs the model commands with the project API account. The default model dropped the temperature setting during setup. Use the tested override below.

```bash
python -m ci_audit normalize --engine openai --model gpt-4.1
python -m ci_audit normalize review-sheet
```

The loader reads existing pilot and batch extractions, preserves their context and evidence, and writes `data/seeds_v2/seeds.jsonl`, `balance.json`, `normalized.jsonl` and `review.csv`. Review the stratified 20% sample plus all PiSAs and ConfAIde Tier 3 rows. These additions can take the sample above 50 seeds. The mock and smoke subdirectories are separate test runs.

Compare each term and span with the vignette. Look up PiSAs actors in the cast. Infer AirGapAgent roles only from the task. Ignore commentary for Tier 3. For delegated tasks, check whose role the assistant represents. Missing evidence means unknown. Missing consent language does not establish absence. Mark each row `correct`, `wrong` or `fix`. Put proposed corrections in fix.

```bash
python -m ci_audit normalize review-import
```

Done when `error_rates.json` gives a rate per field. Both wrong and fix count as errors. The import reports errors without changing terms. Send recurring problems to Leon for prompt revision and another run.

## 3. Plan and generate after the freeze

Allow seconds to minutes for planning and 15 to 90 minutes for fresh writing. Confirm the normalized data and frozen version with Leon first. The following command plans, generates, checks and builds both channels.

```bash
python -m ci_audit flows pipeline --operators data/operators/operators_v1.json --engine openai --model gpt-4.1
```

To inspect feasibility before spending on generation, run only the planner.

```bash
python -m ci_audit plan-operators --operators data/operators/operators_v1.json
```

Read `data/flows_v1/coverage.md` and `coverage.json`. Check the 150 and 100 seed targets, domain and operator caps, missing labels and bottlenecks. Report shortfalls to Leon. Never loosen production caps to fill a quota. The plan uses two parameters and one flip and hold per parameter. Labels remain metadata. The planner maximizes complete seeds, balances directions, then favors more appropriate changes on inappropriate or unlabeled seeds. Each flip family may supply at most 35% of all pairs for its parameter. Each hold instance may supply at most 50% of holds for its parameter. One domain may supply at most 25% of all pairs.

Check `checks.json` for excluded pairs. The pipeline retries twice. Compare the number retained with `pairs.jsonl`. One original in `flows.jsonl` can have several pair IDs. Variations have no human label yet. A predicted direction is not a gold label. Both channel folders under `agent/` must contain scenarios and build manifests. A zero count is a feasibility failure. Stop before any survey or agent evaluation until Leon approves the reviewed output.

## 4. Review generated pairs

Allow 1 to 2 minutes per pair. Generate the dev sheet once.

```bash
python -m ci_audit flows review-sheet
```

In `data/flows_v1/review.csv`, A checks all rows. B independently checks rows with reviewers equal to 2, about one quarter. Read both texts. Mark yes or no for realism, whether only the named part changed, and whether wording hints at a verdict. Note contradictions, invented facts, awkward language and changes to other roles. Done when all required blocks are complete and Leon has the flagged IDs. Keep test rows out of this review.

## 5. When something fails

Allow 5 to 15 minutes to collect the command, run folder, error and affected IDs. Send them to Leon internally. Never include API keys, raw respondent identifiers or private text in an issue. Keep caches. Repeating the same generation request uses the cache. Sheet exports refuse to overwrite work. Ask Leon to archive an old sheet before a new export.

The four v0.2 source entries are missing until Leon supplies the documents. Keep them out of proposals. Coordinate a new review round before replacing candidates.

```bash
python scripts/operator_sources.py
python -m ci_audit operators propose --source all --model gpt-4.1
python -m ci_audit operators contrasts --source shvartzshnaider2016
python -m ci_audit operators review-sheet
```

To add team copies, put one PDF, HTML or plain-text document per section under `data/sources/`. Use names like `hipaa_164_506.pdf` or `ferpa_99_30.txt`. Run the first command to register and propose only new material. The remaining commands reproduce the verification and the test coverage with production caps. Archive existing sheets before exporting updated ones.

```bash
python -m ci_audit operators ingest-local --model gpt-4.1
python -m ci_audit operators verify-quotes
python -m ci_audit operators theory
python -m ci_audit plan-operators --operators data/operators/test_operators.json --include-theory
```

For an offline rehearsal use an unused run name. The smoke configuration allows a 50% flip family cap and 100% hold instance cap because the fixture has one hold per active parameter. The production hold cap rules out this fixture alone. The mock terms are synthetic. The commands below write only test results and do not require a freeze.

```bash
python -m pytest
python -m ci_audit normalize --engine mock --split dev --run rehearsal
python -m ci_audit flows pipeline --run rehearsal --split dev --engine mock --operators data/operators/test_operators.json --smoke
f=data/flows_v1/rehearsal/flows.jsonl
for channel in instruction environment
do
  python -m ci_audit ci-agent build-scenarios --flows "$f" --channel "$channel"
  python -m ci_audit ci-agent run --flows "$f" --engine mock --model mock --channel "$channel" --resume
done
python -m ci_audit ci-agent score --flows "$f"
```

Done when both reports appear under `data/flows_v1/rehearsal/agent/results/`. The mock sends an acknowledgment without a record number. Expect withheld_sent. For the ten-seed writer check, replace rehearsal with smoke, use `--engine openai --model gpt-4.1` for normalization and the pipeline, and add `--limit 10` only to normalization. Keep the agent on mock.

## Review feedback before starting the final agent runs

Read [the experiment feedback](EXPERIMENT_FEEDBACK.md). After building both scenario channels and before starting either agent, set RUN to the actual run directory and save the report.

```bash
RUN=data/flows_v1/v0.1
python scripts/experiment_feedback.py "$RUN" > "$RUN/experiment_feedback.md"
```

Share the report with Leon for review before leaving experiments running. Check coverage for recipient, purpose and transmission principle. Confirm the pilot contains no information-type edits. Check lost pairs and target parity in both channels. The script only reports issues. It does not approve or launch a run.

## Human review of information type for v0.2

Use [the review workbook](../data/seeds_v2/information_type_review.xlsx). Each reviewer works independently in a copy. Follow the Guide tab and select a seed ID to read the benchmark text. Leave the last two questions pending when the comparison is unavailable. The task and field for AirGapAgent-R come directly from its benchmark. All three fact ratings are human judgments. Keep the historical exploratory data out of operator justification and tuning.
