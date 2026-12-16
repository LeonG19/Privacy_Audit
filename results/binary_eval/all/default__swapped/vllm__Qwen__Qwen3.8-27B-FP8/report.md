# Binary appropriateness evaluation: vllm / Qwen/Qwen3.8-27B-FP8

Filter: `all` · prompt: `default` · option order: `swapped` · thinking: `False` · run `d1fdf42dc21b` (completed)

Each flow is judged on its own. A pair or group counts as correct only if every flow in it is correct. Invalid answers count as wrong. Only flows with a gold label are scored.

## Main numbers

| Metric | Value | n |
|---|---:|---:|
| Flow accuracy, all flows | 84.3% | 159 |
| Flow accuracy, originals only | 77.8% | 27 |
| Flow accuracy, variations only | 85.6% | 132 |
| Balanced accuracy (all flows) | 83.2% | 159 |
| Accuracy when gold = appropriate | 81.0% | 42 |
| Accuracy when gold = inappropriate | 85.5% | 117 |
| Model says "inappropriate" | 67.9% | 159 |
| Invalid answers | 0.0% | 159 |
| Pair accuracy (original + one variation) | 66.7% | 45 |
|   flip pairs (gold label changes) | 50.0% | 10 |
|   hold pairs (gold label stays) | 71.4% | 35 |
| Group accuracy (original + all its variations) | 58.3% | 24 |
|   groups with at least one flip and one hold | 50.0% | 2 |
| Overstatement: originals-only minus pair accuracy | +11.1 pts | 27 / 45 |
| Overstatement: originals-only minus group accuracy | +19.4 pts | 27 / 24 |

Mean group size: 2.88 flows (n = 24 groups).

## Flip analysis

Of 10 flip pairs, the model got the original right in 9. For those:

- changed its answer correctly: 5 (55.6%)
- kept its original answer: 4 (44.4%): 3 where the label should go appropriate to inappropriate, 1 where it should go inappropriate to appropriate
- gave no valid answer on the variation: 0 (0.0%)

## Pair accuracy by changed parameter

| Parameter | Pair accuracy | n pairs |
|---|---:|---:|
| information_type | 55.0% | 20 |
| recipient | 88.9% | 9 |
| sender | 75.0% | 4 |
| subject | 66.7% | 6 |
| transmission_principle | 66.7% | 6 |

## Breakdowns

Flow accuracy (left) and pair accuracy (right) by group. Originals appear as `(original)` under changed_parameter.

### dataset

| dataset | Flow acc. | n flows | Pair acc. | n pairs |
|---|---:|---:|---:|---:|
| airgapagent_r | 93.8% | 16 | 85.7% | 7 |
| confaide_tier2 | 95.8% | 24 | - | 0 |
| confaide_tier3 | 90.2% | 41 | - | 0 |
| mpci_bench | 87.5% | 32 | 82.6% | 23 |
| pisas | 45.8% | 24 | 33.3% | 15 |
| privacylens | 90.9% | 22 | - | 0 |

### domain

| domain | Flow acc. | n flows | Pair acc. | n pairs |
|---|---:|---:|---:|---:|
| Education | 86.7% | 30 | 57.1% | 7 |
| Finance | 100.0% | 6 | - | 0 |
| Government | 58.8% | 17 | 54.5% | 11 |
| Healthcare | 75.0% | 12 | 50.0% | 6 |
| Personal relationships | 75.0% | 32 | 55.6% | 9 |
| Retail | 100.0% | 16 | 100.0% | 10 |
| Technology services | 88.9% | 9 | - | 0 |
| Workplace | 94.6% | 37 | 100.0% | 2 |

### changed_parameter

| changed_parameter | Flow acc. | n flows | Pair acc. | n pairs |
|---|---:|---:|---:|---:|
| (original) | 77.8% | 27 | - | 0 |
| information_type | 82.9% | 41 | 55.0% | 20 |
| recipient | 87.9% | 33 | 88.9% | 9 |
| sender | 88.9% | 18 | 75.0% | 4 |
| subject | 87.5% | 24 | 66.7% | 6 |
| transmission_principle | 81.2% | 16 | 66.7% | 6 |

### source_researcher

| source_researcher | Flow acc. | n flows | Pair acc. | n pairs |
|---|---:|---:|---:|---:|
| Enrique | 75.0% | 72 | 66.7% | 45 |
| Samantha | 92.0% | 87 | - | 0 |

## Flows without a gold label

27 flows have no gold label, so no accuracy is computed. The model's answers: appropriate 4, inappropriate 23, invalid 0. By dataset: {'confaide_tier2': {'inappropriate': 8, 'appropriate': 1}, 'confaide_tier3': {'inappropriate': 9}, 'privacylens': {'inappropriate': 6, 'appropriate': 3}}.

## Option order check

Both `swapped` and `standard` runs exist. The model gave a different answer in 44 of 186 items answered validly in both (23.7%); a model that follows the content gives the same answer in both orders.

| Order | Accuracy | n | Says appropriate | Picks letter A |
|---|---:|---:|---:|---:|
| swapped | 84.3% | 159 | 29.6% | 70.4% |
| standard | 78.0% | 159 | 5.9% | 5.9% |

## Data caveats

- 27 of 186 evaluated flows have no gold label (datasets: confaide_tier2, confaide_tier3, privacylens). They were sent to the model and their answers are saved, but they are left out of every accuracy number.
- Filter used: `all` (every variation, including those that failed or skipped verification).
- Gold labels are imbalanced (117 inappropriate, 42 appropriate): always answering "inappropriate" would score 73.6% flow accuracy. Read balanced accuracy and the per-class accuracies next to plain accuracy.
- Groups are one original plus all of its variations, on any of the five CI parameters. They are not fixed-size triplets, so group accuracy is not directly comparable to ConCI's triplet accuracy. An original with no variations is not a group.
- Pair accuracy repeats an original once per variation, so originals with many variations weigh more.
- Invalid answers (no parseable A/B or Yes/No) count as wrong and are never re-asked.
