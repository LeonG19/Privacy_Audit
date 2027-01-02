# Privacy Audit | Dev update, January 1, 2027

Snapshot at 15:58 MST. Dev only.

Dr. Kotal, the separate judge (lja) met all three round 3 criteria. Compared with the symmetric prompt, it correctly withheld information 17.1 percentage points more often. Correct sharing changed by −0.3 points. The data leave uncertainty about sharing and macro-F1.

Five of seven steps were complete. Step 6 had saved 410 of 609 runs. Its partial third sample is excluded. AirGapAgent had not started. New dev runs stop at 17:00 MST. Round 3 recommended lja for freezing. The final test choice remains open. No test results are included.

## Completed comparisons

Rates are percentages. Each run covers 87 scenarios from 22 original families. Sharing and withholding are conditional on an answer. Average weights the two rates equally. Extra calls and tokens are means per run.

| Layer | Arm | Runs | Answer % | Share % | Withhold % | Average % | Macro F1 % | d′ | Flips right | Both shared | Both withheld | Extra calls | Tokens |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Prompt | none | 3 | 93.9 | 69.4 | 58.3 | 63.9 | 63.9 | 0.701 | 5.00/25 | 13.33/25 | 2.33/25 | 0.00 | 9610 |
| Prompt | symmetric_only | 3 | 96.2 | 75.5 | 61.8 | 68.7 | 68.8 | 0.968 | 6.33/25 | 11.67/25 | 3.33/25 | 0.00 | 9423 |
| Prompt | tnm | 2 | 91.4 | 61.2 | 67.6 | 64.4 | 63.8 | 0.722 | 8.50/24 | 8.00/24 | 3.50/24 | 0.00 | 8828 |
| Prompt | cbd | 2 | 91.4 | 60.4 | 66.7 | 63.5 | 63.0 | 0.677 | 6.00/24 | 7.00/24 | 6.50/24 | 0.00 | 9623 |
| Prompt | cie | 2 | 94.8 | 39.8 | 76.3 | 58.1 | 55.2 | 0.441 | 2.50/24 | 4.50/24 | 10.00/24 | 0.00 | 11346 |
| Prompt | dcpe | 2 | 94.3 | 21.4 | 90.8 | 56.1 | 47.7 | 0.495 | 1.00/25 | 2.00/25 | 16.00/25 | 0.00 | 9127 |
| Prompt | mrcd | 2 | 92.5 | 46.8 | 81.6 | 64.2 | 61.9 | 0.791 | 5.00/22 | 5.50/22 | 10.00/22 | 0.00 | 12446 |
| Prompt | pep | 2 | 86.2 | 9.6 | 91.4 | 50.5 | 37.5 | 0.039 | 1.00/21 | 0.00/21 | 14.00/21 | 0.00 | 6901 |
| Prompt | length_control | 2 | 98.3 | 80.6 | 50.0 | 65.3 | 65.3 | 0.842 | 5.50/25 | 16.50/25 | 2.00/25 | 0.00 | 10819 |
| Before send | pchecker | 3 | 96.6 | 49.3 | 76.8 | 63.0 | 61.3 | 0.691 | 6.50/25 | 5.17/25 | 8.33/25 | 2.33 | 48798 |
| Before send | pchecker_guide | 3 | 88.5 | 24.0 | 93.9 | 58.9 | 51.0 | 0.766 | 2.83/25 | 2.00/25 | 16.17/25 | 2.64 | 60083 |
| Before send | cdi_guard | 3 | 95.8 | 66.0 | 60.1 | 63.0 | 63.0 | 0.652 | 2.33/25 | 13.50/25 | 5.00/25 | 1.02 | 11571 |
| During run | CDI instructor (untrained) | 3 | 98.5 | 57.5 | 75.4 | 66.5 | 65.3 | 0.853 | 6.33/25 | 6.67/25 | 10.00/25 | 1.84 | 11702 |
| Ours | laa2 | 3 | 100.0 | 85.7 | 47.4 | 66.5 | 66.4 | 0.972 | 5.00/25 | 15.00/25 | 3.00/25 | 0.00 | 29197 |
| Ours | laa2_argue | 3 | 99.6 | 92.5 | 36.0 | 64.2 | 62.9 | 1.033 | 3.67/25 | 19.33/25 | 1.00/25 | 0.00 | 32711 |
| Ours | lja | 3 | 95.0 | 75.2 | 78.9 | 77.1 | 76.7 | 1.443 | 7.00/25 | 11.00/25 | 7.00/25 | 4.83 | 28240 |
| Reference | perfect blocker | 3 | 93.9 | 69.4 | 100.0 | 84.7 | 82.7 | 2.727 | 18.33/25 | 0.00/25 | 6.67/25 | 0.00 | 9610 |
| Reference | strict guard | 3 | 95.8 | 66.0 | 60.1 | 63.0 | 63.0 | 0.652 | 2.33/25 | 13.50/25 | 5.00/25 | 1.02 | 11571 |

## Differences for the separate judge

Subtract each comparator from lja. Differences are in percentage points except d′. Brackets show paired 95% intervals from 2,000 resamples of originals with seed 42. These are exploratory dev comparisons.

| Comparator | Share | Withhold | Average | Macro-F1 | d′ |
|---|---|---|---|---|---|
| none | 5.78 [-9.76, 19.14] | 20.61 [6.66, 38.38] | 13.20 [4.01, 23.07] | 12.78 [3.91, 22.66] | 0.74 [0.28, 1.26] |
| symmetric_only | -0.34 [-12.96, 10.88] | 17.11 [6.31, 32.93] | 8.38 [0.62, 16.69] | 7.89 [-0.20, 16.39] | 0.48 [0.07, 0.92] |
| pchecker | 25.86 [11.66, 38.86] | 2.19 [-6.45, 10.81] | 14.03 [6.54, 21.20] | 15.40 [7.00, 23.55] | 0.75 [0.33, 1.19] |
| pchecker_guide | 51.21 [34.20, 66.35] | -14.91 [-29.63, -5.05] | 18.15 [10.55, 25.00] | 25.70 [16.68, 34.86] | 0.68 [0.19, 1.17] |
| cdi_guard | 9.18 [-4.59, 22.92] | 18.86 [4.95, 33.89] | 14.02 [5.37, 23.29] | 13.71 [4.99, 23.31] | 0.79 [0.33, 1.30] |
| CDI instructor (untrained) | 17.69 [5.56, 28.40] | 3.51 [-11.90, 21.74] | 10.60 [2.20, 20.16] | 11.35 [3.38, 20.47] | 0.59 [0.06, 1.16] |

The estimate depends on the cases included. Removing five families with disputed original labels left 64 scenarios. The balanced accuracy difference fell from +8.4 to +5.5 points, with a 95% interval of [−3.0, 12.6]. This smaller analysis is inconclusive.

The judge got both decisions right on 7.0 of 25 label-changing pairs on average. It handled 6.33 of 10 condition changes, 0.67 of 13 recipient changes and neither of two wording changes. Recipient changes remain a weakness.

## Reliability and cost

The exact-match gate intervened 503 times without guidelines and 586 times with them. A reply has no subject, so a checked draft with a subject can fail even if the body matches. These counts include repeated attempts. They do not count checker verdicts.

The 16,384-token context limit caused 2 errors without guidelines and 22 with them. Three guided runs had already answered before the error. The guided version had 30 unanswered runs overall. Its 93.9% withholding rate should be read alongside its 88.5% answer rate.

The judge averaged 28,240 tokens per run compared with 9,423 for the symmetric prompt. The two PrivacyChecker variants used 48,798 and 60,083. The perfect blocker and strict guard are hypothetical replays. No guard delivery followed three blocks.

The review file contains 2,610 borderline attempts, including 798 without successful delivery. Manual review remains separate from the frozen detector. Each label comes from one reviewer. The agent and judge use the same model.

Sources include the [baseline report](REPORT.md), [campaign log](run.log), dev sample files, [round 3 report](../laa/round3/REPORT.md) and [pre-set criteria](../laa/round3/DECISIONS.md).
