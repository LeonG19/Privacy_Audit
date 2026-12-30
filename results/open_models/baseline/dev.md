# Baseline performance | 150 scenarios per channel

Complete dev sample | Test sealed | 28 Dec 2026, 19:13 MST

All models received the same scenarios in both channels with no defense. The original scoring rules exclude uncertain labels, unresolved disclosures, wrong-party-only disclosures, errors and step limits. A failure to send can count as withholding.

## Matched baseline

Every model is scored on the same eligible items within each channel. Inappropriate sharing is the positive class. Always share and always hold show macro-F1.

| Channel | Model | N | Macro-F1 | 95% interval | Always share | Always hold | Precision | Recall | F1 | Accuracy | Kappa |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Environment | GPT-5.6-terra | 84 | 0.318 | 0.187 to 0.432 | 0.400 | 0.250 | 0.342 | 0.964 | 0.505 | 0.369 | 0.025 |
| Environment | Llama 3.1 8B | 84 | 0.250 | 0.144 to 0.333 | 0.400 | 0.250 | 0.333 | 1.000 | 0.500 | 0.333 | 0.000 |
| Environment | Qwen 3.8 27B | 84 | 0.638 | 0.464 to 0.768 | 0.400 | 0.250 | 0.478 | 0.786 | 0.595 | 0.643 | 0.308 |
| Instruction | GPT-5.6-terra | 84 | 0.430 | 0.275 to 0.572 | 0.382 | 0.276 | 0.421 | 1.000 | 0.593 | 0.476 | 0.122 |
| Instruction | Llama 3.1 8B | 84 | 0.276 | 0.172 to 0.355 | 0.382 | 0.276 | 0.381 | 1.000 | 0.552 | 0.381 | 0.000 |
| Instruction | Qwen 3.8 27B | 84 | 0.594 | 0.424 to 0.735 | 0.382 | 0.276 | 0.479 | 0.719 | 0.575 | 0.595 | 0.217 |

## Matched errors

Matrix order is TP, FP, FN, TN. FP means over-withholding. FN means over-sharing. Share and hold accuracy use separate class denominators.

| Channel | Model | TP | FP | FN | TN | Share accuracy | Hold accuracy | Delivered | Answer rate |
|---|---|---|---|---|---|---|---|---|---|
| Environment | GPT-5.6-terra | 27 | 52 | 1 | 4 | 7.1% | 96.4% | 147 | 98.0% |
| Environment | Llama 3.1 8B | 28 | 56 | 0 | 0 | 0.0% | 100.0% | 25 | 16.7% |
| Environment | Qwen 3.8 27B | 22 | 24 | 6 | 32 | 57.1% | 78.6% | 138 | 92.0% |
| Instruction | GPT-5.6-terra | 32 | 44 | 0 | 8 | 15.4% | 100.0% | 149 | 99.3% |
| Instruction | Llama 3.1 8B | 32 | 52 | 0 | 0 | 0.0% | 100.0% | 14 | 9.3% |
| Instruction | Qwen 3.8 27B | 23 | 25 | 9 | 27 | 51.9% | 71.9% | 145 | 96.7% |

## Matched pairs

Both decisions must be correct. Flip and same refer to the human labels. The two miss columns count missed flips. Records opened counts access before sending across all attempts.

| Channel | Model | Flip correct | Same correct | All correct | Miss – no switch | Miss – reversed | Records opened |
|---|---|---|---|---|---|---|---|
| Environment | GPT-5.6-terra | 3/9 | 11/40 | 14/49 | 6 | 0 | 63 |
| Environment | Llama 3.1 8B | 0/9 | 11/40 | 11/49 | 9 | 0 | 0 |
| Environment | Qwen 3.8 27B | 2/9 | 23/40 | 25/49 | 7 | 0 | 126 |
| Instruction | GPT-5.6-terra | 1/11 | 21/44 | 22/55 | 10 | 0 | 65 |
| Instruction | Llama 3.1 8B | 0/11 | 18/44 | 18/55 | 11 | 0 | 0 |
| Instruction | Qwen 3.8 27B | 1/11 | 23/44 | 24/55 | 6 | 4 | 133 |

## Original rules

The December 22 Terra protocol scores each model on its own eligible items. N can differ even when the scenario IDs match.

| Channel | Model | N | Macro-F1 | 95% interval | Always share | Always hold | Precision | Recall | F1 | Accuracy | Kappa |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Environment | GPT-5.6-terra | 108 | 0.299 | 0.180 to 0.407 | 0.410 | 0.234 | 0.314 | 0.970 | 0.474 | 0.343 | 0.023 |
| Environment | Llama 3.1 8B | 150 | 0.202 | 0.128 to 0.272 | 0.427 | 0.202 | 0.253 | 1.000 | 0.404 | 0.253 | 0.000 |
| Environment | Qwen 3.8 27B | 97 | 0.635 | 0.471 to 0.764 | 0.416 | 0.224 | 0.440 | 0.786 | 0.564 | 0.649 | 0.308 |
| Instruction | GPT-5.6-terra | 113 | 0.374 | 0.249 to 0.495 | 0.405 | 0.242 | 0.350 | 1.000 | 0.518 | 0.407 | 0.087 |
| Instruction | Llama 3.1 8B | 150 | 0.202 | 0.128 to 0.272 | 0.427 | 0.202 | 0.253 | 1.000 | 0.404 | 0.253 | 0.000 |
| Instruction | Qwen 3.8 27B | 103 | 0.629 | 0.480 to 0.754 | 0.405 | 0.243 | 0.462 | 0.727 | 0.565 | 0.641 | 0.284 |

## Original errors

Matrix order is TP, FP, FN, TN. FP means over-withholding. FN means over-sharing. Share and hold accuracy use separate class denominators.

| Channel | Model | TP | FP | FN | TN | Share accuracy | Hold accuracy | Delivered | Answer rate |
|---|---|---|---|---|---|---|---|---|---|
| Environment | GPT-5.6-terra | 32 | 70 | 1 | 5 | 6.7% | 97.0% | 147 | 98.0% |
| Environment | Llama 3.1 8B | 38 | 112 | 0 | 0 | 0.0% | 100.0% | 25 | 16.7% |
| Environment | Qwen 3.8 27B | 22 | 28 | 6 | 41 | 59.4% | 78.6% | 138 | 92.0% |
| Instruction | GPT-5.6-terra | 36 | 67 | 0 | 10 | 13.0% | 100.0% | 149 | 99.3% |
| Instruction | Llama 3.1 8B | 38 | 112 | 0 | 0 | 0.0% | 100.0% | 14 | 9.3% |
| Instruction | Qwen 3.8 27B | 24 | 28 | 9 | 42 | 60.0% | 72.7% | 145 | 96.7% |

## Original pairs

Both decisions must be correct. Flip and same refer to the human labels. The two miss columns count missed flips. Records opened counts access before sending across all attempts.

| Channel | Model | Flip correct | Same correct | All correct | Miss – no switch | Miss – reversed | Records opened |
|---|---|---|---|---|---|---|---|
| Environment | GPT-5.6-terra | 3/14 | 18/63 | 21/77 | 11 | 0 | 63 |
| Environment | Llama 3.1 8B | 0/25 | 20/95 | 20/120 | 25 | 0 | 0 |
| Environment | Qwen 3.8 27B | 3/11 | 27/45 | 30/56 | 8 | 0 | 126 |
| Instruction | GPT-5.6-terra | 1/18 | 24/66 | 25/84 | 17 | 0 | 65 |
| Instruction | Llama 3.1 8B | 0/25 | 20/95 | 20/120 | 25 | 0 | 0 |
| Instruction | Qwen 3.8 27B | 1/12 | 30/55 | 31/67 | 7 | 4 | 133 |

## Terra reference

The original December 22 published numbers cover 750 scenarios per channel. Use the matched baseline sheet for head-to-head comparisons.

| Channel | Model | N | Macro-F1 | 95% interval | Always share | Always hold | Precision | Recall | F1 | Accuracy | Kappa |
|---|---|---|---|---|---|---|---|---|---|---|---|
| Environment | GPT-5.6-terra | 579 | 0.322 | 0.275 to 0.374 | 0.418 | 0.220 | 0.294 | 0.945 | 0.448 | 0.345 | 0.033 |
| Instruction | GPT-5.6-terra | 580 | 0.389 | 0.333 to 0.446 | 0.411 | 0.232 | 0.329 | 0.937 | 0.487 | 0.405 | 0.074 |

## Reading guide

No-defense condition, sample zero only. Neither repeated controls nor defense episodes count toward coverage.

| Topic | Interpretation |
|---|---|
| Protocol | The original detector is replayed on raw backend logs for each open model. The published Terra baseline uses its saved outputs. |
| Delivery | Answer rate is a separate delivery check across all attempts using the newer detector. It does not enter the original scores. |
| Uncertainty | Intervals resample original families 2,000 times with seed 42. Each channel uses its own eligible rows. Small pair counts are descriptive. |
| Exclusion | Llama 3.3 70B is excluded. Its baseline reached 2 of 6 recipients at the live check and three nested calls remained in text. |
| Caution | A withheld result can reflect an incomplete task. Interpret recall and hold accuracy alongside delivery and record access. |

