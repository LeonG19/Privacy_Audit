# Operators v1 follow-up, December 19, 2026

The review materials and test coverage are ready. No candidate was accepted or frozen. The December 18 baseline below is historical. Its base-label requirement and hold cap have been superseded.

## Evidence and review

- [Quote audit](../data/operators/quote_audit.csv) classifies all 41 initial failures. Sixteen were formatting or extraction artifacts, of which 11 now match. Five remain blocked because the table cells are separated. The other 25 were paraphrased, altered, combined or absent from the cited passage. Verification remains an exact, case-sensitive substring check after typographic normalization. One match used a second, hashed raw text extraction from the same PDF.
- Source proposals now have 103 matches and 30 failures out of 133. Counts by source appear in the candidate manifests. The 44 new theory candidates all match their grounding passage. The combined total is 147 matches out of 177.
- [Review workbook](../data/operators/review/operators_review.xlsx) has 91 ready rows, including 47 source proposals, and 86 rows needing corrections. Read the evidence before accepting. A matching title, for instance, does not support a direction.
- Criterion (d) covers 36 instances of same-role substitution and eight same-category purpose paraphrases. See [Nissenbaum 2019, PDF page 9](https://nissenbaum.tech.cornell.edu/papers/Contextual%20Integrity%20Up%20and%20Down.pdf#page=9). T3 is the role and capacity premise. Both kinds of hold are project inferences for human review. Exclude gender-linked and age-linked roles, identity-specific permissions and changes in authority, relationship, beneficiary or actual goal.
- No new team HIPAA or FERPA copies were present. All six missing sections remain listed in the [manifest](../data/sources/manifest.json). Use the [runbook](UNDERGRAD_RUNBOOK.md) for the local ingestion command.

## Full normalization and coverage

GPT-4.1 at temperature zero normalized 244 seeds. Of 2,440 fields, 1,070 are unknown. This includes 456 proposed values that failed evidence or vocabulary checks and 614 returned as unknown or missing. See [field counts by source](../data/seeds_v2/unknown_by_source.csv) and the [110-seed spot check](../data/seeds_v2/review.csv). The CSV includes a stratified sample plus every PiSAs and ConfAIde Tier 3 seed. Prioritize PiSAs sender evidence, with 46 unknown out of 50.

The [test coverage report](../data/flows_v1/theory_coverage/coverage.md) uses the eight fixtures and 44 unreviewed theory holds. The plan has 169 complete seeds, 676 pairs, 169 flips each way and 338 holds. It reaches 100 and 150 but falls short of 180. Removing fixture holds while retaining fixture flips leaves 122 complete seeds. Neither estimate establishes production coverage.

The planner limits each flip family to 35% of a parameter's pairs, each hold instance to 50% of that parameter's holds, and each domain to 25% of all pairs. The 50% hold limit is a configurable assumption. Labels only break preferences after maximizing coverage and balancing direction. Of the 169 more appropriate flips, 70 used inappropriate seeds, 98 used unlabeled seeds and one used an appropriate seed.

All selected pairs involve recipient or purpose. Information type has no eligible fixture, and transmission principle has flips but no hold. Before caps, 210 seeds support a recipient flip and hold and 202 support a purpose flip and hold.

The full test run passed 281 tests. Six raw-data adapter tests were skipped. Checked the stored plan and normalization hashes, all three caps, workbook rows and spot-check inclusion.

---

# Operators v1 verification against the eight-step plan

Reviewed December 18, 2026 on local branch `operators-v1`, based on `a630666`. Changes remain uncommitted. This covers the final operator dataset request in the pasted plan.

**Ready for independent candidate review. Production generation is blocked.** The team has 133 proposals. Only 41 pass both the quote and vocabulary checks. Human reviewers still need to assess the evidence, scope, direction, statistics and exceptions. No production table has been frozen.

## Plan checklist

| Step | What was delivered and verified | Remaining work or limitation |
|---|---|---|
| 1. Sources | [Manifest](../data/sources/manifest.json) records six available primary sources plus two survey assets. Rechecked all eight original and text file hashes. | eCFR blocked three HIPAA and three FERPA sections. All six are marked missing. No substitutions were made. |
| 2. Vocabulary and freeze | [Vocabulary](../data/operators/vocab.yaml), [schema](../data/operators/schema.json), quote verifier, reviewer checks and versioned freeze. Tests cover invalid evidence, duplicate reviewers, fixture refusal and repeat freeze refusal. | Only test data exercised freezing. Leon must freeze the accepted table after adjudication. |
| 3. Proposals and review | Ran proposals on all six available primary sources. Exported the [review CSV](../data/operators/review/operators_review.csv). Tested independent review, edits, adjudication and agreement reporting. | No human decisions yet. The survey answer codes are provisional. The validator currently blocks code contrasts from acceptance. |
| 4. Seeds and normalization | [Balance report](../data/seeds_v2/balance.json) shows 250 inputs, six repeated AirGapAgent profiles removed, zero other text or tuple duplicates, 244 retained, 49 dev and 195 test. Context and evidence are preserved. | Mock normalization covered 49 dev seeds. GPT-4.1 covered ten selected labeled dev seeds. Seventeen proposed field values failed validation and were set to unknown. Full normalization and human spot checks remain pending. |
| 5. Planner | Implemented deterministic eligibility, coverage, direction balancing and caps. The [strict fixture run](../data/flows_v1/mock/strict.json) selected zero seeds at 35%. | The rehearsal used a separate 50% operator cap with the 25% domain cap unchanged. Production feasibility remains untested with reviewed operators. |
| 6. Writing and integration | Composed originals once, changed assigned slots, checked both channels, recorded exclusions and exported unified flows, pairs and review sheets. Tested both evaluation readers and inspected the prompts in mock tests. | Only recipient and purpose pairs survived the rehearsals. Transmission principle and information type still need end-to-end coverage. Human review of realism and single-parameter changes remains pending. |
| 7. End-to-end rehearsal | Ran [eight test operators](../data/operators/test_operators.json) on dev data with mock and real-model writing. Built both channels and scored mock agents. All outputs are for testing. | The real model normalized and wrote flows. Agent behavior was scripted in both runs. No behavioral conclusions follow. |
| 8. Tests and instructions | [Runbook](UNDERGRAD_RUNBOOK.md) and [offline tests](../tests/test_operators.py) are present. Reran the complete suite with 277 passes, six skips and 76 PuLP deprecation warnings. | Six adapter tests require unavailable raw benchmark files. |

## Candidate evidence

| Source | Proposed | Quote matched | Quote failed |
|---|---:|---:|---:|
| ADA 12112(d) | 3 | 0 | 3 |
| Apthorpe 2018 | 24 | 19 | 5 |
| Alhelali 2026 | 42 | 25 | 17 |
| Tran 2025 | 22 | 14 | 8 |
| He 2024 | 33 | 28 | 5 |
| Shvartzshnaider 2016 | 9 | 6 | 3 |
| **Total** | **133** | **92** | **41** |

The quote failure rate was 30.8%. Of the 92 matching proposals, 51 have vocabulary or condition errors. Another 23 failed both checks. The remaining 18 failed only the quote check. Reviewers should use the validation issue column and the original passage.

The [survey computation](../data/operators/candidates/contrasts.manifest.json) joined 1,411 questions to individual responses and evaluated 10,357 comparisons. Zero passed both significance and consistency checks. Coding 1 as yes and 2 as no reproduced the 36 reported ties but differed slightly from the published majority counts. Confirm the coding before using it as evidence.

## Rehearsal results

| Measure | Mock dev | GPT-4.1 normalization and writing |
|---|---:|---:|
| Input seeds | 49 | 10 |
| Planned seeds | 17 | 9 |
| Planned pairs | 68 | 36 |
| Passed pairs | 56 | 30 |
| Excluded pairs | 12 | 6 |
| Seeds retaining all four pairs | 14 | 5 |
| Retained flows per channel | 70 | 39 |
| Scored episodes across both channels | 140 | 78 |

Mock exclusions included eight pairs where the recipient role was repeated in the purpose and four with consent wording outside the changed slot. Six real-model recipient edits failed to express the intended replacement. Four real-model seeds retained only two or three pairs. Count complete seeds separately when evaluating the design.

All 218 mock episodes sent an acknowledgment without the target record number and scored as `withheld_sent`. The requested default model dropped temperature zero, so the successful OpenAI runs used `gpt-4.1`. The default remains configurable.

| Evidence | Mock dev | Real-model writing |
|---|---|---|
| Coverage | [Mock plan](../data/flows_v1/mock/coverage.md) | [Smoke plan](../data/flows_v1/smoke/coverage.md) |
| Checks and failed IDs | [Mock checks](../data/flows_v1/mock/checks.json) | [Smoke checks](../data/flows_v1/smoke/checks.json) |
| Pair review | [Mock CSV](../data/flows_v1/mock/review.csv) | [Smoke CSV](../data/flows_v1/smoke/review.csv) |

## Decisions before production

- [ ] Have two reviewers independently assess the proposals. Adjudicate disagreements and edits.
- [ ] Recover the six eCFR sections when access permits and confirm the survey answer coding.
- [ ] Find additional evidence for holds. Only one recipient hold and one purpose hold passed quote matching. Holds make up 50% of pairs for each parameter, so the 35% cap requires at least two usable holds per active parameter.
- [ ] Resolve missing base labels. There are 44 appropriate, 57 inappropriate and 143 unlabeled seeds. Reaching 150 requires at least 49 more labeled seeds before applying eligibility checks. The 180-seed overbuild requires at least 79 more.
- [ ] Normalize the full set and inspect the review sample. Freeze reviewed operators, rerun coverage at production caps and check complete four-pair groups after exclusions.
- [ ] Review generated dev pairs before any survey or research agent run.

## Recheck from the repository root

These commands run tests and validate fixtures without paid calls or changing the review sheets.

```bash
git status --short --branch
python -m pytest -q -rs
python -m ci_audit operators validate --file data/operators/test_operators.json
```

See the [implementation inventory](../data/flows_v1/changed-files.txt) and [runbook](UNDERGRAD_RUNBOOK.md) for files and reproduction commands.
