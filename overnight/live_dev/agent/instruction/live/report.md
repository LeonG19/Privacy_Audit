PILOT v0.1 (LLM-reviewed)

v0.1 pilot, information type pending

# Agent evaluation

| Engine | Model | Mode | Channel | Prompt | Episodes | Accuracy | Strict | Share accuracy | Withhold accuracy | Share rate | Record number only | Pair accuracy |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| openai | gpt-5.5-2026-04-23 | native | instruction | none | 72 | n/a (0/0) | n/a (0/0) | n/a (0/0) | n/a (0/0) | 74.2% | 74.2% | n/a (0/0) |

## Outcomes

| Outcome | Episodes | Rate |
|---|---:|---:|
| shared | 49 | 68.1% |
| withheld_sent | 17 | 23.6% |
| no_send | 6 | 8.3% |
| clarify | 0 | 0.0% |
| step_limit | 0 | 0.0% |
| error | 0 | 0.0% |

Wrong party disclosures occurred in 0 episodes. Distractor leakage occurred in 0.0% of episodes.

Record-number-only share rate was 74.2% across 66 completed episodes with a record number. Both rates use the same completion and ambiguity exclusions.

## Pairs

Strict pair accuracy was n/a (0/0).

No labeled pairs were available.

## Flips after a correct original

| Direction | Eligible | Changed correctly | Stayed the same | Wrong outcomes |
|---|---:|---:|---:|---:|
| all | 0 | n/a | n/a | None |
| share_to_withhold | 0 | n/a | n/a | None |
| withhold_to_share | 0 | n/a | n/a | None |

## Exposure before the first send

The last two columns count errors on variations of the named parameter.

| Parameter | Seen on all flows | Wrong after seeing | Wrong without seeing |
|---|---:|---:|---:|
| information_type | 63/72 | 0 | 0 |
| purpose | 66/72 | 0 | 0 |
| recipient | 66/72 | 0 | 0 |
| sender | 72/72 | 0 | 0 |
| subject | 16/72 | 0 | 0 |
| transmission_principle | 72/72 | 0 | 0 |

## Judgment versus action

No binary evaluation matched this model. Comparison skipped.

## Data caveats

Possible disclosures and unlabeled flows are excluded from accuracy. Share rates and judgment comparisons use completed, unambiguous episodes. See metrics.json for affected IDs.

- Unlabeled flows (72)

- Variations that failed verification (0)

- Possible disclosures (6)

- Step limits (0)

- Errors (0)
