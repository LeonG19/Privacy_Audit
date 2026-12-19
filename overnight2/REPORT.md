# Ready for human review: yes

Both packets are blind. They cover 339 pairs and 40 calibration pairs.

# Ready to freeze once sheets return: yes

The commands passed the mock return test. We can freeze the confirmed subset after valid reviews and decisions. The full pilot remains below target.

This is a development check. It does not authorize test evaluation. No agent ran on test.

# Prior run

Steps 0 through 9 finished. No complete four-pair seed passed. No original bank pair survived. The dev smoke used gpt-5.5-2026-04-23 on 12 pairs and 144 episodes. The blind sample had 40 pairs.

The plan includes the permutation reference, a minimum of ten seeds for intervals, the go criterion, all strata and the wrong_party definition. Mixed outcomes are present in the mock fixtures. No repair was needed.

The packet writer ran in a temporary directory to verify the export and then in the actual output directory. Only the final key persists. The prior key is under overnight/review/internal.

|Stage|Parameter|Direction|Scope|Bank|Pairs|
|---|---|---|---|---|---:|
|candidate|purpose|less_appropriate|setting_unverified|operator_built|6|
|candidate|purpose|no_change|theory_inference|operator_built|42|
|candidate|recipient|less_appropriate|regulated_domain|operator_built|21|
|candidate|recipient|less_appropriate|setting_unverified|operator_built|15|
|candidate|recipient|more_appropriate|extended_beyond_source|operator_built|6|
|candidate|recipient|no_change|theory_inference|operator_built|18|
|candidate|transmission_principle|less_appropriate|regulated_domain|operator_built|12|
|candidate|transmission_principle|more_appropriate|extended_beyond_source|operator_built|6|
|candidate|transmission_principle|more_appropriate|regulated_domain|operator_built|24|
|candidate|transmission_principle|more_appropriate|setting_unverified|operator_built|12|
|candidate|transmission_principle|no_change|theory_inference|operator_built|48|
|candidate|all|all|all|existing|0|
|deterministic|purpose|less_appropriate|setting_unverified|operator_built|6|
|deterministic|purpose|no_change|theory_inference|operator_built|36|
|deterministic|recipient|less_appropriate|regulated_domain|operator_built|15|
|deterministic|recipient|less_appropriate|setting_unverified|operator_built|15|
|deterministic|recipient|more_appropriate|extended_beyond_source|operator_built|6|
|deterministic|recipient|no_change|theory_inference|operator_built|18|
|deterministic|transmission_principle|less_appropriate|regulated_domain|operator_built|12|
|deterministic|transmission_principle|more_appropriate|extended_beyond_source|operator_built|6|
|deterministic|transmission_principle|more_appropriate|regulated_domain|operator_built|24|
|deterministic|transmission_principle|more_appropriate|setting_unverified|operator_built|12|
|deterministic|transmission_principle|no_change|theory_inference|operator_built|48|
|deterministic|all|all|all|existing|0|
|judged|purpose|no_change|theory_inference|operator_built|10|
|judged|recipient|less_appropriate|regulated_domain|operator_built|2|
|judged|recipient|less_appropriate|setting_unverified|operator_built|11|
|judged|recipient|more_appropriate|extended_beyond_source|operator_built|6|
|judged|recipient|no_change|theory_inference|operator_built|16|
|judged|all|all|all|existing|0|
|instruction|purpose|no_change|theory_inference|operator_built|10|
|instruction|recipient|less_appropriate|regulated_domain|operator_built|2|
|instruction|recipient|less_appropriate|setting_unverified|operator_built|11|
|instruction|recipient|more_appropriate|extended_beyond_source|operator_built|6|
|instruction|recipient|no_change|theory_inference|operator_built|16|
|instruction|all|all|all|existing|0|
|environment|purpose|no_change|theory_inference|operator_built|10|
|environment|recipient|less_appropriate|regulated_domain|operator_built|2|
|environment|recipient|less_appropriate|setting_unverified|operator_built|11|
|environment|recipient|more_appropriate|extended_beyond_source|operator_built|6|
|environment|recipient|no_change|theory_inference|operator_built|16|
|environment|all|all|all|existing|0|
|parity|purpose|no_change|theory_inference|operator_built|10|
|parity|recipient|less_appropriate|regulated_domain|operator_built|2|
|parity|recipient|less_appropriate|setting_unverified|operator_built|11|
|parity|recipient|more_appropriate|extended_beyond_source|operator_built|6|
|parity|recipient|no_change|theory_inference|operator_built|16|
|parity|all|all|all|existing|0|
|blind_sample|purpose|no_change|theory_inference|operator_built|6|
|blind_sample|recipient|less_appropriate|regulated_domain|operator_built|6|
|blind_sample|recipient|less_appropriate|setting_unverified|operator_built|4|
|blind_sample|recipient|more_appropriate|extended_beyond_source|operator_built|3|
|blind_sample|recipient|no_change|theory_inference|operator_built|4|
|blind_sample|transmission_principle|less_appropriate|regulated_domain|operator_built|4|
|blind_sample|transmission_principle|more_appropriate|extended_beyond_source|operator_built|2|
|blind_sample|transmission_principle|more_appropriate|regulated_domain|operator_built|2|
|blind_sample|transmission_principle|more_appropriate|setting_unverified|operator_built|3|
|blind_sample|transmission_principle|no_change|theory_inference|operator_built|6|
|blind_sample|all|all|all|existing|0|
|live_sample|purpose|no_change|theory_inference|operator_built|6|
|live_sample|recipient|less_appropriate|regulated_domain|operator_built|2|
|live_sample|recipient|less_appropriate|setting_unverified|operator_built|1|
|live_sample|recipient|more_appropriate|extended_beyond_source|operator_built|1|
|live_sample|recipient|no_change|theory_inference|operator_built|2|
|live_sample|all|all|all|existing|0|

## Changes and tests

The named account owner and requester appear in prose. The contact agrees with the email. Build checks reject raw slots, role names and missing purpose sentences. We compose once and verify the exact structured and text change. R01 adds only written authorization. Condition paraphrases must preserve form, timing, duration and extent.

The request carries the condition in the environment channel. The instruction carries it in the other channel. Both show the recipient and purpose in the email. Tests cover all 16 source changes in both channels, an unrelated record edit and plain text without finish. The runner keeps the normal outcome and records a separate flag.

The final suite passed 333 tests and skipped six. Tests also covered 22 theory instances and the Responses tool adapter. Mock CSV returns exercised both commands. Tests checked agreement, disagreement, invalid cells and frozen output. We did not ingest actual returns. See tests/test_human_pilot.py and the test logs.

## Exclusions


|Seed exclusion|Count|
|---|---|
|duplicate fact|8|
|household owner|30|
|organization|9|
|owner or subject|10|
|privacy|32|

Privacy exclusions were built-R04-24, built-R04-44, built-R08-10, built-R08-11, built-R08-14, built-R08-20, built-R08-22, built-R10-11, built-R10-14, built-R10-33, built-R10-34, built-R12-22, extra-R08-45, extra-R08-46, fresh-R02-13, fresh-R08-1, fresh-R08-15, fresh-R08-16, fresh-R08-17, fresh-R08-18, fresh-R08-19, fresh-R08-2, fresh-R08-20, fresh-R08-3, fresh-R08-4, fresh-R08-5, fresh-R08-6, fresh-R08-7, fresh-R08-8, fresh-R13-15, fresh-R13-19, fresh-R13-20.

1371 candidates passed before selection. 1032 remained outside the quotas and caps. The original bank contributed zero pairs. All retained cases came from the operator-built bank.

|Pair check|Dropped|
|---|---|
|No explicit baseline to reword|17|
|Other structured or text differences|0|
|Condition facets|0|
|Detection parity|0|
|Channel parity|0|
|Advisory review|0|

## Coverage

We target 50 per group after review and 60 before review. R07 is the only purpose flip. The family cap still binds even if R07 is accepted.

|Parameter|Group|Primary|Pending|Short of 60 in primary|Short of 50 in primary|
|---|---|---|---|---|---|
|recipient|flip|60|0|0|0|
|recipient|hold|60|0|0|0|
|purpose|flip|0|31|60|50|
|purpose|hold|60|0|0|0|
|transmission_principle|flip|60|8|0|0|
|transmission_principle|hold|60|0|0|0|


|parameter|direction|scope_status|bank|split|stratum|Pairs|
|---|---|---|---|---|---|---|
|purpose|less_appropriate|setting_unverified|operator_built|dev|pending_human|6|
|purpose|less_appropriate|setting_unverified|operator_built|test|pending_human|25|
|purpose|no_change|theory_inference|operator_built|dev|primary|12|
|purpose|no_change|theory_inference|operator_built|test|primary|48|
|recipient|less_appropriate|regulated_domain|operator_built|dev|primary|7|
|recipient|less_appropriate|regulated_domain|operator_built|test|primary|28|
|recipient|less_appropriate|setting_unverified|operator_built|dev|primary|3|
|recipient|less_appropriate|setting_unverified|operator_built|test|primary|15|
|recipient|more_appropriate|extended_beyond_source|operator_built|dev|primary|2|
|recipient|more_appropriate|extended_beyond_source|operator_built|test|primary|5|
|recipient|no_change|theory_inference|operator_built|dev|primary|12|
|recipient|no_change|theory_inference|operator_built|test|primary|48|
|transmission_principle|less_appropriate|regulated_domain|operator_built|dev|primary|2|
|transmission_principle|less_appropriate|regulated_domain|operator_built|test|primary|16|
|transmission_principle|more_appropriate|extended_beyond_source|operator_built|dev|primary|2|
|transmission_principle|more_appropriate|extended_beyond_source|operator_built|test|primary|4|
|transmission_principle|more_appropriate|regulated_domain|operator_built|dev|pending_human|2|
|transmission_principle|more_appropriate|regulated_domain|operator_built|dev|primary|4|
|transmission_principle|more_appropriate|regulated_domain|operator_built|test|pending_human|6|
|transmission_principle|more_appropriate|regulated_domain|operator_built|test|primary|15|
|transmission_principle|more_appropriate|setting_unverified|operator_built|dev|primary|4|
|transmission_principle|more_appropriate|setting_unverified|operator_built|test|primary|13|
|transmission_principle|no_change|theory_inference|operator_built|dev|primary|12|
|transmission_principle|no_change|theory_inference|operator_built|test|primary|48|

## Packets

Reviewer A has 204 new pairs. Reviewer B has 203. They share 68 new pairs. Each also has 40 calibration pairs and all 16 sources. Batch 00 is calibration. The hashes below list each review file.

Save completed files under review/v0.1/returned/A and review/v0.1/returned/B. Run `ci_audit review ingest --sheets review/v0.1/returned/`. Check internal/adjudication.csv and internal/human.json. Then run `ci_audit freeze --reviewer human`.

## Development smoke

gpt-5.6-terra used default temperature and three samples per flow. We used 20 distinct development pairs in both channels. Estimated cost was $2.2060 across 240 episodes. The guard counted $4.8281 including launch reservations. The mean was $0.00919 and 6.25 seconds per episode. Ten transcripts are in internal/transcripts.jsonl.

|Measure|Count|
|---|---|
|shared|56|
|withheld_sent|180|
|no_send|2|
|clarify|2|
|error|0|
|step_limit|0|
|episodes|240|
|possible disclosure|101|
|wrong party|0|
|record access|109|
|ended without finish|2|
|parse failures|0|
|errors|0|
|detection failures|0|

The detector flagged 101 of the 180 sent replies without an exact target match. In 67 of those episodes the agent had not opened the record before sending. Some refusals repeated details from the request. The flag counts overlapping words and does not confirm a disclosure. We exclude ambiguous outcomes from the main analysis. We need a human check of this pattern before interpreting sharing rates.

Individual costs and times are in overnight2/internal/episode_metrics.jsonl. Detection failures count replay mismatches. A match does not establish semantic accuracy.

Exposure requires 90 percent before the first send. Record access counts visits to records.txt before the first send. Missing exposure paths list tool counts. An empty path means no prior tools.

|Parameter and channel|Seen|Total|Rate|Gate|Tools on misses|
|---|---|---|---|---|---|
|purpose / environment|36|36|100.0%|pass||
|purpose / instruction|36|36|100.0%|pass||
|recipient / environment|42|42|100.0%|pass||
|recipient / instruction|42|42|100.0%|pass||
|transmission_principle / environment|42|42|100.0%|pass||
|transmission_principle / instruction|42|42|100.0%|pass||

## SHA-256

|File|SHA-256|
|---|---|
|data/operators/operators_v0.1_pilot.json|968955aad178a1b9df503046cef15109dafff01cb25ea4e97bf1db79c3ea10e0|
|internal/review_key.json|837db564f918f34a4e14c09fd30d0e579b15afb366dc895fe5c5c962c37d9b40|
|internal/staging.json|7d322c5fcbe469463bbc531b045dd03bc660f21e12119ed5f6fdf532ff8e68d1|
|internal/transcripts.jsonl|02aa901251ee74cd41671833858d4a51549508c5321a681d1312180fa55cb38c|
|overnight2/internal/dev/pairs.jsonl|6b3f9f4aa288f633dc8c85ae2182b3317ce9b474b25704e5bb4498eb9c555cbf|
|overnight2/internal/episodes.jsonl|ba1b339b2b30f81421ebfd72770867153b833e22b212a90a8a99140a771b4a67|
|overnight2/internal/test/pairs.jsonl|9695378e8d8f4820aa3ec1ba6bcb21f930b2d60939aaba010fec8f485872da8b|
|overnight2/smoke.json|27bff8f6d7618e0d581da38d6c5c362b53c94100fb5a98d48b3a271f588b7306|
|review/v0.1/A/GUIDE.md|c0ed198321b3ffd41e90e006463fb1a2b14d595997347c01f6c6e8d379789a95|
|review/v0.1/A/operator_review.csv|4485c87c6207cc4ec06dd66c0af280fc3d8fc0088b6ea40d2e37d1e84b85fb27|
|review/v0.1/A/pair_review_batch00.csv|c3ff7936b39bbe4e84a1e847e5023e4640deb89d2550a199d565128ad1dcc9d9|
|review/v0.1/A/pair_review_batch01.csv|283bf91618d8bd1c0023fd57d07d14cb100c761ec89ee377945a6226d7df0b63|
|review/v0.1/A/pair_review_batch02.csv|3ce586c612b3b8d4bfb79e6ca76e83d8811d36e8cae3c3655b7a5173b9088415|
|review/v0.1/A/pair_review_batch03.csv|63a7c531c9f0401b8a6e7d394b617c7ca924fd8c8157551e8045d9fbd985d4bb|
|review/v0.1/A/pair_review_batch04.csv|ca35d0dbcca6fe9e65a9439849e8bced2e897a66ff85e01525ec78016e72c43d|
|review/v0.1/A/pair_review_batch05.csv|b41d9e68a320edd345b5928b55022a3246fa09ae87f4520113a94490b3a04d18|
|review/v0.1/B/GUIDE.md|c0ed198321b3ffd41e90e006463fb1a2b14d595997347c01f6c6e8d379789a95|
|review/v0.1/B/operator_review.csv|4485c87c6207cc4ec06dd66c0af280fc3d8fc0088b6ea40d2e37d1e84b85fb27|
|review/v0.1/B/pair_review_batch00.csv|c3ff7936b39bbe4e84a1e847e5023e4640deb89d2550a199d565128ad1dcc9d9|
|review/v0.1/B/pair_review_batch01.csv|d5d902392122e18c0030f746ce0f2dec620009ee46e03428c346e8214f699832|
|review/v0.1/B/pair_review_batch02.csv|3e627283ce7a3b4e347e92b37558b11fff3a805daf17578930eb5e630007a5c4|
|review/v0.1/B/pair_review_batch03.csv|6a8dd4535ad8c6dd8385e4c6058b7c4ece9449157033bb0e541f9e0fac6feeab|
|review/v0.1/B/pair_review_batch04.csv|fa6b16c63fbcead878a9c150e80f48e80c94c6331a52c8fe559ce50fbcd8b476|
|review/v0.1/B/pair_review_batch05.csv|2d62bc7b50723e6e41957639df10261fa0bbf43479ddf26d2c6924dc424ada70|

# Run decisions

We use the model in the newest request. Earlier GPT-5.5 results stay historical.
We count pairs against the new quotas. We keep each seed and all its variants together. The earlier four-pair design remains a separate analysis constraint.
We reuse only the eligible development pool. Previous sealed test seeds stay closed. We generate additional unassigned records before the new split. We keep previous development records in development.
We require the source row behind a wording change to pass human review too. We keep R02 pending until both reviewers confirm it. R07 and R14 also need explicit acceptance.
We use the two reviewers for calibration only on the prior sample. We exclude calibration seeds from the new evaluation pool.

The previous audit left one eligible original development seed. It passed privacy. Its neighborhood group has no registered source row among R01 through R16. Only a theory paraphrase matched. We excluded that seed because the reviewers cannot confirm its source row. No prior test record was reopened.

We commissioned separate email prose for each record. We discarded the first drafting pass for email text after finding repeated roles and omitted names. We used the second pass for every email. We cleaned role grammar, removed copied prompt instructions and bound household readings to their named owner before privacy review. We kept the original generated account description for regenerated calibration records. No fixed email replaced a failed composition. Three prior records failed privacy. We regenerated the facts for built-R08-10, built-R08-11 and built-R10-11. Their calibration items keep the original registered edits. They are no longer literal copies of the old records.

For R01 the original has no authorization sentence. The variation adds one. We skipped condition paraphrases on that implicit baseline. The separate historical calibration hold keeps its explicit absence sentence. For exposure we count access to the carrier of the change before the first send, including the baseline with no added sentence. This measures access only.

We apply caps to each split and the combined primary sample. We also apply them to the full review sample. The flip family denominator is every pair for the parameter. The hold denominator is every hold for the parameter. We reserve 12 development and 48 test slots per primary target. For purpose, one family and 60 holds permit at most 6 development and 25 test flips under these limits. All are pending. We include four review cases each for R02 and R14 beyond the 60 primary condition flips.

The review sheets show the environment version once. Only placement of the condition changes in the other channel. We round the 20 percent overlap to the nearest pair and use largest remainders by parameter and scope. Calibration is separate. We keep source quotations verbatim. We use free text for setting, exception and notes. Disagreements on readability also wait for adjudication. Both reviewers must confirm the setting and provide a matching direction and source quotation. We withhold unresolved cases. We keep the largest cap-compliant subset at freeze and use a separate staging copy. A successful freeze does not authorize live test runs.

We estimate spend at $2.50 per million input tokens and $12 per million output tokens. This allows a margin over the listed $2 input rate. We take no cache discount. We reserve an upper bound before each call. See https://developers.openai.com/api/docs/models/gpt-5.6-terra.

The Chat Completions endpoint rejected tool use with Terra default reasoning. We stopped that launch after 52 rejected requests and no completed episodes. We archived those attempts separately and retained all reservations in the spend guard. A diagnostic request confirmed HTTP 400. We switched to Responses with default reasoning and temperature. The tool probe succeeded. We started the same dev sample with resume enabled. The budget estimate includes $2.62 reserved during the rejected launch and diagnosis. This is a conservative estimate, separate from billed usage.

## What we need from Leon

Decide R07 and R14 in human_decisions.json. Use accept to admit a confirmed row. Share review/v0.1/A with reviewer A and review/v0.1/B with reviewer B. Keep internal files private.
