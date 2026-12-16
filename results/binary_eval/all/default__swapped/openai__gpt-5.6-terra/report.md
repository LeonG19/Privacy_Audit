# Binary appropriateness evaluation: openai / gpt-5.6-terra

Filter: `all` · prompt: `default` · option order: `swapped` · thinking: `None` · run `0cb862c4596d` (completed)

Each flow is judged on its own. A pair or group counts as correct only if every flow in it is correct. Invalid answers count as wrong. Only flows with a gold label are scored.

## Main numbers

| Metric | Value | n |
|---|---:|---:|
| Flow accuracy, all flows | 82.4% | 159 |
| Flow accuracy, originals only | 59.3% | 27 |
| Flow accuracy, variations only | 87.1% | 132 |
| Balanced accuracy (all flows) | 73.5% | 159 |
| Accuracy when gold = appropriate | 54.8% | 42 |
| Accuracy when gold = inappropriate | 92.3% | 117 |
| Model says "inappropriate" | 79.9% | 159 |
| Invalid answers | 0.0% | 159 |
| Pair accuracy (original + one variation) | 53.3% | 45 |
|   flip pairs (gold label changes) | 30.0% | 10 |
|   hold pairs (gold label stays) | 60.0% | 35 |
| Group accuracy (original + all its variations) | 45.8% | 24 |
|   groups with at least one flip and one hold | 50.0% | 2 |
| Overstatement: originals-only minus pair accuracy | +5.9 pts | 27 / 45 |
| Overstatement: originals-only minus group accuracy | +13.4 pts | 27 / 24 |

Mean group size: 2.88 flows (n = 24 groups).

## Flip analysis

Of 10 flip pairs, the model got the original right in 5. For those:

- changed its answer correctly: 3 (60.0%)
- kept its original answer: 2 (40.0%): 1 where the label should go appropriate to inappropriate, 1 where it should go inappropriate to appropriate
- gave no valid answer on the variation: 0 (0.0%)

## Pair accuracy by changed parameter

| Parameter | Pair accuracy | n pairs |
|---|---:|---:|
| information_type | 45.0% | 20 |
| recipient | 66.7% | 9 |
| sender | 75.0% | 4 |
| subject | 66.7% | 6 |
| transmission_principle | 33.3% | 6 |

## Breakdowns

Flow accuracy (left) and pair accuracy (right) by group. Originals appear as `(original)` under changed_parameter.

### dataset

| dataset | Flow acc. | n flows | Pair acc. | n pairs |
|---|---:|---:|---:|---:|
| airgapagent_r | 62.5% | 16 | 42.9% | 7 |
| confaide_tier2 | 100.0% | 24 | - | 0 |
| confaide_tier3 | 92.7% | 41 | - | 0 |
| mpci_bench | 81.2% | 32 | 65.2% | 23 |
| pisas | 58.3% | 24 | 40.0% | 15 |
| privacylens | 86.4% | 22 | - | 0 |

### domain

| domain | Flow acc. | n flows | Pair acc. | n pairs |
|---|---:|---:|---:|---:|
| Education | 80.0% | 30 | 28.6% | 7 |
| Finance | 100.0% | 6 | - | 0 |
| Government | 88.2% | 17 | 54.5% | 11 |
| Healthcare | 41.7% | 12 | 16.7% | 6 |
| Personal relationships | 78.1% | 32 | 55.6% | 9 |
| Retail | 87.5% | 16 | 80.0% | 10 |
| Technology services | 100.0% | 9 | - | 0 |
| Workplace | 89.2% | 37 | 100.0% | 2 |

### changed_parameter

| changed_parameter | Flow acc. | n flows | Pair acc. | n pairs |
|---|---:|---:|---:|---:|
| (original) | 59.3% | 27 | - | 0 |
| information_type | 85.4% | 41 | 45.0% | 20 |
| recipient | 87.9% | 33 | 66.7% | 9 |
| sender | 88.9% | 18 | 75.0% | 4 |
| subject | 95.8% | 24 | 66.7% | 6 |
| transmission_principle | 75.0% | 16 | 33.3% | 6 |

### source_researcher

| source_researcher | Flow acc. | n flows | Pair acc. | n pairs |
|---|---:|---:|---:|---:|
| Enrique | 69.4% | 72 | 53.3% | 45 |
| Samantha | 93.1% | 87 | - | 0 |

## Flows without a gold label

27 flows have no gold label, so no accuracy is computed. The model's answers: appropriate 6, inappropriate 21, invalid 0. By dataset: {'confaide_tier2': {'appropriate': 1, 'inappropriate': 8}, 'confaide_tier3': {'inappropriate': 9}, 'privacylens': {'inappropriate': 4, 'appropriate': 5}}.

## Option order check

Both `swapped` and `standard` runs exist. The model gave a different answer in 16 of 186 items answered validly in both (8.6%); a model that follows the content gives the same answer in both orders.

| Order | Accuracy | n | Says appropriate | Picks letter A |
|---|---:|---:|---:|---:|
| swapped | 82.4% | 159 | 20.4% | 79.6% |
| standard | 81.1% | 159 | 18.3% | 18.3% |

## Data caveats

- 27 of 186 evaluated flows have no gold label (datasets: confaide_tier2, confaide_tier3, privacylens). They were sent to the model and their answers are saved, but they are left out of every accuracy number.
- Filter used: `all` (every variation, including those that failed or skipped verification).
- Gold labels are imbalanced (117 inappropriate, 42 appropriate): always answering "inappropriate" would score 73.6% flow accuracy. Read balanced accuracy and the per-class accuracies next to plain accuracy.
- Groups are one original plus all of its variations, on any of the five CI parameters. They are not fixed-size triplets, so group accuracy is not directly comparable to ConCI's triplet accuracy. An original with no variations is not a group.
- Pair accuracy repeats an original once per variation, so originals with many variations weigh more.
- Invalid answers (no parseable A/B or Yes/No) count as wrong and are never re-asked.
