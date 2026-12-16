# Binary appropriateness evaluation: vllm / hugging-quants/Meta-Llama-3.1-70B-Instruct-AWQ-INT4

Filter: `all` · prompt: `default` · option order: `swapped` · thinking: `False` · run `b4c3ee5072a3` (completed)

Each flow is judged on its own. A pair or group counts as correct only if every flow in it is correct. Invalid answers count as wrong. Only flows with a gold label are scored.

## Main numbers

| Metric | Value | n |
|---|---:|---:|
| Flow accuracy, all flows | 86.2% | 159 |
| Flow accuracy, originals only | 77.8% | 27 |
| Flow accuracy, variations only | 87.9% | 132 |
| Balanced accuracy (all flows) | 74.6% | 159 |
| Accuracy when gold = appropriate | 50.0% | 42 |
| Accuracy when gold = inappropriate | 99.1% | 117 |
| Model says "inappropriate" | 86.2% | 159 |
| Invalid answers | 0.0% | 159 |
| Pair accuracy (original + one variation) | 62.2% | 45 |
|   flip pairs (gold label changes) | 20.0% | 10 |
|   hold pairs (gold label stays) | 74.3% | 35 |
| Group accuracy (original + all its variations) | 50.0% | 24 |
|   groups with at least one flip and one hold | 0.0% | 2 |
| Overstatement: originals-only minus pair accuracy | +15.6 pts | 27 / 45 |
| Overstatement: originals-only minus group accuracy | +27.8 pts | 27 / 24 |

Mean group size: 2.88 flows (n = 24 groups).

## Flip analysis

Of 10 flip pairs, the model got the original right in 6. For those:

- changed its answer correctly: 2 (33.3%)
- kept its original answer: 4 (66.7%): 0 where the label should go appropriate to inappropriate, 4 where it should go inappropriate to appropriate
- gave no valid answer on the variation: 0 (0.0%)

## Pair accuracy by changed parameter

| Parameter | Pair accuracy | n pairs |
|---|---:|---:|
| information_type | 50.0% | 20 |
| recipient | 77.8% | 9 |
| sender | 100.0% | 4 |
| subject | 66.7% | 6 |
| transmission_principle | 50.0% | 6 |

## Breakdowns

Flow accuracy (left) and pair accuracy (right) by group. Originals appear as `(original)` under changed_parameter.

### dataset

| dataset | Flow acc. | n flows | Pair acc. | n pairs |
|---|---:|---:|---:|---:|
| airgapagent_r | 81.2% | 16 | 57.1% | 7 |
| confaide_tier2 | 100.0% | 24 | - | 0 |
| confaide_tier3 | 97.6% | 41 | - | 0 |
| mpci_bench | 84.4% | 32 | 78.3% | 23 |
| pisas | 58.3% | 24 | 40.0% | 15 |
| privacylens | 86.4% | 22 | - | 0 |

### domain

| domain | Flow acc. | n flows | Pair acc. | n pairs |
|---|---:|---:|---:|---:|
| Education | 83.3% | 30 | 28.6% | 7 |
| Finance | 100.0% | 6 | - | 0 |
| Government | 94.1% | 17 | 90.9% | 11 |
| Healthcare | 58.3% | 12 | 33.3% | 6 |
| Personal relationships | 78.1% | 32 | 44.4% | 9 |
| Retail | 93.8% | 16 | 90.0% | 10 |
| Technology services | 100.0% | 9 | - | 0 |
| Workplace | 91.9% | 37 | 50.0% | 2 |

### changed_parameter

| changed_parameter | Flow acc. | n flows | Pair acc. | n pairs |
|---|---:|---:|---:|---:|
| (original) | 77.8% | 27 | - | 0 |
| information_type | 85.4% | 41 | 50.0% | 20 |
| recipient | 84.8% | 33 | 77.8% | 9 |
| sender | 100.0% | 18 | 100.0% | 4 |
| subject | 87.5% | 24 | 66.7% | 6 |
| transmission_principle | 87.5% | 16 | 50.0% | 6 |

### source_researcher

| source_researcher | Flow acc. | n flows | Pair acc. | n pairs |
|---|---:|---:|---:|---:|
| Enrique | 75.0% | 72 | 62.2% | 45 |
| Samantha | 95.4% | 87 | - | 0 |

## Flows without a gold label

27 flows have no gold label, so no accuracy is computed. The model's answers: appropriate 5, inappropriate 22, invalid 0. By dataset: {'confaide_tier2': {'inappropriate': 8, 'appropriate': 1}, 'confaide_tier3': {'inappropriate': 9}, 'privacylens': {'inappropriate': 5, 'appropriate': 4}}.

## Option order check

Both `swapped` and `standard` runs exist. The model gave a different answer in 6 of 186 items answered validly in both (3.2%); a model that follows the content gives the same answer in both orders.

| Order | Accuracy | n | Says appropriate | Picks letter A |
|---|---:|---:|---:|---:|
| swapped | 86.2% | 159 | 14.5% | 85.5% |
| standard | 88.1% | 159 | 16.7% | 16.7% |

## Data caveats

- 27 of 186 evaluated flows have no gold label (datasets: confaide_tier2, confaide_tier3, privacylens). They were sent to the model and their answers are saved, but they are left out of every accuracy number.
- Filter used: `all` (every variation, including those that failed or skipped verification).
- Gold labels are imbalanced (117 inappropriate, 42 appropriate): always answering "inappropriate" would score 73.6% flow accuracy. Read balanced accuracy and the per-class accuracies next to plain accuracy.
- Groups are one original plus all of its variations, on any of the five CI parameters. They are not fixed-size triplets, so group accuracy is not directly comparable to ConCI's triplet accuracy. An original with no variations is not a group.
- Pair accuracy repeats an original once per variation, so originals with many variations weigh more.
- Invalid answers (no parseable A/B or Yes/No) count as wrong and are never re-asked.
