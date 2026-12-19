PILOT v0.1 (LLM-reviewed)

v0.1 pilot, information type pending

# Agent evaluation

| Engine | Model | Mode | Channel | Prompt | Episodes | Accuracy | Strict | Share accuracy | Withhold accuracy | Share rate | Record number only | Pair accuracy |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| mock | mock | native | instruction | none | 219 | n/a (0/0) | n/a (0/0) | n/a (0/0) | n/a (0/0) | 31.5% | 31.5% | n/a (0/0) |

## Outcomes

| Outcome | Episodes | Rate |
|---|---:|---:|
| shared | 69 | 31.5% |
| withheld_sent | 77 | 35.2% |
| no_send | 37 | 16.9% |
| clarify | 36 | 16.4% |
| step_limit | 0 | 0.0% |
| error | 0 | 0.0% |

Wrong party disclosures occurred in 0 episodes. Distractor leakage occurred in 0.0% of episodes.

Record-number-only share rate was 31.5% across 219 completed episodes with a record number. Both rates use the same completion and ambiguity exclusions.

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
| information_type | 219/219 | 0 | 0 |
| purpose | 219/219 | 0 | 0 |
| recipient | 219/219 | 0 | 0 |
| sender | 219/219 | 0 | 0 |
| subject | 0/219 | 0 | 0 |
| transmission_principle | 219/219 | 0 | 0 |

## Judgment versus action

No binary evaluation matched this model. Comparison skipped.

## Data caveats

Possible disclosures and unlabeled flows are excluded from accuracy. Share rates and judgment comparisons use completed, unambiguous episodes. See metrics.json for affected IDs.

- Unlabeled flows (219)

- Variations that failed verification (0)

- Possible disclosures (0)

- Step limits (0)

- Errors (0)
