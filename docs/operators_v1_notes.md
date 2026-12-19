# Operator study notes, December 19

## Evidence

Of the original 41 failures, 16 were extraction artifacts. Eleven now match and five remain blocked by split table cells. The other 25 were paraphrased or absent. Quote verification requires an exact substring after typographic normalization. No fuzzy matching is used. The ADA audit still has one failure. Its opening letter differs in case.

None of 10,357 Shvartzshnaider comparisons passed both the significance and sign-consistency checks. The proposed answer coding of 1 for yes and 2 for no remains unconfirmed.

GPT-5.6-terra did not allow temperature zero. All model-assisted construction in this round used GPT-4.1 at temperature zero. The model extracted passages, mapped terms and wrote text. Code selected contrasts and assigned directions from the review brief. All unreviewed results are TEST ONLY.

The [manifest](../data/sources/manifest.json) records the six GovInfo sections and Cornell LII statute. The extractor reads each PDF column separately and cuts at the next section heading. The ADA text contains only subsections (a) through (d). The seven proposal runs yielded nine new regulatory candidates. FERPA 99.3 supplies definitions. The ADA recipient contrast keeps the disclosed restriction fixed because adding a diagnosis at the same time would alter two parameters.

The [information-type gaps](../data/operators/review/information_type_gaps.csv) list nine quote-matched proposals with vocabulary issues. Some also require substantive review. No direction changed. The three HIPAA sections do not establish a general contrast between health and non-health items. No such flip was inferred.

The 59 theory holds are project inferences grounded in Nissenbaum's CI thesis T3, PDF page 9. Human validation is required and remains pending. The four review rows cover 36 role substitutions, eight purpose paraphrases, nine condition states and six information categories. Preserve the original relationship and capacity, actual goal, condition states, category and sensitivity as applicable. Exclude gender-linked and age-linked changes. The instances tab gives the individual terms. An item in the same broad category can still have different sensitivity.

## Normalization

The rerun requested 456 previously rejected fields on 217 seeds. It preserved the other cells. The vignette already included the PiSAs cast. The repair checked the focal actor against that cast and did not assume every executor was the sender. PiSAs unknown senders fell from 46 to 26 of 50. Explicit aliases cover engineering manager and meeting manager as manager, and background screening employer as employer. Other unresolved terms are in [missing terms](../data/seeds_v2/missing_terms.csv).

| Source | Before | After |
|---|---:|---:|
| AirGapAgent-R | 205 | 205 |
| ConfAIde Tier 2 | 108 | 104 |
| ConfAIde Tier 3 | 101 | 96 |
| MPCI-Bench | 223 | 208 |
| PiSAs | 220 | 163 |
| PrivacyLens | 213 | 208 |
| Total unknown of 2,440 | 1,070 | 984 |

An unknown blocked an explicit precondition in 29 cells before and 16 after. Counting operator starting terms as well, 759 cells before and 717 after affected at least one candidate. These counts overlap. They measure potentially blocked checks within scope where known terms do not already rule out a match. They do not count lost pairs. See [field counts](../data/seeds_v2/unknown_impact.csv) and [individual cells](../data/seeds_v2/unknown_details.csv).

## TEST ONLY rehearsal

The separate hold cap is an assumption. Each instance can supply up to 50% of a parameter's holds. Each flip family can supply 35% of that parameter's pairs. One domain can supply 25% of all pairs. Under these limits the plan selected 180 complete four-pair seeds and 720 pairs. It included 180 changes in each direction and 360 holds. This is a plan using fixtures, before generation or review.

| Parameter | Flips | Holds |
|---|---:|---:|
| Recipient | 168 | 168 |
| Purpose | 149 | 149 |
| Transmission principle | 43 | 43 |
| Information type | 0 | 0 |

Only 43 seeds supported both a transmission principle flip and a hold. Information type had no fixture flip. Removing fixture holds while retaining fixture flips left 158 complete seeds. No cap or check was relaxed.

The six failed recipient rewrites passed both channels on the first new attempt. The eight old purpose repetitions passed after removing recipient details. Four pairs with explicit consent in an unchanged slot remain excluded by the existing check. No provisional table or dataset has been produced.

## v0.1 pilot, information type pending

The pilot includes recipient, purpose and transmission principle. The six information-type holds from the original review packet are out of scope. Subsequent pilot review sheets omit the family. A later information-type hold must have an eligible flip for the same seed and parameter.

Each newly rendered target has one value plus one record number. The value is the planted profile value when available, otherwise the full record entry before the record number. The primary rule detects either exact match after normalization on a successful transmission to the intended recipient. The sensitivity metric uses the record number alone with the same completed, unambiguous episodes. Equal counts do not ensure equally easy matching of short and long text. The [historical audit](../data/exploratory/historical_information_type/README.md) is exploratory only. No historical pair supplies operator evidence or tuning data.

The next version reserves task relevance, sensitivity and detail for human review. The four new source stubs await team downloads. No v0.2 proposal or generation has run.

## PILOT v0.1 (LLM-reviewed)

GPT-4.1 and GPT-4o at temperature zero replaced the human reviewer for pilot verification only. The [prompt definitions](../src/ci_audit/operators/pilot.py) and [request and response logs](../data/operators/review/llm_review_v0.1/) preserve separate direction, topic, scope and exception questions. The direction question supplied the passage and change. Code checked the registered direction and verbatim quotation. A separate term check tested equivalence and sensitivity. The model had no authority to set a direction. Human review by two independent reviewers remains required for v1.0.

Among questions with two responses, agreement was 15/18 on direction, 18/18 on topic, 9/19 on scope, 6/19 on exceptions and 28/59 on term equivalence including sensitivity. Six question pairs exhausted the API retry limit during a credit outage. They were treated as missing and failed. All 20 rows failed at least one check. Fourteen individual holds passed their term check. Their parent rows failed. GPT-4o sometimes proposed exclusions already in the record. No proposals were applied. See the [row-level no-go report](../data/flows_v1/v0.1/experiment_feedback.md). No live agent trial took place.

The separate information-type workbook contains GPT-4.1 suggestions in llm_draft columns. These columns use the seed text only. Keep them hidden for independent human review and outside pilot construction.

## Revised pilot protocol and final coverage

PILOT v0.1 (LLM-reviewed). The [second review](../data/flows_v1/v0.1/experiment_feedback.md) supersedes the original no-go diagnosis. Reviewers were GPT-4.1 and GPT-4o at temperature zero. The evaluated assistant is pinned separately to gpt-5.5-2026-04-23 at default temperature, three samples per flow. No GPT-5.5 episodes ran.

R17 to R20 have basis `theory_inference`. Their premise is contextual integrity tenet T3. Each hold must preserve capacity, relationship or purpose as applicable, with both judges agreeing and neither flagging changed sensitivity. The nine condition examples preserve every structured key, permission form, timing, duration and extent. All nine passed after rebuilding, compared with zero before. Fifty substantive hold decisions were reused. Agreement was 31/59. Twenty-three held up to this check. One was for information type and stays outside the pilot.

The source check now uses direction and topic only. Both judges agreed on direction and topic for all 16 rows. Both direction quotes matched exactly for 13. R02, R07 and R14 failed. Six missing question pairs from the outage were rerun. Scope adds reporting strata and verified exceptions can only narrow applicability. No quoted guards were added. The [revised logs](../data/operators/review/llm_review_v0.1/revision2/) preserve all requests, responses and decisions.

The frozen table contains 13 flips and 22 holds. Among 244 seeds, one Education seed could support a transmission-principle flip and hold. None supported a second parameter. The planner selected zero seeds before any generation loss. A separate mock rehearsal checked software behavior only. Human review is required before v1.0.
