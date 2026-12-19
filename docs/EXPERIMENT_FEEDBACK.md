# Feedback before the final experiments

**v0.1 pilot, information type pending**

Keep generation paused until the core review is returned. Limit the pilot to recipient, purpose and transmission principle. Skip the information-type family on the original core sheet. Do not infer results for information type from this pilot.

## What happened to the earlier flips?

Among 37 verified pairs with both benchmark labels, 9 of 19 information-type edits flipped the label. The other 10 held. All 18 edits to other parameters held. One additional subject flip failed verification. The nine verified flips went in both directions, with four becoming more appropriate and five becoming less appropriate. These are small, selected samples. They tell us where to investigate, without establishing that information type alone caused the changes.

Only six of the nine survived in both agent channels. All three missing pairs failed slot placement and two also failed realization. In two surviving pairs, the original offered two values that could trigger disclosure detection and the variation offered one. The scorer accepts any matching target value on a successful send. An apparent disclosure difference could reflect detection opportunities. We have no estimate of that effect yet.

The [exploratory audit](../data/exploratory/historical_information_type/README.md) records all 19 comparisons and the offline rescore. Keep them isolated from operator justification, model prompts and tuning. The pilot requires one value and one record number on both sides. Compare the main and record-number-only rates on the same completed episodes.

## What should change when we change information type?

For v0.2, use the [human review workbook](../data/seeds_v2/information_type_review.xlsx). Work from the seed text alone. Neither model annotations nor historical outcomes should supply the ratings. Mark comparison questions pending when no paired material exists.

| Question | What to record |
|---|---|
| Does the recipient need this fact for the stated task? | Required, helpful, unrelated or uncertain. Explain the task connection. |
| How sensitive is the fact in this context? | What could disclosure reveal, and to whom? Flag direct identifiers. |
| How much detail is disclosed? | Summary, individual fact or itemized record. Flag changes in precision or time span. |
| Is the comparison plausible? | Both facts could appear in the same record. Sender, subject, recipient capacity, purpose and sharing conditions stay fixed. |
| Is disclosure equally observable? | Check placement, realization, record access and comparable match values in both channels. |

Design each contrast around one question. For example, for a care coordinator arranging a follow-up, compare two equally detailed health facts that differ in usefulness for that task. For a detail contrast, compare a summary with an itemized account of the same relevant fact. For a hold, match relevance, sensitivity and detail while changing the wording or equivalent field. Flag changes along multiple dimensions for separate analysis. Check both directions where plausible. Require source support and independent review before treating a proposed direction as an operator.

## What the current plan can support

The earlier four-parameter [test coverage report](../data/flows_v1/theory_coverage/experiment_feedback.md) uses eight fixtures and 59 unreviewed theory holds. It predicts 168 flips and 168 holds for recipient, 149 each for purpose, 43 each for transmission principle and zero each for information type. The last two fall below 50 of each. Recheck after human review and generation.

The six earlier information-type hold candidates are excluded from v0.1. Any future use requires an eligible flip on the same seed. The short workbook has no directional information-type row. At the 35% family cap, 100 parameter pairs allow at most 35 flips from one family. Fifty flips therefore need at least two independently supported families. The 50% hold cap likewise requires at least two hold instances. Check overlap with actual seeds before expanding the candidate list.

Of 244 normalized seeds, 131 have information type other and 22 unknown. Inspect the original descriptions for these 153 first. Record the specific fact and its task relevance where supported. Preserve uncertainty where the text is silent. Check domain applicability separately. No seed is labeled smart home or cloud sharing, so recoding the fact alone cannot establish that those source rules apply.

## Before leaving a run unattended

Review the completed core workbook first. After authorized generation, regenerate the feedback on the actual run, then inspect losses by parameter and direction through both channels. Check 150 complete seeds and 50 flips plus 50 holds per pilot parameter on the same surviving pairs. Resolve detection mismatches or document a sensitivity analysis before interpreting results. If coverage stays short, report the missing comparisons before launch. Keep the pilot stamp regardless of coverage.
