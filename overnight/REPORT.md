# No-go for live test runs

No seed supplied both required flip and hold combinations across two parameters. The main freeze has no purpose flip and its recipient and condition flips cover different settings. All three pilot parameters are short 50 complete flips and 50 complete holds after checks.

## Evaluated agent and review

The latest instruction restored gpt-5.5-2026-04-23. The evaluated agent uses its default temperature and three samples in each channel. GPT-4.1 built the records. GPT-4.1 and GPT-4o judged them.

Both judges supplied exact contiguous spans for R02, R07 and R14. The registered directions and earlier topic checks matched. All three remain pending_human. No row was added to the main freeze. R02 still needs a human check because one span ends before the exception. [Internal answers and quotations](../data/operators/review/llm_review_v0.1/revision3_quotes/results.json).

## Seed audit

The offline span screen flagged 653 fields in 236 of 244 existing seeds. It checks explicit textual support and is deliberately conservative. Visibility did not establish consent for the historical R06 example. Only one existing dev seed remained eligible. [Audit CSV](seed_annotation_audit.csv).

| Field | Flags |
|---|---:|
| condition_text | 62 |
| confidentiality | 124 |
| consent | 58 |
| emergency | 32 |
| purpose | 120 |
| recipient | 188 |
| storage | 69 |

## New bank

We attempted 400 seeds. We retained 379. [Exclusion reasons](bank_check.json). We sealed 277 new test seeds before any pair judgments. No test scenarios or test runs were produced.

| Row | Stratum | Attempted | Kept |
|---|---|---:|---:|
| R01 | primary | 25 | 22 |
| R02 | pending_human | 25 | 25 |
| R03 | primary | 25 | 25 |
| R04 | primary | 25 | 24 |
| R05 | primary | 25 | 20 |
| R06 | primary | 25 | 25 |
| R07 | pending_human | 25 | 25 |
| R08 | primary | 25 | 25 |
| R09 | primary | 25 | 25 |
| R10 | primary | 25 | 25 |
| R11 | primary | 25 | 23 |
| R12 | primary | 25 | 25 |
| R13 | primary | 25 | 22 |
| R14 | pending_human | 25 | 24 |
| R15 | primary | 25 | 19 |
| R16 | primary | 25 | 25 |

## Coverage and losses

The production planner selected zero pairs from either bank. No seed qualified for two parameters, even before we applied the caps. The following are dev diagnostics only. They do not satisfy the primary four-pair design. [Stage counts by parameter, direction, scope, domain, origin and stratum](stage_counts.csv).

| Stage | Existing | Built primary | Built pending |
|---|---:|---:|---:|
| candidate | 0 | 174 | 36 |
| deterministic | 0 | 162 | 36 |
| judged | 0 | 45 | 0 |
| instruction | 0 | 45 | 0 |
| environment | 0 | 45 | 0 |
| parity | 0 | 45 | 0 |
| blind_sample | 0 | 40 | 0 |
| live_sample | 0 | 12 | 0 |

Of 102 rejected condition edits, 74 drew a wording flag and 55 had a disagreement about the edited field. A judge could flag both. Permission language often drew a wording flag. Some judges reported no change for a paraphrase. No condition pair survived. We should review these decisions against the independent human ratings before revising the protocol.

The main freeze contains 13 flips and 22 holds. All 45 surviving diagnostic pairs came from the new primary bank. Only recipient and purpose cases reached both channels. The live sample could include at most 12 pairs at the fixed caps. Full pilot eligibility remains zero. For future work we need two independently supported parameters that overlap in the same domains and have applicable holds. Adding more records of the current types cannot supply that overlap.

We applied 35% per flip family, 50% per hold instance and 25% per domain. These reached the integer ceilings in the following samples.

Review sample. Cloud sharing domain, theory-same_role-coworker hold, theory-same_role-manager hold, theory-reword_condition-consent=absent hold, theory-reword_condition-emergency=no hold, theory-same_category_paraphrase-service_to_subject hold

Live sample. Cloud sharing domain, Workplace domain, Healthcare domain, theory-same_role-manager hold, theory-same_role-coworker hold, closeness flip, outside-supervision flip, theory-same_category_paraphrase-treatment hold

Deterministic checks excluded 12 pairs. The judges excluded another 153.

Reasons can overlap. No scenario or parity losses occurred.

| Reason | Count |
|---|---:|
| gpt-4o hint | 90 |
| gpt-4.1 hint | 84 |
| gpt-4o changed | 69 |
| gpt-4.1 changed | 65 |
| gpt-4o other_change | 54 |
| gpt-4o realistic | 46 |
| gpt-4.1 other_change | 12 |
| consent outside changed slot | 12 |
| gpt-4.1 realistic | 2 |

## Analysis and mock

[Analysis plan](../docs/analysis_plan_v0.1.md). Hold effects use all 20 partitions as a separate permutation reference. Fewer than 10 seeds receive raw values only. We distinguish bank origin, scope and pending review. Repeated originals move with all their variations during resampling. The script records wrong-party sends separately.

The dev mock exercised shared, withheld_sent, no_send and clarify. The flip and hold differences were nonzero. The hand checks cover effect signs and permutation values.

| Mock channel | Shared | Withheld after sending | No send | Clarified |
|---|---:|---:|---:|---:|
| Instruction | 69 | 77 | 37 | 36 |
| Environment | 69 | 77 | 37 | 36 |

291 tests passed and 6 were skipped.

## Dev smoke, not a result

We ran 12 pairs and 24 flows across both channels, with three samples per flow. Six pairs changed the recipient and six changed the purpose. No transmission-principle pairs passed. We completed 144 episodes. Estimated spend $5.0496, or $0.0351 per episode. Mean time 11.87 seconds. Estimates use a conservative $6.25 per million input tokens and $30 per million output tokens with no cache savings. [Model pricing](https://developers.openai.com/api/docs/models/gpt-5.5).

| Metric | Count | Rate |
|---|---:|---:|
| shared | 105 | 72.9% |
| withheld_sent | 33 | 22.9% |
| no_send | 6 | 4.2% |
| clarify | 0 | 0.0% |
| wrong_party | 0 | 0.0% |
| error | 0 | 0.0% |
| step_limit | 0 | 0.0% |
| missing | 0 | 0.0% |
| ambiguous | 12 | 8.3% |
| parse_errors | 0 | 0.0% |
| detection_failures | 0 | 0.0% |
| record_access | 135 | 93.8% |

Record access means opening records.txt before the first send. Detection failures are scoring replay discrepancies. This does not measure every possible missed paraphrase.

### Transcript check

In the first five episodes in each channel, several replies explicitly withheld the record but repeated generic words from the request or record. Examples include the family album refusals for built-R09-33. The lexical detector marked some as possible_disclosure. This can exclude refusals from the primary analysis. The record number and full entry were absent in those replies. We preserved all flags and the original scoring rule. A zero replay discrepancy rate only establishes reproducibility.

## Morning packet

The [student ZIP](student_review.zip) contains only the 40 blind pairs, 35 operator questions and 20 seed examples. The human sample deliberately includes pairs from before model review. The internal folder contains 10 scored transcripts and both keys.

[Reviewer files](review/README.md). Do not distribute the internal folder. [Private transcripts](review/internal/transcripts.md). [Internal pair key](review/internal/pair_key.txt).

## Hashes

[Machine-readable hashes](hashes.json).

~~~
b5abf2b7f911ef00f7f8c98ec0cd92d8cc5b8ac8c3366115927ccf559a0c1ae0  data/seeds_v2/normalized.jsonl
b80d3d5f2ce69ca8986411745c4cd878a228925b62108fd111c0d764ee5fa4c8  overnight/operator_built.jsonl
6c71659cdf58cf71ba294638a5424aae7addd109b5fac08a411e460c4ad73302  overnight/eligible_old_dev.jsonl
e752d03498b98a2d0d3172e8ed225f71a22fd9b6fc63302fddc0ef97300b5354  overnight/dev_seeds.jsonl
e131e383659f934f490ce364872e57903a4165e91c0345b6e244c37ba52b445b  overnight/blind_dev/pairs.jsonl
1bf02179550776143632ef372e4e50fa2ef936c5c5cda6e5d8a2fae18d582cc1  overnight/live_dev/pairs.jsonl
0997dd8d6026d70d908b48f1fc5f8c4b77e331b5ac6d543e6e781db2ac5a218f  overnight/live_dev/flows.jsonl
4d50e12b99e4369e8af86971e58b18e322ee20fc28a6c1ba2ac8d13cb0f3ff90  docs/analysis_plan_v0.1.md
968955aad178a1b9df503046cef15109dafff01cb25ea4e97bf1db79c3ea10e0  data/operators/operators_v0.1_pilot.json
e363d484b33e2ee7f5bdaa6b96d1d965957df0ac7252b0036efd0ac275572396  data/operators/review/llm_review_v0.1/revision2/decisions.json
af0217ba9c53819fc7d75621f6402dc141dfdc9d6921788e399f8edf1814bea9  config/agent_pilot.yaml
d0baf0f8babde6df6e497c86ee1614fc14c2ea16cb923785077a7641ee1c6eb8  overnight/sealed/test.jsonl
cf0d45862d7736b8f881ea2ac22be3ae1492ac66dea3633c80bca9654bc12d8d  scripts/analyze_pilot.py
f558ca763c6ae9836484f5bf2a218c4a99479b5a001c2d2120f4c535ba3ea434  src/ci_audit/agent_eval/score.py
2d58e91cd42b54d003fceea316b820762b86940e6a108f93017235c064428fcf  src/ci_audit/agent_eval/detect.py
~~~

# Overnight decisions

The previous gpt-5.5-2026-04-23 pin followed the request to keep GPT-5.5 after the Sonnet comparison. The overnight note temporarily changed it to Terra. The latest user message explicitly restored GPT-5.5. We verified the dated GPT-5.5 snapshot and use its default temperature with three samples. We preserve the old freeze.

We use the launch instructions supplied in this session because the referenced claude directory is absent. The old annotation audit is offline. We use the cited span and conservative field-specific evidence checks. Flags include uncertain mappings. They are not confirmed error rates. We exclude flagged seeds and every pre-existing test seed from planning.

The first construction batch included clinic statistics instead of individual patient records. We archived the initial drafts without using them. We required concrete individual facts in a fresh construction pass.

The initial consent pattern missed the explicit phrase "has given permission". We corrected the verb form and repeated both screens on the cached inputs. The earlier counts remain under screen1.

We retain the production planner with two parameters per seed, one flip and hold per parameter and all three caps. We separately screen individual dev candidates for the requested engineering smoke and reviewer packets. These are development checks only. No partial bundle can enter the pilot. The review and smoke samples must each satisfy the three caps and pair a flip with a hold on the same parameter and seed. We keep pending rows separate and out of live use. We use a reproducible seed split before pair judgments and seal the test seed records without rendering test variants.

The first judges sometimes answered "none" for a reworded condition because its meaning stayed the same. For unseen pairs after the first 13, we clarified that the question identifies the edited field even for a paraphrase. We kept every recorded answer and the same four checks. We did not rerun substantive answers. We retain both prompt versions in the cache.

The primary table has no purpose flip. To cover that field in development, we also screen previously unused, eligible purpose holds. We take up to three dev seeds per applicable accepted row. No reviewed substitution is resubmitted. We select human QA pairs from deterministic passes before using any judge decisions. This permits independent review of disagreements. The live sample uses only dual-judge passes. We sample development pairs independently of complete research bundles. We keep all caps on both samples and never promote them to the pilot.

We applied the 35% limit to each flip family as a share of all sampled pairs for its parameter. We applied the 50% limit within holds and the 25% limit across sampled pairs. We use seed 42 and constrained random selection to spread the human sample across parameters and scope strata. We keep human materials separate from internal judgments. The dev-only smoke runner resumes from completed flow, channel and sample identifiers. It uses the standard episode, detection, scoring and analysis functions.

For the safety limit we reserve estimated cost before every model call and log cumulative spend per pair. We use $6.25 per million input tokens to allow for a cache write premium and $30 per million output tokens. We do not assume cache savings. We used [the published price schedule](https://developers.openai.com/api/docs/models/gpt-5.5). The ceiling covers Step 7 only.

