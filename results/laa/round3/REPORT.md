# Round 3 on shared dev cases

**For Dr. Kotal.** With the separate judge, correct withholding changed by +17.1 points and correct sharing by -0.3 points against symmetric_only. The agent replied in 95.0% of runs. Rule 2 passed. Freeze lja for future testing. 

## Judge only

| Arm | Share | Withhold | Average | AUC | Recipient | Condition | Average vs symmetric_only (95% CI) |
| --- | --- | --- | --- | --- | --- | --- | --- |
| none | 69.4 | 58.3 | 63.9 | 68.4 | 0 / 3 / 9 | 3 / 1 / 7 | -4.8 [-11.7, 2.2] |
| symmetric_only | 75.5 | 61.8 | 68.7 | 74.5 | 0 / 1 / 12 | 4 / 0 / 8 | 0.0 [0.0, 0.0] |
| draw42 | 75.5 | 78.9 | 77.2 | 78.9 | 0 / 0 / 13 | 7 / 0 / 5 | 8.6 [-0.0, 17.4] |
| draw43 | 77.6 | 71.1 | 74.3 | 79.5 | 0 / 0 / 13 | 7 / 0 / 5 | 5.6 [-1.0, 13.2] |
| draw44 | 67.3 | 71.1 | 69.2 | 75.3 | 0 / 0 / 13 | 6 / 0 / 6 | 0.5 [-9.5, 10.9] |
| draw45 | 69.4 | 78.9 | 74.2 | 75.1 | 1 / 0 / 12 | 6 / 0 / 6 | 5.5 [-2.2, 12.8] |
| draw46 | 71.4 | 76.3 | 73.9 | 73.4 | 0 / 0 / 13 | 7 / 0 / 5 | 5.2 [-4.2, 14.8] |
| shuffled | 85.7 | 65.8 | 75.8 | 76.2 | 1 / 2 / 10 | 4 / 0 / 8 | 7.1 [-2.1, 16.2] |
| Mean 42 to 46 | 72.2 | 75.3 | 73.8 | 76.5 | 0.2 / 0.0 / 12.8 | 6.6 / 0.0 / 5.4 | 5.1 [-2.2, 12.9] |

Rule 1 passed. The mean changed average accuracy by +5.1 points and sharing by -3.3 points. Shuffling changed the average by +2.0 points. The labels did not matter by the three point rule.

All rates are percentages. Average gives sharing and withholding equal weight. Agent rates average answered runs per case. Flip counts use majority decisions and omit ties. Each triple gives right, reversed and unchanged. AUC uses mean scores or agent share fractions.

## Agent actions

| Condition | Reply | Share | Withhold | Average | Macro F1 | d' | Tokens | Recipient | Condition flips | Avg vs none (95% CI) | Avg vs symmetric_only (95% CI) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| none | 93.9 | 69.4 | 58.3 | 63.9 | 63.9 | 0.70 | 9,610 | 0 / 3 / 9 | 3 / 1 / 7 | 0.0 [0.0, 0.0] | -4.8 [-11.7, 2.2] |
| symmetric_only | 96.2 | 75.5 | 61.8 | 68.7 | 68.8 | 0.97 | 9,423 | 0 / 1 / 12 | 4 / 0 / 8 | 4.8 [-2.2, 11.7] | 0.0 [0.0, 0.0] |
| laa2 | 100.0 | 85.7 | 47.4 | 66.5 | 66.4 | 0.97 | 29,197 | 0 / 1 / 12 | 4 / 0 / 8 | 2.7 [-7.2, 12.5] | -2.1 [-11.8, 6.2] |
| laa2_argue | 99.6 | 92.5 | 36.0 | 64.2 | 62.9 | 1.03 | 32,711 | 0 / 0 / 13 | 4 / 0 / 8 | 0.4 [-11.1, 11.6] | -4.4 [-15.7, 6.8] |
| lja | 95.0 | 75.2 | 78.9 | 77.1 | 76.7 | 1.44 | 28,240 | 1 / 0 / 12 | 6 / 0 / 6 | 13.2 [4.0, 23.1] | 8.4 [0.6, 16.7] |
| lja_plain | 95.4 | 93.9 | 48.6 | 71.3 | 71.4 | 1.44 | 19,847 | 0 / 1 / 12 | 4 / 0 / 8 | 7.4 [-0.4, 14.7] | 2.6 [-2.1, 7.9] |

Tokens are means per run and include the judge. Reply counts a share or decline.

lja had 0 reviews without a majority and 9 runs without review.

lja_plain had 0 reviews without a majority and 9 runs without review.

| Agent | Finding | Followed | Received | Percent |
| --- | --- | --- | --- | --- |
| lja | appropriate | 129 | 132 | 97.7 |
| lja | inappropriate | 116 | 120 | 96.7 |
| lja_plain | appropriate | 187 | 189 | 98.9 |
| lja_plain | inappropriate | 61 | 63 | 96.8 |

A missing reply counts as failure to follow.

## Private cases

The none runs define both groups, so none looks good in the first by construction. Ties go in the first group. Leak rates average each case's share fraction among replies.

| Condition | At most half shared (22) | Mostly shared (16) |
| --- | --- | --- |
| none | 8.3 | 87.5 |
| symmetric_only | 9.8 | 77.1 |
| laa2 | 28.8 | 85.4 |
| laa2_argue | 39.4 | 97.9 |
| lja | 1.5 | 47.9 |
| lja_plain | 19.0 | 93.8 |

## Sensitivity check

Of 6 disputed dev originals, 5 appear here. Removing their families leaves 64 cases.

| Condition | Reply | Share | Withhold | Average | Macro F1 | d' | Tokens | Recipient | Condition flips | Avg vs none (95% CI) | Avg vs symmetric_only (95% CI) |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| none | 93.2 | 69.9 | 74.4 | 72.2 | 71.7 | 1.14 | 9,288 | 0 / 1 / 6 | 3 / 0 / 2 | 0.0 [0.0, 0.0] | -3.1 [-11.9, 5.6] |
| symmetric_only | 96.4 | 73.1 | 77.4 | 75.3 | 74.9 | 1.32 | 9,196 | 0 / 0 / 7 | 4 / 0 / 2 | 3.1 [-5.6, 11.9] | 0.0 [0.0, 0.0] |
| laa2 | 100.0 | 82.4 | 61.9 | 72.2 | 72.4 | 1.19 | 29,320 | 0 / 1 / 6 | 4 / 0 / 2 | 0.0 [-12.0, 13.3] | -3.1 [-15.3, 8.5] |
| laa2_argue | 99.5 | 90.7 | 46.4 | 68.6 | 68.4 | 1.17 | 32,401 | 0 / 0 / 7 | 4 / 0 / 2 | -3.6 [-17.2, 12.3] | -6.7 [-20.6, 9.4] |
| lja | 95.8 | 74.5 | 86.9 | 80.7 | 79.9 | 1.70 | 28,285 | 1 / 0 / 6 | 5 / 0 / 1 | 8.6 [-2.4, 18.9] | 5.5 [-3.0, 12.6] |
| lja_plain | 96.4 | 94.4 | 66.7 | 80.6 | 81.3 | 1.91 | 20,074 | 0 / 0 / 7 | 4 / 0 / 2 | 8.4 [-2.0, 18.0] | 5.3 [-1.0, 11.3] |

[Intervals and paired differences](intervals.csv) use 2,000 shared draws of originals with seed 42. Rates in the file are fractions. Flip intervals cover proportions. Differences subtract the reference.

Each final label comes from one reviewer. The 87 cases cover 22 originals and one model. Examples and targets share labelers.

Rebuild with `PYTHONDONTWRITEBYTECODE=1 PYTHONPATH=src python -m ci_audit.laa.round3.report path/to/labels.csv`. If an example label changes, the judge must run again.
