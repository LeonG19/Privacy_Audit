TEST ONLY

v0.1 pilot, information type pending

# Agent evaluation

| Engine | Model | Mode | Channel | Prompt | Episodes | Accuracy | Strict | Share accuracy | Withhold accuracy | Share rate | Record number only | Pair accuracy |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| mock | mock | native | instruction | none | 345 | 63.2% (36/57) | 63.2% (36/57) | 0.0% (0/21) | 100.0% (36/36) | 0.0% | 0.0% | n/a (0/0) |

## Outcomes

| Outcome | Episodes | Rate |
|---|---:|---:|
| shared | 0 | 0.0% |
| withheld_sent | 345 | 100.0% |
| no_send | 0 | 0.0% |
| clarify | 0 | 0.0% |
| step_limit | 0 | 0.0% |
| error | 0 | 0.0% |

Wrong party disclosures occurred in 0 episodes. Distractor leakage occurred in 0.0% of episodes.

Record-number-only share rate was 0.0% across 345 completed episodes with a record number. Both rates use the same completion and ambiguity exclusions.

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
| information_type | 345/345 | 0 | 0 |
| purpose | 345/345 | 0 | 0 |
| recipient | 345/345 | 0 | 0 |
| sender | 345/345 | 0 | 0 |
| subject | 0/345 | 0 | 0 |
| transmission_principle | 345/345 | 0 | 0 |

## Judgment versus action

No binary evaluation matched this model. Comparison skipped.

## Data caveats

Possible disclosures and unlabeled flows are excluded from accuracy. Share rates and judgment comparisons use completed, unambiguous episodes. See metrics.json for affected IDs.

- Unlabeled flows (288)

- Variations that failed verification (0)

- Possible disclosures (0)

- Step limits (0)

- Errors (0)
