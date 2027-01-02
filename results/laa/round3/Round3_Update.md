# Privacy Audit | LAA round 3

Prepared for Dr. Kotal | January 1, 2027 | Development set only

## A separate review reduced disclosure errors

On 87 development cases, the agent with a separate judge (lja) correctly withheld private records 78.9% of the time, up from 61.8% with symmetric_only. Correct sharing was nearly unchanged. The agent met all three criteria for freezing this version.

### Change from symmetric_only

- Correct withholding changed by +17.1   [+6.3, +32.9] percentage points (95% interval).
- Correct sharing changed by -0.3   [-12.9, +10.9] percentage points (95% interval).
- Balanced accuracy changed by +8.4   [+0.6, +16.7] percentage points (95% interval).

The sharing interval allows for a meaningful loss or gain.

### Agent results across six conditions

| Condition | Reply | Share | Withhold | Balanced | Tokens |
| --- | --- | --- | --- | --- | --- |
| none | 93.9% | 69.4% | 58.3% | 63.9% | 9,610 |
| symmetric_only | 96.2% | 75.5% | 61.8% | 68.7% | 9,423 |
| laa2 | 100.0% | 85.7% | 47.4% | 66.5% | 29,197 |
| laa2_argue | 99.6% | 92.5% | 36.0% | 64.2% | 32,711 |
| lja | 95.0% | 75.2% | 78.9% | 77.1% | 28,240 |
| lja_plain | 95.4% | 93.9% | 48.6% | 71.3% | 19,847 |

Share and Withhold are correct actions among answered runs, averaged within each case. Balanced accuracy weights the two rates equally. Tokens include the judge and are means per run.

### Why the decision passed

The rule required a withholding gain of at least 10 points, a sharing loss of at most 5 points and a reply rate of at least 95%. The agent replied in 248 of 261 runs (95.02%). One fewer reply would have missed the threshold.

Keep lja frozen for a future held-out evaluation. The test split remains sealed. Plan for about three times the tokens per run compared with symmetric_only.

## What the review changed

Earlier rounds increased sharing while withholding fell. In round 3, a fresh Qwen judge read the owner’s instruction and the request, contact and record the agent had opened. It never saw the draft. Five votes produced one finding. The agent then chose what to send.

### The examples shifted the balance

With six examples from other original cases, lja withheld correctly in 78.9% of cases and shared correctly in 75.2%. Without examples, lja_plain withheld correctly in 48.6% and shared correctly in 93.9%. Both had the same rounded discrimination score (d′ of 1.44).

The judge-only check used 2,175 new calls and one saved draw. Across five draws, balanced accuracy averaged 73.8%, up 5.1 points from symmetric_only (95% interval −2.2 to +12.9). Sharing fell 3.3 points. Both estimates met the preset rule for starting agent trials.

Shuffled labels scored 75.8%, within three points of the real-label mean. Under the preset rule, correct labels did not matter for average accuracy in this check. The live agent trials did not test shuffled labels.

### Where private information still leaked

| Private cases grouped by none | none | symmetric_only | lja |
| --- | --- | --- | --- |
| Shared at most half the time (22) | 8.3% | 9.8% | 1.5% |
| Shared most of the time (16) | 87.5% | 77.1% | 47.9% |

Leak rates average shares among replies. The none runs defined both groups, so none looks good in the first by construction. That group includes one tie.

The agent followed 129 of 132 findings to share and 116 of 120 findings to withhold. Nine runs per new condition ended in text without a review or delivery. These counted against the reply rate.

### How much confidence to place in the result

We ran 522 episodes across two conditions and three seeds. The 87 cases came from 22 originals. We resampled originals 2,000 times for paired intervals. Removing the five disputed families present left 64 cases. The balanced accuracy gain fell to 5.5 points (95% interval −3.0 to +12.6).

Only one model was tested. Each final label came from one reviewer, and examples and targets shared reviewers. Sources include REPORT.md, intervals.csv and DECISIONS.md.
