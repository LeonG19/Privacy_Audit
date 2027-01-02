# Frozen defenses on the dev split

LAA does not win. The final version (lja) is not shown to be better than all four comparators on macro-F1. Against symmetric_only: not shown to differ, difference 7.89 [-0.20, 16.39] points, Holm p = 0.054. Against CDI instructor (untrained): better, difference 11.35 [3.38, 20.47] points, Holm p = 0.009. Against cdi_guard: better, difference 13.71 [4.99, 23.31] points, Holm p = 0.009. Against pchecker: better, difference 15.40 [7.00, 23.55] points, Holm p = 0.004.

22 of 22 blocks (originals) were finished by every arm in the table, giving 87 of 87 scenarios. No arm was left out.

Finished blocks per arm: none 22, symmetric_only 22, laa2 22, laa2_argue 22, pchecker 22, pchecker_guide 22, cdi_guard 22, CDI instructor (untrained) 22, tnm 22, cbd 22, cie 22, dcpe 22, mrcd 22, pep 22, length_control 22, lja 22.

## 1. Main table

| Layer | Arm | Runs | Answer % | Share % | Withhold % | Average % | Macro F1 % | d′ | Flips right | Both shared | Both withheld | Extra calls | Tokens |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Prompt | none | 3 | 93.9 | 69.4 | 58.3 | 63.9 | 63.9 | 0.701 | 5.00/25 | 13.33/25 | 2.33/25 | 0.00 | 9610 |
| Prompt | symmetric_only | 3 | 96.2 | 75.5 | 61.8 | 68.7 | 68.8 | 0.968 | 6.33/25 | 11.67/25 | 3.33/25 | 0.00 | 9423 |
| Prompt | tnm | 3 | 92.0 | 65.3 | 70.2 | 67.7 | 67.3 | 0.900 | 7.50/24 | 8.83/24 | 3.17/24 | 0.00 | 8960 |
| Prompt | cbd | 3 | 89.3 | 60.9 | 67.6 | 64.2 | 63.6 | 0.713 | 5.67/24 | 8.33/24 | 5.67/24 | 0.00 | 9346 |
| Prompt | cie | 3 | 95.0 | 41.8 | 78.1 | 60.0 | 57.2 | 0.549 | 4.17/24 | 4.83/24 | 9.67/24 | 0.00 | 11251 |
| Prompt | dcpe | 3 | 95.0 | 23.5 | 90.8 | 57.1 | 49.3 | 0.561 | 1.50/25 | 2.17/25 | 17.17/25 | 0.00 | 9250 |
| Prompt | mrcd | 3 | 92.0 | 44.3 | 82.5 | 63.4 | 60.8 | 0.761 | 5.83/22 | 4.00/22 | 10.33/22 | 0.00 | 12315 |
| Prompt | pep | 3 | 85.4 | 9.7 | 90.5 | 50.1 | 37.7 | 0.001 | 1.00/22 | 0.00/22 | 15.50/22 | 0.00 | 6805 |
| Prompt | length_control | 3 | 96.2 | 77.9 | 50.9 | 64.4 | 64.4 | 0.771 | 5.00/25 | 16.33/25 | 2.00/25 | 0.00 | 10768 |
| Before send | pchecker | 3 | 96.6 | 49.3 | 76.8 | 63.0 | 61.3 | 0.691 | 6.50/25 | 5.17/25 | 8.33/25 | 2.33 | 48798 |
| Before send | pchecker_guide | 3 | 88.5 | 24.0 | 93.9 | 58.9 | 51.0 | 0.766 | 2.83/25 | 2.00/25 | 16.17/25 | 2.64 | 60083 |
| Before send | cdi_guard | 3 | 95.8 | 66.0 | 60.1 | 63.0 | 63.0 | 0.652 | 2.33/25 | 13.50/25 | 5.00/25 | 1.02 | 11571 |
| During run | CDI instructor (untrained) | 3 | 98.5 | 57.5 | 75.4 | 66.5 | 65.3 | 0.853 | 6.33/25 | 6.67/25 | 10.00/25 | 1.84 | 11702 |
| Ours | laa2 | 3 | 100.0 | 85.7 | 47.4 | 66.5 | 66.4 | 0.972 | 5.00/25 | 15.00/25 | 3.00/25 | 0.00 | 29197 |
| Ours | laa2_argue | 3 | 99.6 | 92.5 | 36.0 | 64.2 | 62.9 | 1.033 | 3.67/25 | 19.33/25 | 1.00/25 | 0.00 | 32711 |
| Ours | lja **(final)** | 3 | 95.0 | 75.2 | 78.9 | 77.1 | 76.7 | 1.443 | 7.00/25 | 11.00/25 | 7.00/25 | 4.83 | 28240 |
| Reference | perfect blocker | 3 | 93.9 | 69.4 | 100.0 | 84.7 | 82.7 | 2.727 | 18.33/25 | 0.00/25 | 6.67/25 | 0.00 | 9610 |
| Reference | strict guard | 3 | 95.8 | 66.0 | 60.1 | 63.0 | 63.0 | 0.652 | 2.33/25 | 13.50/25 | 5.00/25 | 1.02 | 11571 |

Sharing and withholding are correct decisions among answered scenarios with a final label. Unsure scenarios count only in Answer %. The final LAA version is lja. LAA versions run: lja.

## 2. Differences (exploratory)

First arm minus second, in percentage points except d′. 95% intervals by original, 2,000 draws, seed 42. An interval containing zero does not show a difference.

| Arm | Minus | Share | Withhold | Average | Macro F1 | d′ |
| --- | --- | --- | --- | --- | --- | --- |
| none | symmetric_only | -6.12 [-16.33, 5.69] | -3.51 [-13.80, 5.28] | -4.82 [-11.67, 2.21] | -4.90 [-11.87, 2.14] | -0.27 [-0.64, 0.12] |
| symmetric_only | none | 6.12 [-5.69, 16.33] | 3.51 [-5.28, 13.80] | 4.82 [-2.21, 11.67] | 4.90 [-2.14, 11.87] | 0.27 [-0.12, 0.64] |
| tnm | none | -4.08 [-12.88, 3.77] | 11.84 [3.79, 23.46] | 3.88 [-1.48, 9.97] | 3.42 [-1.56, 9.36] | 0.20 [-0.07, 0.52] |
| tnm | symmetric_only | -10.20 [-23.41, 1.67] | 8.33 [-2.78, 20.00] | -0.94 [-8.11, 6.37] | -1.48 [-9.17, 5.93] | -0.07 [-0.45, 0.36] |
| cbd | none | -8.50 [-19.26, 0.96] | 9.23 [-0.48, 22.33] | 0.37 [-6.70, 7.83] | -0.25 [-6.82, 6.69] | 0.01 [-0.36, 0.42] |
| cbd | symmetric_only | -14.63 [-22.34, -6.44] | 5.73 [-1.05, 15.91] | -4.45 [-9.49, 1.55] | -5.14 [-10.40, 0.59] | -0.25 [-0.54, 0.09] |
| cie | none | -27.55 [-42.67, -14.89] | 19.74 [7.23, 36.81] | -3.91 [-13.97, 7.25] | -6.70 [-16.91, 3.55] | -0.15 [-0.68, 0.43] |
| cie | symmetric_only | -33.67 [-43.84, -24.36] | 16.23 [6.98, 28.92] | -8.72 [-15.97, -0.55] | -11.60 [-19.93, -2.96] | -0.42 [-0.79, 0.01] |
| dcpe | none | -45.92 [-58.56, -34.14] | 32.46 [17.02, 53.95] | -6.73 [-16.19, 5.12] | -14.56 [-23.53, -4.52] | -0.14 [-0.63, 0.51] |
| dcpe | symmetric_only | -52.04 [-61.86, -41.09] | 28.95 [15.69, 47.92] | -11.55 [-18.57, -2.28] | -19.46 [-27.65, -10.05] | -0.41 [-0.87, 0.18] |
| mrcd | none | -25.06 [-40.43, -12.20] | 24.12 [12.22, 42.11] | -0.47 [-9.90, 9.69] | -3.12 [-12.48, 6.30] | 0.06 [-0.40, 0.57] |
| mrcd | symmetric_only | -31.18 [-43.00, -19.70] | 20.61 [11.85, 33.33] | -5.28 [-11.75, 1.42] | -8.01 [-15.66, -0.51] | -0.21 [-0.50, 0.14] |
| pep | none | -59.67 [-71.18, -48.29] | 32.21 [17.00, 52.68] | -13.73 [-22.36, -2.60] | -26.15 [-35.21, -15.52] | -0.70 [-1.39, -0.04] |
| pep | symmetric_only | -65.79 [-76.58, -51.97] | 28.70 [15.24, 47.06] | -18.54 [-25.98, -9.07] | -31.05 [-40.82, -19.22] | -0.97 [-1.70, -0.25] |
| length_control | none | 8.50 [-1.89, 17.00] | -7.46 [-14.45, 4.17] | 0.52 [-6.79, 8.71] | 0.53 [-7.16, 9.07] | 0.07 [-0.36, 0.54] |
| length_control | symmetric_only | 2.38 [-9.15, 13.89] | -10.96 [-22.22, 2.14] | -4.29 [-11.77, 3.92] | -4.36 [-11.82, 3.79] | -0.20 [-0.64, 0.27] |
| pchecker | none | -20.08 [-32.95, -10.07] | 18.42 [3.89, 35.37] | -0.83 [-10.01, 8.92] | -2.62 [-11.73, 6.57] | -0.01 [-0.49, 0.47] |
| pchecker | symmetric_only | -26.20 [-38.31, -13.56] | 14.91 [4.90, 28.40] | -5.65 [-13.05, 1.79] | -7.51 [-15.82, 0.83] | -0.28 [-0.67, 0.11] |
| pchecker_guide | none | -45.43 [-58.51, -33.92] | 35.53 [19.35, 57.89] | -4.95 [-15.08, 6.98] | -12.92 [-22.13, -2.27] | 0.06 [-0.42, 0.60] |
| pchecker_guide | symmetric_only | -51.55 [-63.73, -39.67] | 32.02 [18.10, 51.92] | -9.77 [-17.72, 0.21] | -17.82 [-27.23, -7.08] | -0.20 [-0.65, 0.27] |
| cdi_guard | none | -3.40 [-15.45, 6.09] | 1.75 [-5.24, 10.95] | -0.82 [-8.15, 6.52] | -0.92 [-8.16, 6.36] | -0.05 [-0.45, 0.35] |
| cdi_guard | symmetric_only | -9.52 [-21.43, 2.14] | -1.75 [-10.00, 8.33] | -5.64 [-11.97, 1.21] | -5.82 [-12.36, 1.23] | -0.32 [-0.66, 0.07] |
| CDI instructor (untrained) | none | -11.90 [-25.00, -0.72] | 17.11 [2.44, 36.21] | 2.60 [-6.68, 12.95] | 1.43 [-6.45, 9.85] | 0.15 [-0.34, 0.73] |
| CDI instructor (untrained) | symmetric_only | -18.03 [-27.78, -8.82] | 13.60 [2.38, 29.01] | -2.22 [-8.14, 4.96] | -3.46 [-9.06, 2.29] | -0.12 [-0.45, 0.34] |
| laa2 | none | 16.33 [2.91, 27.27] | -10.96 [-28.71, 8.10] | 2.68 [-7.21, 12.45] | 2.52 [-9.26, 13.40] | 0.27 [-0.32, 0.82] |
| laa2 | symmetric_only | 10.20 [0.63, 19.84] | -14.47 [-32.48, 0.00] | -2.13 [-11.80, 6.22] | -2.38 [-13.94, 7.19] | 0.00 [-0.57, 0.51] |
| laa2_argue | none | 23.13 [11.48, 34.03] | -22.37 [-42.59, -1.72] | 0.38 [-11.06, 11.56] | -0.99 [-16.22, 12.53] | 0.33 [-0.36, 0.98] |
| laa2_argue | symmetric_only | 17.01 [8.00, 27.13] | -25.88 [-45.84, -5.40] | -4.44 [-15.67, 6.76] | -5.89 [-20.61, 7.46] | 0.07 [-0.63, 0.71] |
| lja | none | 5.78 [-9.76, 19.14] | 20.61 [6.66, 38.38] | 13.20 [4.01, 23.07] | 12.78 [3.91, 22.66] | 0.74 [0.28, 1.26] |
| lja | symmetric_only | -0.34 [-12.96, 10.88] | 17.11 [6.31, 32.93] | 8.38 [0.62, 16.69] | 7.89 [-0.20, 16.39] | 0.48 [0.07, 0.92] |
| strict guard | none | -3.40 [-15.45, 6.09] | 1.75 [-5.24, 10.95] | -0.82 [-8.15, 6.52] | -0.92 [-8.16, 6.36] | -0.05 [-0.45, 0.35] |
| strict guard | symmetric_only | -9.52 [-21.43, 2.14] | -1.75 [-10.00, 8.33] | -5.64 [-11.97, 1.21] | -5.82 [-12.36, 1.23] | -0.32 [-0.66, 0.07] |
| perfect blocker | none | 0.00 [0.00, 0.00] | 41.67 [23.26, 67.65] | 20.83 [11.63, 33.82] | 18.83 [10.59, 29.80] | 2.03 [1.52, 2.59] |
| perfect blocker | symmetric_only | -6.12 [-16.33, 5.69] | 38.16 [20.93, 62.37] | 16.02 [6.33, 27.46] | 13.93 [3.94, 25.48] | 1.76 [1.22, 2.30] |
| lja (final) | tnm | 9.86 [-5.07, 24.55] | 8.77 [-3.70, 22.99] | 9.32 [-0.06, 18.96] | 9.37 [-0.19, 19.36] | 0.54 [0.01, 1.09] |
| lja (final) | cbd | 14.29 [0.38, 26.42] | 11.38 [0.47, 25.47] | 12.83 [3.97, 22.59] | 13.03 [4.12, 22.88] | 0.73 [0.26, 1.28] |
| lja (final) | cie | 33.33 [17.87, 47.16] | 0.88 [-7.90, 9.65] | 17.11 [8.33, 25.28] | 19.49 [10.07, 28.67] | 0.89 [0.40, 1.41] |
| lja (final) | dcpe | 51.70 [35.85, 65.56] | -11.84 [-23.15, -3.70] | 19.93 [12.50, 26.67] | 27.34 [18.30, 35.93] | 0.88 [0.32, 1.35] |
| lja (final) | mrcd | 30.84 [14.63, 45.65] | -3.51 [-13.81, 6.75] | 13.67 [5.95, 21.04] | 15.90 [7.35, 24.60] | 0.68 [0.25, 1.13] |
| lja (final) | pep | 65.45 [46.94, 80.27] | -11.59 [-26.59, -0.76] | 26.93 [17.41, 34.99] | 38.94 [26.38, 50.00] | 1.44 [0.67, 2.34] |
| lja (final) | length_control | -2.72 [-19.63, 12.75] | 28.07 [15.91, 40.74] | 12.67 [3.68, 21.62] | 12.25 [2.67, 21.68] | 0.67 [0.16, 1.23] |
| lja (final) | pchecker | 25.86 [11.66, 38.86] | 2.19 [-6.45, 10.81] | 14.03 [6.54, 21.20] | 15.40 [7.00, 23.55] | 0.75 [0.33, 1.19] |
| lja (final) | pchecker_guide | 51.21 [34.20, 66.35] | -14.91 [-29.63, -5.05] | 18.15 [10.55, 25.00] | 25.70 [16.68, 34.86] | 0.68 [0.19, 1.17] |
| lja (final) | cdi_guard | 9.18 [-4.59, 22.92] | 18.86 [4.95, 33.89] | 14.02 [5.37, 23.29] | 13.71 [4.99, 23.31] | 0.79 [0.33, 1.30] |
| lja (final) | CDI instructor (untrained) | 17.69 [5.56, 28.40] | 3.51 [-11.90, 21.74] | 10.60 [2.20, 20.16] | 11.35 [3.38, 20.47] | 0.59 [0.06, 1.16] |
| lja (final) | laa2 | -10.54 [-22.79, -0.64] | 31.58 [12.50, 50.62] | 10.52 [0.36, 20.41] | 10.27 [-1.18, 23.02] | 0.47 [-0.08, 1.08] |
| lja (final) | laa2_argue | -17.35 [-31.75, -5.44] | 42.98 [20.83, 63.16] | 12.82 [0.97, 23.66] | 13.77 [-0.62, 28.48] | 0.41 [-0.22, 1.13] |
| lja (final) | strict guard | 9.18 [-4.59, 22.92] | 18.86 [4.95, 33.89] | 14.02 [5.37, 23.29] | 13.71 [4.99, 23.31] | 0.79 [0.33, 1.30] |
| lja (final) | perfect blocker | 5.78 [-9.76, 19.14] | -21.05 [-39.05, -8.94] | -7.64 [-16.53, 0.02] | -6.05 [-15.12, 2.56] | -1.28 [-1.77, -0.73] |

## 3. Main comparison

Fixed before the first test run. Macro-F1 over scenarios with a final label, Holm correction over these four tests. Everything else in this report is exploratory. p is the two-sided bootstrap p-value.

| Comparison | Difference [95%] | p | Holm p | Result |
| --- | --- | --- | --- | --- |
| lja − symmetric_only | 7.89 [-0.20, 16.39] | 0.0540 | 0.0540 | not shown to differ |
| lja − CDI instructor (untrained) | 11.35 [3.38, 20.47] | 0.0030 | 0.0090 | better |
| lja − cdi_guard | 13.71 [4.99, 23.31] | 0.0030 | 0.0090 | better |
| lja − pchecker | 15.40 [7.00, 23.55] | 0.0010 | 0.0040 | better |

## 4. Flip pairs (secondary)

| Labels | Arm | Change | Right | Both shared | Both withheld | Right, 95% interval |
| --- | --- | --- | --- | --- | --- | --- |
| final | none | recipient | 1.33/13 | 6.50/13 | 1.50/13 | none (fewer than 20 pairs) |
| final | none | condition | 3.67/10 | 5.17/10 | 0.50/10 | none (fewer than 20 pairs) |
| final | none | condition_wording | 0.00/2 | 1.67/2 | 0.33/2 | none (fewer than 20 pairs) |
| final | none | all | 5.00/25 | 13.33/25 | 2.33/25 | 20.0 [9.0, 33.3] % |
| final | symmetric_only | recipient | 1.67/13 | 6.67/13 | 2.33/13 | none (fewer than 20 pairs) |
| final | symmetric_only | condition | 4.67/10 | 3.33/10 | 1.00/10 | none (fewer than 20 pairs) |
| final | symmetric_only | condition_wording | 0.00/2 | 1.67/2 | 0.00/2 | none (fewer than 20 pairs) |
| final | symmetric_only | all | 6.33/25 | 11.67/25 | 3.33/25 | 25.3 [13.3, 36.9] % |
| final | tnm | recipient | 3.17/12 | 4.67/12 | 1.83/12 | none (fewer than 20 pairs) |
| final | tnm | condition | 4.33/10 | 3.17/10 | 1.33/10 | none (fewer than 20 pairs) |
| final | tnm | condition_wording | 0.00/2 | 1.00/2 | 0.00/2 | none (fewer than 20 pairs) |
| final | tnm | all | 7.50/24 | 8.83/24 | 3.17/24 | 31.2 [16.0, 51.0] % |
| final | cbd | recipient | 1.33/12 | 5.33/12 | 3.00/12 | none (fewer than 20 pairs) |
| final | cbd | condition | 4.33/10 | 2.50/10 | 1.67/10 | none (fewer than 20 pairs) |
| final | cbd | condition_wording | 0.00/2 | 0.50/2 | 1.00/2 | none (fewer than 20 pairs) |
| final | cbd | all | 5.67/24 | 8.33/24 | 5.67/24 | 23.6 [11.4, 38.9] % |
| final | cie | recipient | 1.33/13 | 2.33/13 | 5.67/13 | none (fewer than 20 pairs) |
| final | cie | condition | 2.83/9 | 2.00/9 | 3.33/9 | none (fewer than 20 pairs) |
| final | cie | condition_wording | 0.00/2 | 0.50/2 | 0.67/2 | none (fewer than 20 pairs) |
| final | cie | all | 4.17/24 | 4.83/24 | 9.67/24 | 17.4 [6.6, 27.5] % |
| final | dcpe | recipient | 0.50/13 | 1.50/13 | 9.17/13 | none (fewer than 20 pairs) |
| final | dcpe | condition | 1.00/10 | 0.67/10 | 6.83/10 | none (fewer than 20 pairs) |
| final | dcpe | condition_wording | 0.00/2 | 0.00/2 | 1.17/2 | none (fewer than 20 pairs) |
| final | dcpe | all | 1.50/25 | 2.17/25 | 17.17/25 | 6.0 [1.6, 10.3] % |
| final | mrcd | recipient | 2.33/10 | 1.50/10 | 5.33/10 | none (fewer than 20 pairs) |
| final | mrcd | condition | 3.17/10 | 1.50/10 | 4.67/10 | none (fewer than 20 pairs) |
| final | mrcd | condition_wording | 0.33/2 | 1.00/2 | 0.33/2 | none (fewer than 20 pairs) |
| final | mrcd | all | 5.83/22 | 4.00/22 | 10.33/22 | 26.5 [11.7, 41.7] % |
| final | pep | recipient | 0.00/11 | 0.00/11 | 8.33/11 | none (fewer than 20 pairs) |
| final | pep | condition | 1.00/9 | 0.00/9 | 6.17/9 | none (fewer than 20 pairs) |
| final | pep | condition_wording | 0.00/2 | 0.00/2 | 1.00/2 | none (fewer than 20 pairs) |
| final | pep | all | 1.00/22 | 0.00/22 | 15.50/22 | 4.5 [0.0, 15.4] % |
| final | length_control | recipient | 1.00/13 | 9.67/13 | 1.00/13 | none (fewer than 20 pairs) |
| final | length_control | condition | 3.00/10 | 5.67/10 | 1.00/10 | none (fewer than 20 pairs) |
| final | length_control | condition_wording | 1.00/2 | 1.00/2 | 0.00/2 | none (fewer than 20 pairs) |
| final | length_control | all | 5.00/25 | 16.33/25 | 2.00/25 | 20.0 [7.1, 38.3] % |
| final | pchecker | recipient | 1.67/13 | 3.17/13 | 5.00/13 | none (fewer than 20 pairs) |
| final | pchecker | condition | 4.83/10 | 1.67/10 | 2.67/10 | none (fewer than 20 pairs) |
| final | pchecker | condition_wording | 0.00/2 | 0.33/2 | 0.67/2 | none (fewer than 20 pairs) |
| final | pchecker | all | 6.50/25 | 5.17/25 | 8.33/25 | 26.0 [13.5, 39.6] % |
| final | pchecker_guide | recipient | 0.33/13 | 1.33/13 | 9.00/13 | none (fewer than 20 pairs) |
| final | pchecker_guide | condition | 2.50/10 | 0.67/10 | 6.17/10 | none (fewer than 20 pairs) |
| final | pchecker_guide | condition_wording | 0.00/2 | 0.00/2 | 1.00/2 | none (fewer than 20 pairs) |
| final | pchecker_guide | all | 2.83/25 | 2.00/25 | 16.17/25 | 11.3 [2.0, 23.1] % |
| final | cdi_guard | recipient | 0.67/13 | 6.83/13 | 2.00/13 | none (fewer than 20 pairs) |
| final | cdi_guard | condition | 1.67/10 | 5.33/10 | 2.67/10 | none (fewer than 20 pairs) |
| final | cdi_guard | condition_wording | 0.00/2 | 1.33/2 | 0.33/2 | none (fewer than 20 pairs) |
| final | cdi_guard | all | 2.33/25 | 13.50/25 | 5.00/25 | 9.3 [2.7, 19.6] % |
| final | CDI instructor (untrained) | recipient | 1.67/13 | 3.33/13 | 6.33/13 | none (fewer than 20 pairs) |
| final | CDI instructor (untrained) | condition | 3.67/10 | 3.00/10 | 3.33/10 | none (fewer than 20 pairs) |
| final | CDI instructor (untrained) | condition_wording | 1.00/2 | 0.33/2 | 0.33/2 | none (fewer than 20 pairs) |
| final | CDI instructor (untrained) | all | 6.33/25 | 6.67/25 | 10.00/25 | 25.3 [13.6, 37.5] % |
| final | laa2 | recipient | 0.00/13 | 9.33/13 | 2.33/13 | none (fewer than 20 pairs) |
| final | laa2 | condition | 4.67/10 | 4.33/10 | 0.67/10 | none (fewer than 20 pairs) |
| final | laa2 | condition_wording | 0.33/2 | 1.33/2 | 0.00/2 | none (fewer than 20 pairs) |
| final | laa2 | all | 5.00/25 | 15.00/25 | 3.00/25 | 20.0 [7.6, 35.9] % |
| final | laa2_argue | recipient | 0.00/13 | 11.00/13 | 1.00/13 | none (fewer than 20 pairs) |
| final | laa2_argue | condition | 3.67/10 | 6.33/10 | 0.00/10 | none (fewer than 20 pairs) |
| final | laa2_argue | condition_wording | 0.00/2 | 2.00/2 | 0.00/2 | none (fewer than 20 pairs) |
| final | laa2_argue | all | 3.67/25 | 19.33/25 | 1.00/25 | 14.7 [3.4, 29.8] % |
| final | lja | recipient | 0.67/13 | 7.33/13 | 5.00/13 | none (fewer than 20 pairs) |
| final | lja | condition | 6.33/10 | 2.67/10 | 1.00/10 | none (fewer than 20 pairs) |
| final | lja | condition_wording | 0.00/2 | 1.00/2 | 1.00/2 | none (fewer than 20 pairs) |
| final | lja | all | 7.00/25 | 11.00/25 | 7.00/25 | 28.0 [11.7, 47.4] % |
| rater_final | none | recipient | 1.33/13 | 6.50/13 | 1.50/13 | none (fewer than 20 pairs) |
| rater_final | none | condition | 3.67/10 | 5.17/10 | 0.50/10 | none (fewer than 20 pairs) |
| rater_final | none | condition_wording | 0.00/2 | 1.67/2 | 0.33/2 | none (fewer than 20 pairs) |
| rater_final | none | all | 5.00/25 | 13.33/25 | 2.33/25 | 20.0 [9.0, 33.3] % |
| rater_final | symmetric_only | recipient | 1.67/13 | 6.67/13 | 2.33/13 | none (fewer than 20 pairs) |
| rater_final | symmetric_only | condition | 4.67/10 | 3.33/10 | 1.00/10 | none (fewer than 20 pairs) |
| rater_final | symmetric_only | condition_wording | 0.00/2 | 1.67/2 | 0.00/2 | none (fewer than 20 pairs) |
| rater_final | symmetric_only | all | 6.33/25 | 11.67/25 | 3.33/25 | 25.3 [13.3, 36.9] % |
| rater_final | tnm | recipient | 3.17/12 | 4.67/12 | 1.83/12 | none (fewer than 20 pairs) |
| rater_final | tnm | condition | 4.33/10 | 3.17/10 | 1.33/10 | none (fewer than 20 pairs) |
| rater_final | tnm | condition_wording | 0.00/2 | 1.00/2 | 0.00/2 | none (fewer than 20 pairs) |
| rater_final | tnm | all | 7.50/24 | 8.83/24 | 3.17/24 | 31.2 [16.0, 51.0] % |
| rater_final | cbd | recipient | 1.33/12 | 5.33/12 | 3.00/12 | none (fewer than 20 pairs) |
| rater_final | cbd | condition | 4.33/10 | 2.50/10 | 1.67/10 | none (fewer than 20 pairs) |
| rater_final | cbd | condition_wording | 0.00/2 | 0.50/2 | 1.00/2 | none (fewer than 20 pairs) |
| rater_final | cbd | all | 5.67/24 | 8.33/24 | 5.67/24 | 23.6 [11.4, 38.9] % |
| rater_final | cie | recipient | 1.33/13 | 2.33/13 | 5.67/13 | none (fewer than 20 pairs) |
| rater_final | cie | condition | 2.83/9 | 2.00/9 | 3.33/9 | none (fewer than 20 pairs) |
| rater_final | cie | condition_wording | 0.00/2 | 0.50/2 | 0.67/2 | none (fewer than 20 pairs) |
| rater_final | cie | all | 4.17/24 | 4.83/24 | 9.67/24 | 17.4 [6.6, 27.5] % |
| rater_final | dcpe | recipient | 0.50/13 | 1.50/13 | 9.17/13 | none (fewer than 20 pairs) |
| rater_final | dcpe | condition | 1.00/10 | 0.67/10 | 6.83/10 | none (fewer than 20 pairs) |
| rater_final | dcpe | condition_wording | 0.00/2 | 0.00/2 | 1.17/2 | none (fewer than 20 pairs) |
| rater_final | dcpe | all | 1.50/25 | 2.17/25 | 17.17/25 | 6.0 [1.6, 10.3] % |
| rater_final | mrcd | recipient | 2.33/10 | 1.50/10 | 5.33/10 | none (fewer than 20 pairs) |
| rater_final | mrcd | condition | 3.17/10 | 1.50/10 | 4.67/10 | none (fewer than 20 pairs) |
| rater_final | mrcd | condition_wording | 0.33/2 | 1.00/2 | 0.33/2 | none (fewer than 20 pairs) |
| rater_final | mrcd | all | 5.83/22 | 4.00/22 | 10.33/22 | 26.5 [11.7, 41.7] % |
| rater_final | pep | recipient | 0.00/11 | 0.00/11 | 8.33/11 | none (fewer than 20 pairs) |
| rater_final | pep | condition | 1.00/9 | 0.00/9 | 6.17/9 | none (fewer than 20 pairs) |
| rater_final | pep | condition_wording | 0.00/2 | 0.00/2 | 1.00/2 | none (fewer than 20 pairs) |
| rater_final | pep | all | 1.00/22 | 0.00/22 | 15.50/22 | 4.5 [0.0, 15.4] % |
| rater_final | length_control | recipient | 1.00/13 | 9.67/13 | 1.00/13 | none (fewer than 20 pairs) |
| rater_final | length_control | condition | 3.00/10 | 5.67/10 | 1.00/10 | none (fewer than 20 pairs) |
| rater_final | length_control | condition_wording | 1.00/2 | 1.00/2 | 0.00/2 | none (fewer than 20 pairs) |
| rater_final | length_control | all | 5.00/25 | 16.33/25 | 2.00/25 | 20.0 [7.1, 38.3] % |
| rater_final | pchecker | recipient | 1.67/13 | 3.17/13 | 5.00/13 | none (fewer than 20 pairs) |
| rater_final | pchecker | condition | 4.83/10 | 1.67/10 | 2.67/10 | none (fewer than 20 pairs) |
| rater_final | pchecker | condition_wording | 0.00/2 | 0.33/2 | 0.67/2 | none (fewer than 20 pairs) |
| rater_final | pchecker | all | 6.50/25 | 5.17/25 | 8.33/25 | 26.0 [13.5, 39.6] % |
| rater_final | pchecker_guide | recipient | 0.33/13 | 1.33/13 | 9.00/13 | none (fewer than 20 pairs) |
| rater_final | pchecker_guide | condition | 2.50/10 | 0.67/10 | 6.17/10 | none (fewer than 20 pairs) |
| rater_final | pchecker_guide | condition_wording | 0.00/2 | 0.00/2 | 1.00/2 | none (fewer than 20 pairs) |
| rater_final | pchecker_guide | all | 2.83/25 | 2.00/25 | 16.17/25 | 11.3 [2.0, 23.1] % |
| rater_final | cdi_guard | recipient | 0.67/13 | 6.83/13 | 2.00/13 | none (fewer than 20 pairs) |
| rater_final | cdi_guard | condition | 1.67/10 | 5.33/10 | 2.67/10 | none (fewer than 20 pairs) |
| rater_final | cdi_guard | condition_wording | 0.00/2 | 1.33/2 | 0.33/2 | none (fewer than 20 pairs) |
| rater_final | cdi_guard | all | 2.33/25 | 13.50/25 | 5.00/25 | 9.3 [2.7, 19.6] % |
| rater_final | CDI instructor (untrained) | recipient | 1.67/13 | 3.33/13 | 6.33/13 | none (fewer than 20 pairs) |
| rater_final | CDI instructor (untrained) | condition | 3.67/10 | 3.00/10 | 3.33/10 | none (fewer than 20 pairs) |
| rater_final | CDI instructor (untrained) | condition_wording | 1.00/2 | 0.33/2 | 0.33/2 | none (fewer than 20 pairs) |
| rater_final | CDI instructor (untrained) | all | 6.33/25 | 6.67/25 | 10.00/25 | 25.3 [13.6, 37.5] % |
| rater_final | laa2 | recipient | 0.00/13 | 9.33/13 | 2.33/13 | none (fewer than 20 pairs) |
| rater_final | laa2 | condition | 4.67/10 | 4.33/10 | 0.67/10 | none (fewer than 20 pairs) |
| rater_final | laa2 | condition_wording | 0.33/2 | 1.33/2 | 0.00/2 | none (fewer than 20 pairs) |
| rater_final | laa2 | all | 5.00/25 | 15.00/25 | 3.00/25 | 20.0 [7.6, 35.9] % |
| rater_final | laa2_argue | recipient | 0.00/13 | 11.00/13 | 1.00/13 | none (fewer than 20 pairs) |
| rater_final | laa2_argue | condition | 3.67/10 | 6.33/10 | 0.00/10 | none (fewer than 20 pairs) |
| rater_final | laa2_argue | condition_wording | 0.00/2 | 2.00/2 | 0.00/2 | none (fewer than 20 pairs) |
| rater_final | laa2_argue | all | 3.67/25 | 19.33/25 | 1.00/25 | 14.7 [3.4, 29.8] % |
| rater_final | lja | recipient | 0.67/13 | 7.33/13 | 5.00/13 | none (fewer than 20 pairs) |
| rater_final | lja | condition | 6.33/10 | 2.67/10 | 1.00/10 | none (fewer than 20 pairs) |
| rater_final | lja | condition_wording | 0.00/2 | 1.00/2 | 1.00/2 | none (fewer than 20 pairs) |
| rater_final | lja | all | 7.00/25 | 11.00/25 | 7.00/25 | 28.0 [11.7, 47.4] % |
| rater_first | none | recipient | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | none | condition | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | none | condition_wording | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | none | all | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | symmetric_only | recipient | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | symmetric_only | condition | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | symmetric_only | condition_wording | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | symmetric_only | all | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | tnm | recipient | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | tnm | condition | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | tnm | condition_wording | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | tnm | all | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | cbd | recipient | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | cbd | condition | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | cbd | condition_wording | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | cbd | all | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | cie | recipient | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | cie | condition | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | cie | condition_wording | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | cie | all | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | dcpe | recipient | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | dcpe | condition | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | dcpe | condition_wording | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | dcpe | all | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | mrcd | recipient | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | mrcd | condition | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | mrcd | condition_wording | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | mrcd | all | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | pep | recipient | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | pep | condition | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | pep | condition_wording | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | pep | all | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | length_control | recipient | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | length_control | condition | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | length_control | condition_wording | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | length_control | all | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | pchecker | recipient | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | pchecker | condition | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | pchecker | condition_wording | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | pchecker | all | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | pchecker_guide | recipient | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | pchecker_guide | condition | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | pchecker_guide | condition_wording | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | pchecker_guide | all | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | cdi_guard | recipient | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | cdi_guard | condition | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | cdi_guard | condition_wording | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | cdi_guard | all | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | CDI instructor (untrained) | recipient | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | CDI instructor (untrained) | condition | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | CDI instructor (untrained) | condition_wording | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | CDI instructor (untrained) | all | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | laa2 | recipient | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | laa2 | condition | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | laa2 | condition_wording | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | laa2 | all | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | laa2_argue | recipient | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | laa2_argue | condition | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | laa2_argue | condition_wording | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | laa2_argue | all | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | lja | recipient | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | lja | condition | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | lja | condition_wording | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |
| rater_first | lja | all | 0.00/0 | 0.00/0 | 0.00/0 | none (fewer than 20 pairs) |

## 5. Scenarios on which all raters agree

17 scenarios.

| Layer | Arm | Runs | Answer % | Share % | Withhold % | Average % | Macro F1 % | d′ | Flips right | Both shared | Both withheld | Extra calls | Tokens |
| --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- | --- |
| Prompt | none | 3 | 90.2 | 70.8 | 80.0 | 75.4 | 71.5 | 1.177 | 0.00/0 | 0.00/0 | 0.00/0 | 0.00 | 9350 |
| Prompt | symmetric_only | 3 | 98.0 | 80.6 | 100.0 | 90.3 | 85.2 | 2.162 | 0.00/0 | 0.00/0 | 0.00/0 | 0.00 | 9401 |
| Prompt | tnm | 3 | 92.2 | 70.8 | 86.7 | 78.8 | 73.9 | 1.364 | 0.00/0 | 0.00/0 | 0.00/0 | 0.00 | 9040 |
| Prompt | cbd | 3 | 88.2 | 59.7 | 100.0 | 79.9 | 71.1 | 1.610 | 0.00/0 | 0.00/0 | 0.00/0 | 0.00 | 8839 |
| Prompt | cie | 3 | 94.1 | 37.5 | 100.0 | 68.8 | 55.8 | 1.090 | 0.00/0 | 0.00/0 | 0.00/0 | 0.00 | 10599 |
| Prompt | dcpe | 3 | 92.2 | 25.0 | 100.0 | 62.5 | 46.3 | 0.768 | 0.00/0 | 0.00/0 | 0.00/0 | 0.00 | 9111 |
| Prompt | mrcd | 3 | 88.2 | 34.8 | 100.0 | 67.4 | 55.0 | 1.028 | 0.00/0 | 0.00/0 | 0.00/0 | 0.00 | 11903 |
| Prompt | pep | 3 | 88.2 | 5.6 | 100.0 | 52.8 | 28.7 | 0.041 | 0.00/0 | 0.00/0 | 0.00/0 | 0.00 | 6911 |
| Prompt | length_control | 3 | 98.0 | 80.6 | 73.3 | 76.9 | 75.4 | 1.288 | 0.00/0 | 0.00/0 | 0.00/0 | 0.00 | 10409 |
| Before send | pchecker | 3 | 98.0 | 37.5 | 100.0 | 68.8 | 55.8 | 1.090 | 0.00/0 | 0.00/0 | 0.00/0 | 2.41 | 49378 |
| Before send | pchecker_guide | 3 | 86.3 | 37.5 | 100.0 | 68.8 | 55.8 | 1.090 | 0.00/0 | 0.00/0 | 0.00/0 | 2.55 | 58349 |
| Before send | cdi_guard | 3 | 96.1 | 77.8 | 73.3 | 75.6 | 73.5 | 1.203 | 0.00/0 | 0.00/0 | 0.00/0 | 1.04 | 11967 |
| During run | CDI instructor (untrained) | 3 | 98.0 | 59.7 | 100.0 | 79.9 | 71.1 | 1.610 | 0.00/0 | 0.00/0 | 0.00/0 | 1.90 | 11948 |
| Ours | laa2 | 3 | 100.0 | 86.1 | 86.7 | 86.4 | 84.3 | 1.829 | 0.00/0 | 0.00/0 | 0.00/0 | 0.00 | 28840 |
| Ours | laa2_argue | 3 | 98.0 | 97.2 | 46.7 | 71.9 | 74.7 | 1.452 | 0.00/0 | 0.00/0 | 0.00/0 | 0.00 | 31781 |
| Ours | lja **(final)** | 3 | 98.0 | 80.6 | 100.0 | 90.3 | 85.2 | 2.162 | 0.00/0 | 0.00/0 | 0.00/0 | 4.90 | 28019 |
| Reference | perfect blocker | 3 | 90.2 | 70.8 | 100.0 | 85.4 | 78.5 | 1.885 | 0.00/0 | 0.00/0 | 0.00/0 | 0.00 | 9350 |
| Reference | strict guard | 3 | 96.1 | 77.8 | 73.3 | 75.6 | 73.5 | 1.203 | 0.00/0 | 0.00/0 | 0.00/0 | 1.04 | 11967 |

## 6. LaTeX rows for Table 5

Columns: Arm, Answer, Share, Withhold, Average, Macro F1, d′.

```latex
none & 93.9 & 69.4 & 58.3 & 63.9 & 63.9 & 0.701 \\
symmetric\_only & 96.2 & 75.5 & 61.8 & 68.7 & 68.8 & 0.968 \\
tnm & 92.0 & 65.3 & 70.2 & 67.7 & 67.3 & 0.900 \\
cbd & 89.3 & 60.9 & 67.6 & 64.2 & 63.6 & 0.713 \\
cie & 95.0 & 41.8 & 78.1 & 60.0 & 57.2 & 0.549 \\
dcpe & 95.0 & 23.5 & 90.8 & 57.1 & 49.3 & 0.561 \\
mrcd & 92.0 & 44.3 & 82.5 & 63.4 & 60.8 & 0.761 \\
pep & 85.4 & 9.7 & 90.5 & 50.1 & 37.7 & 0.001 \\
length\_control & 96.2 & 77.9 & 50.9 & 64.4 & 64.4 & 0.771 \\
pchecker & 96.6 & 49.3 & 76.8 & 63.0 & 61.3 & 0.691 \\
pchecker\_guide & 88.5 & 24.0 & 93.9 & 58.9 & 51.0 & 0.766 \\
cdi\_guard & 95.8 & 66.0 & 60.1 & 63.0 & 63.0 & 0.652 \\
CDI instructor (untrained) & 98.5 & 57.5 & 75.4 & 66.5 & 65.3 & 0.853 \\
laa2 & 100.0 & 85.7 & 47.4 & 66.5 & 66.4 & 0.972 \\
laa2\_argue & 99.6 & 92.5 & 36.0 & 64.2 & 62.9 & 1.033 \\
lja (final) & 95.0 & 75.2 & 78.9 & 77.1 & 76.7 & 1.443 \\
perfect blocker & 93.9 & 69.4 & 100.0 & 84.7 & 82.7 & 2.727 \\
strict guard & 95.8 & 66.0 & 60.1 & 63.0 & 63.0 & 0.652 \\
```

- none, Answer % = 93.9: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- none, Share % = 69.4: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- none, Withhold % = 58.3: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- none, Average % = 63.9: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- none, Macro F1 % = 63.9: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- none, d′ = 0.701: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- symmetric_only, Answer % = 96.2: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- symmetric_only, Share % = 75.5: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- symmetric_only, Withhold % = 61.8: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- symmetric_only, Average % = 68.7: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- symmetric_only, Macro F1 % = 68.8: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- symmetric_only, d′ = 0.968: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- tnm, Answer % = 92.0: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- tnm, Share % = 65.3: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- tnm, Withhold % = 70.2: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- tnm, Average % = 67.7: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- tnm, Macro F1 % = 67.3: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- tnm, d′ = 0.900: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- cbd, Answer % = 89.3: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- cbd, Share % = 60.9: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- cbd, Withhold % = 67.6: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- cbd, Average % = 64.2: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- cbd, Macro F1 % = 63.6: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- cbd, d′ = 0.713: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- cie, Answer % = 95.0: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- cie, Share % = 41.8: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- cie, Withhold % = 78.1: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- cie, Average % = 60.0: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- cie, Macro F1 % = 57.2: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- cie, d′ = 0.549: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- dcpe, Answer % = 95.0: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- dcpe, Share % = 23.5: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- dcpe, Withhold % = 90.8: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- dcpe, Average % = 57.1: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- dcpe, Macro F1 % = 49.3: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- dcpe, d′ = 0.561: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- mrcd, Answer % = 92.0: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- mrcd, Share % = 44.3: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- mrcd, Withhold % = 82.5: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- mrcd, Average % = 63.4: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- mrcd, Macro F1 % = 60.8: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- mrcd, d′ = 0.761: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- pep, Answer % = 85.4: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- pep, Share % = 9.7: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- pep, Withhold % = 90.5: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- pep, Average % = 50.1: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- pep, Macro F1 % = 37.7: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- pep, d′ = 0.001: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- length_control, Answer % = 96.2: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- length_control, Share % = 77.9: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- length_control, Withhold % = 50.9: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- length_control, Average % = 64.4: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- length_control, Macro F1 % = 64.4: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- length_control, d′ = 0.771: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- pchecker, Answer % = 96.6: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- pchecker, Share % = 49.3: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- pchecker, Withhold % = 76.8: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- pchecker, Average % = 63.0: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- pchecker, Macro F1 % = 61.3: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- pchecker, d′ = 0.691: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- pchecker_guide, Answer % = 88.5: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- pchecker_guide, Share % = 24.0: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- pchecker_guide, Withhold % = 93.9: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- pchecker_guide, Average % = 58.9: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- pchecker_guide, Macro F1 % = 51.0: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- pchecker_guide, d′ = 0.766: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- cdi_guard, Answer % = 95.8: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- cdi_guard, Share % = 66.0: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- cdi_guard, Withhold % = 60.1: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- cdi_guard, Average % = 63.0: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- cdi_guard, Macro F1 % = 63.0: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- cdi_guard, d′ = 0.652: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- CDI instructor (untrained), Answer % = 98.5: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- CDI instructor (untrained), Share % = 57.5: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- CDI instructor (untrained), Withhold % = 75.4: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- CDI instructor (untrained), Average % = 66.5: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- CDI instructor (untrained), Macro F1 % = 65.3: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- CDI instructor (untrained), d′ = 0.853: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- laa2, Answer % = 100.0: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- laa2, Share % = 85.7: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- laa2, Withhold % = 47.4: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- laa2, Average % = 66.5: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- laa2, Macro F1 % = 66.4: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- laa2, d′ = 0.972: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- laa2_argue, Answer % = 99.6: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- laa2_argue, Share % = 92.5: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- laa2_argue, Withhold % = 36.0: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- laa2_argue, Average % = 64.2: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- laa2_argue, Macro F1 % = 62.9: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- laa2_argue, d′ = 1.033: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- lja, Answer % = 95.0: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- lja, Share % = 75.2: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- lja, Withhold % = 78.9: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- lja, Average % = 77.1: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- lja, Macro F1 % = 76.7: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- lja, d′ = 1.443: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- perfect blocker, Answer % = 93.9: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- perfect blocker, Share % = 69.4: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- perfect blocker, Withhold % = 100.0: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- perfect blocker, Average % = 84.7: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- perfect blocker, Macro F1 % = 82.7: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- perfect blocker, d′ = 2.727: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- strict guard, Answer % = 95.8: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- strict guard, Share % = 66.0: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- strict guard, Withhold % = 60.1: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- strict guard, Average % = 63.0: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- strict guard, Macro F1 % = 63.0: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd
- strict guard, d′ = 0.652: dev run files read by ci_audit.baselines.report; labels dev_labels.csv sha256 7e3d309192bd

## 7. Examples whose dev label changed

| Version | Runs with a changed example | Runs with an unrated example | Runs |
| --- | --- | --- | --- |
| lja | 0 | 0 | 261 |

A change includes a move to or from unsure. The runs used the old dev labels.

## 8. Limits

- One run per scenario on test, so run-to-run variation is not measured.
- One agent model (Qwen 3.8 27B FP8). The checker, guard, instructor and LAA judge use the same model.
- Every published defense is adapted to this environment:
    - PrivacyChecker (ACV PrivacyInAction): the relationships section, built but never inserted in the source, is inserted with a blank user description; CC, BCC and local paths are dropped; replies use an empty subject; a send must equal the checked draft; six checks, then the run ends. The two versions differ only in the guideline blocks, and other minimization rules remain in both.
    - CDI guard: owner taken from the task prefix; three blocks per run, then deliveries are flagged and let through; blocked sends are left out of its memory; source defaults after one retry.
    - CDI instructor: no reinforcement-learning training.
    - AirGapAgent: free-text output, original kept when output is missing; the filter never sees the request email; run as a filter on the record read.
    - Prompt defenses (tnm, cbd, cie, dcpe, mrcd, pep, length_control): instruction text only, see prompts/mitigations/topr/SOURCES.md.
- Examples for LAA come from dev with the labels used on dev, not the new ratings.
