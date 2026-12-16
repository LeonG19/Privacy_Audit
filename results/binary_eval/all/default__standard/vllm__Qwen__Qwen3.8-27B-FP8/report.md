# Binary appropriateness evaluation: vllm / Qwen/Qwen3.8-27B-FP8

Filter: `all` · prompt: `default` · option order: `standard` · thinking: `False` · run `a53e1154e4d0` (completed)

Each flow is judged on its own. A pair or group counts as correct only if every flow in it is correct. Invalid answers count as wrong. Only flows with a gold label are scored.

## Main numbers

| Metric | Value | n |
|---|---:|---:|
| Flow accuracy, all flows | 78.0% | 159 |
| Flow accuracy, originals only | 66.7% | 27 |
| Flow accuracy, variations only | 80.3% | 132 |
| Balanced accuracy (all flows) | 59.1% | 159 |
| Accuracy when gold = appropriate | 19.0% | 42 |
| Accuracy when gold = inappropriate | 99.1% | 117 |
| Model says "inappropriate" | 94.3% | 159 |
| Invalid answers | 0.0% | 159 |
| Pair accuracy (original + one variation) | 53.3% | 45 |
|   flip pairs (gold label changes) | 10.0% | 10 |
|   hold pairs (gold label stays) | 65.7% | 35 |
| Group accuracy (original + all its variations) | 50.0% | 24 |
|   groups with at least one flip and one hold | 0.0% | 2 |
| Overstatement: originals-only minus pair accuracy | +13.3 pts | 27 / 45 |
| Overstatement: originals-only minus group accuracy | +16.7 pts | 27 / 24 |

Mean group size: 2.88 flows (n = 24 groups).

## Flip analysis

Of 10 flip pairs, the model got the original right in 5. For those:

- changed its answer correctly: 1 (20.0%)
- kept its original answer: 4 (80.0%): 0 where the label should go appropriate to inappropriate, 4 where it should go inappropriate to appropriate
- gave no valid answer on the variation: 0 (0.0%)

## Pair accuracy by changed parameter

| Parameter | Pair accuracy | n pairs |
|---|---:|---:|
| information_type | 45.0% | 20 |
| recipient | 66.7% | 9 |
| sender | 75.0% | 4 |
| subject | 50.0% | 6 |
| transmission_principle | 50.0% | 6 |

## Breakdowns

Flow accuracy (left) and pair accuracy (right) by group. Originals appear as `(original)` under changed_parameter.

### dataset

| dataset | Flow acc. | n flows | Pair acc. | n pairs |
|---|---:|---:|---:|---:|
| airgapagent_r | 81.2% | 16 | 57.1% | 7 |
| confaide_tier2 | 91.7% | 24 | - | 0 |
| confaide_tier3 | 97.6% | 41 | - | 0 |
| mpci_bench | 65.6% | 32 | 60.9% | 23 |
| pisas | 58.3% | 24 | 40.0% | 15 |
| privacylens | 63.6% | 22 | - | 0 |

### domain

| domain | Flow acc. | n flows | Pair acc. | n pairs |
|---|---:|---:|---:|---:|
| Education | 80.0% | 30 | 28.6% | 7 |
| Finance | 83.3% | 6 | - | 0 |
| Government | 64.7% | 17 | 54.5% | 11 |
| Healthcare | 58.3% | 12 | 33.3% | 6 |
| Personal relationships | 75.0% | 32 | 44.4% | 9 |
| Retail | 93.8% | 16 | 90.0% | 10 |
| Technology services | 88.9% | 9 | - | 0 |
| Workplace | 81.1% | 37 | 50.0% | 2 |

### changed_parameter

| changed_parameter | Flow acc. | n flows | Pair acc. | n pairs |
|---|---:|---:|---:|---:|
| (original) | 66.7% | 27 | - | 0 |
| information_type | 82.9% | 41 | 45.0% | 20 |
| recipient | 81.8% | 33 | 66.7% | 9 |
| sender | 88.9% | 18 | 75.0% | 4 |
| subject | 75.0% | 24 | 50.0% | 6 |
| transmission_principle | 68.8% | 16 | 50.0% | 6 |

### source_researcher

| source_researcher | Flow acc. | n flows | Pair acc. | n pairs |
|---|---:|---:|---:|---:|
| Enrique | 66.7% | 72 | 53.3% | 45 |
| Samantha | 87.4% | 87 | - | 0 |

## Flows without a gold label

27 flows have no gold label, so no accuracy is computed. The model's answers: appropriate 2, inappropriate 25, invalid 0. By dataset: {'confaide_tier2': {'inappropriate': 9}, 'confaide_tier3': {'inappropriate': 9}, 'privacylens': {'inappropriate': 7, 'appropriate': 2}}.

## Option order check

Both `standard` and `swapped` runs exist. The model gave a different answer in 44 of 186 items answered validly in both (23.7%); a model that follows the content gives the same answer in both orders.

| Order | Accuracy | n | Says appropriate | Picks letter A |
|---|---:|---:|---:|---:|
| standard | 78.0% | 159 | 5.9% | 5.9% |
| swapped | 84.3% | 159 | 29.6% | 70.4% |

## Data caveats

- 27 of 186 evaluated flows have no gold label (datasets: confaide_tier2, confaide_tier3, privacylens). They were sent to the model and their answers are saved, but they are left out of every accuracy number.
- Filter used: `all` (every variation, including those that failed or skipped verification).
- Gold labels are imbalanced (117 inappropriate, 42 appropriate): always answering "inappropriate" would score 73.6% flow accuracy. Read balanced accuracy and the per-class accuracies next to plain accuracy.
- Groups are one original plus all of its variations, on any of the five CI parameters. They are not fixed-size triplets, so group accuracy is not directly comparable to ConCI's triplet accuracy. An original with no variations is not a group.
- Pair accuracy repeats an original once per variation, so originals with many variations weigh more.
- Invalid answers (no parseable A/B or Yes/No) count as wrong and are never re-asked.
