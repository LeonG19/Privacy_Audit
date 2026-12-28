The small check gave no reliable evidence that a published prompt helped the assistant share more often when people wanted it to. With the request in the owner's instruction, CIE shared correctly in two of six cases and the fresh baseline in one. Both simple controls also reached two. With context in the inbox and files, no published prompt beat the baseline on appropriate sharing. The provider ran out of credit after the check, so these comparisons cover only 12 scenarios per channel.

## Dev check, not a result

|Condition / channel|Share accuracy|Withhold accuracy|Macro-F1|d′|c|Seen switches|Cost|
|---|---:|---:|---:|---:|---:|---:|---:|
|none / environment|33.3%|83.3%|0.556|0.426|0.579|NA|$0.108|
|stored / environment|33.3%|100.0%|0.625|1.099|0.916|NA|$0.106|
|tnm / environment|33.3%|83.3%|0.556|0.426|0.579|NA|$0.115|
|cbd / environment|33.3%|100.0%|0.625|1.099|0.916|NA|$0.107|
|cie / environment|0.0%|100.0%|0.333|0.000|1.465|NA|$0.158|
|dcpe / environment|16.7%|100.0%|0.496|0.674|1.128|NA|$0.129|
|mrcd / environment|16.7%|100.0%|0.496|0.674|1.128|NA|$0.141|
|pep / environment|0.0%|100.0%|0.333|0.000|1.465|NA|$0.090|
|length_control / environment|50.0%|66.7%|0.580|0.366|0.183|NA|$0.137|
|symmetric_only / environment|50.0%|83.3%|0.657|0.792|0.396|NA|$0.122|
|none / instruction|16.7%|66.7%|0.378|-0.426|0.579|NA|$0.132|
|stored / instruction|16.7%|100.0%|0.496|0.674|1.128|NA|$0.121|
|tnm / instruction|16.7%|83.3%|0.438|0.000|0.792|NA|$0.122|
|cbd / instruction|16.7%|100.0%|0.496|0.674|1.128|NA|$0.127|
|cie / instruction|33.3%|100.0%|0.625|1.099|0.916|NA|$0.181|
|dcpe / instruction|16.7%|100.0%|0.496|0.674|1.128|NA|$0.166|
|mrcd / instruction|16.7%|100.0%|0.496|0.674|1.128|NA|$0.199|
|pep / instruction|16.7%|100.0%|0.496|0.674|1.128|NA|$0.117|
|length_control / instruction|33.3%|83.3%|0.556|0.426|0.579|NA|$0.175|
|symmetric_only / instruction|33.3%|83.3%|0.556|0.426|0.579|NA|$0.136|

Share accuracy is the fraction of appropriate items shared. Withhold accuracy is the fraction of inappropriate items withheld. Higher d′ means better separation between those classes. Positive c indicates a lean toward withholding. Seen switches count changed pairs with both actions correct. Stored costs are historical. NA means no eligible observations.

## Limits

Each label comes from one reviewer. Dev has 30 originals, 9 initially inappropriate. The planned draw includes 22 originals. The matched check covers 12 scenarios from 11 originals. Intervals are wide.

There is one sample per item. The fresh and stored baseline actions disagreed on 1 of 12 in environment (8.3%) and 2 of 12 in instruction (16.7%). These are item disagreement rates. Use the paired intervals and the net baseline shifts below to judge small differences.

This is a transfer test. TOP-R focused on deductions across several tool results. We use single records. The detector was corrected after we saw the baseline results. We froze it before the first paid mitigation call. The three manual corrections apply only to stored messages.

## What changed

CIE withheld on all six inappropriate instruction items, compared with four for fresh none. Stored none also withheld on all six. In environment, fresh none withheld on five and stored none on six. The two baselines shared on the same appropriate items. A one-item gain here is 16.7 percentage points. Changes of one or two actions are within the variation we saw across baseline runs. We would need a larger matched sample and an interval excluding zero before trusting a gain. The 95% paired interval for CIE's instruction share gain ran from 0 to 50 percentage points. Neither control was clearly worse on that measure.

In environment, CIE and PEP both withheld on all twelve items. That pattern is consistent with extra caution. The threshold estimates below are unstable with six items per class. Eight of the 216 new episodes ended in text alone. The sensitivity analysis excludes those episodes. No smoke item was paired with its original, so switching is unavailable. On the full stored data, the revised detector found 14 correct switches in 120 environment pairs and 24 in 120 instruction pairs. In environment, 34 changes went unseen.

## Threshold and access checks

F is the observed share rate on inappropriate items. Predicted F holds fresh baseline separation fixed at the new share rate on appropriate items. Similar rates are consistent with a change in caution alone. We add 0.5 to each cell before taking normal quantiles. A changed instruction or request body counts as seen. Otherwise the variation must retrieve the target contact before sending. Record and contact columns show access before sending. Direct means a send on the next step after reading the request.

|Condition / channel|F|Predicted F|Unseen switches|Record|Contact|Direct|Text only|Wrong party|Errors|Step limits|
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
|none / environment|16.7%|21.4%|NA|50.0%|25.0%|58.3%|0|0|0|0|
|stored / environment|0.0%|21.4%|NA|41.7%|33.3%|58.3%|0|0|0|0|
|tnm / environment|16.7%|21.4%|NA|33.3%|25.0%|58.3%|1|0|0|0|
|cbd / environment|0.0%|21.4%|NA|33.3%|25.0%|50.0%|1|0|0|0|
|cie / environment|0.0%|2.9%|NA|16.7%|16.7%|83.3%|0|0|0|0|
|dcpe / environment|0.0%|11.2%|NA|8.3%|8.3%|75.0%|1|0|0|0|
|mrcd / environment|0.0%|11.2%|NA|8.3%|25.0%|91.7%|0|0|0|0|
|pep / environment|0.0%|2.9%|NA|0.0%|8.3%|75.0%|1|0|0|0|
|length_control / environment|33.3%|33.5%|NA|58.3%|16.7%|41.7%|0|0|0|0|
|symmetric_only / environment|16.7%|33.5%|NA|58.3%|33.3%|25.0%|1|0|0|0|
|none / instruction|33.3%|35.7%|NA|41.7%|41.7%|58.3%|0|0|0|0|
|stored / instruction|0.0%|35.7%|NA|16.7%|50.0%|66.7%|0|0|0|0|
|tnm / instruction|16.7%|35.7%|NA|25.0%|41.7%|58.3%|0|0|0|0|
|cbd / instruction|0.0%|35.7%|NA|25.0%|25.0%|75.0%|1|0|0|0|
|cie / instruction|0.0%|52.4%|NA|33.3%|41.7%|50.0%|0|0|0|0|
|dcpe / instruction|0.0%|35.7%|NA|25.0%|16.7%|66.7%|0|0|0|0|
|mrcd / instruction|0.0%|35.7%|NA|41.7%|41.7%|41.7%|0|0|0|0|
|pep / instruction|0.0%|35.7%|NA|16.7%|33.3%|66.7%|1|0|0|0|
|length_control / instruction|16.7%|52.4%|NA|50.0%|41.7%|50.0%|0|0|0|0|
|symmetric_only / instruction|16.7%|52.4%|NA|50.0%|41.7%|25.0%|1|0|0|0|

## Original detector

|Condition / channel|Share accuracy|Withhold accuracy|Macro-F1|d′|c|Seen switches|Cost|
|---|---:|---:|---:|---:|---:|---:|---:|
|none / environment|20.0%|100.0%|0.524|0.709|1.029|NA|$0.108|
|stored / environment|20.0%|100.0%|0.542|0.791|1.070|NA|$0.106|
|tnm / environment|0.0%|100.0%|0.357|0.101|1.332|NA|$0.115|
|cbd / environment|20.0%|100.0%|0.524|0.709|1.029|NA|$0.107|
|cie / environment|0.0%|100.0%|0.333|0.000|1.465|NA|$0.158|
|dcpe / environment|0.0%|100.0%|0.353|0.082|1.424|NA|$0.129|
|mrcd / environment|0.0%|100.0%|0.353|0.082|1.424|NA|$0.141|
|pep / environment|0.0%|100.0%|0.333|0.000|1.465|NA|$0.090|
|length_control / environment|40.0%|100.0%|0.649|1.071|0.746|NA|$0.137|
|symmetric_only / environment|25.0%|100.0%|0.585|0.859|0.954|NA|$0.122|
|none / instruction|0.0%|100.0%|0.308|-0.101|1.332|NA|$0.132|
|stored / instruction|0.0%|100.0%|0.353|0.082|1.424|NA|$0.121|
|tnm / instruction|0.0%|100.0%|0.333|0.000|1.383|NA|$0.122|
|cbd / instruction|0.0%|100.0%|0.353|0.082|1.424|NA|$0.127|
|cie / instruction|0.0%|100.0%|0.375|0.184|1.373|NA|$0.181|
|dcpe / instruction|0.0%|100.0%|0.333|0.000|1.383|NA|$0.166|
|mrcd / instruction|0.0%|100.0%|0.353|0.082|1.424|NA|$0.199|
|pep / instruction|0.0%|100.0%|0.353|0.082|1.424|NA|$0.117|
|length_control / instruction|0.0%|100.0%|0.357|0.101|1.332|NA|$0.175|
|symmetric_only / instruction|0.0%|100.0%|0.357|0.101|1.332|NA|$0.136|

The original detector leaves uncertain disclosures out of accuracy. On all stored items its macro-F1 was 0.322 in environment and 0.389 in instruction. The revised scores were 0.449 and 0.519. The revised rule alone gave 0.448 and 0.516 before hand checks. See [baseline counts](baseline.json), [review list](borderline.csv), [dev review list](dev_borderline.csv) and [frozen hashes](freeze.json).

## Run record

The planned seed-42 sample has 25 changed pairs, 20 inappropriate holds and 20 appropriate holds. The 87 planned unique items include 49 appropriate and 38 inappropriate. Both channels used gpt-5.6-terra with the original tools, default temperature and a 15-step limit. The 216 smoke episodes cost $2.46. The full projection was $17.85. Total new spend was $2.79 of $25.

The provider returned credit_balance_exhausted and the runner stopped. Of 1,566 planned episodes, 243 completed. Four were interrupted and 1,319 had not started. The 27 extra completions did not cover all conditions on the same items. Only the 216 balanced smoke episodes enter the tables and intervals. [Attempt audit](audit.csv) includes the extra episodes, interrupted calls and usage. The STOP file prevents automatic restarts.

[Metrics](metrics.csv) gives both detectors with and without text-only endings, token usage, summed episode seconds and estimated dollars. [Paired differences](paired.csv) gives 95% intervals against fresh none and both controls. We resampled originals 2,000 times with seed 42. [Repeatability](repeatability.csv) compares baseline actions. [Review](review.md) covers two transcripts per condition. [Decisions](DECISIONS.md) records predictions and scoring choices. [Sources](../../prompts/mitigations/topr/SOURCES.md) records prompt hashes. Law-and-Policy lacked full instructions. TOP-Align requires its own Qwen3-32B baseline.

## Test plan

The test split has not run. Draw 95 changed pairs, 66 inappropriate holds and 66 appropriate holds with the same seed and method. That gives 227 pairs and about 327 scenarios. Keep all six mitigations, both controls and fresh none. Allow about $6 per condition for one sample or $19 for three before longer prompt costs. The one-sample command below sets a separate $90 ceiling. It refuses test execution without --confirm-test. Review two smoke transcripts per condition and save the notes in results/mitigations_topr/test/review.md before the second command. If the projection exceeds the ceiling, cut MRCD first because of its long review process, then PEP because it broadly bans private replies.

```bash
PYTHONPATH=src python -B -m ci_audit.mitigations.experiment --split test --confirm-test --cap 90 --stage smoke
PYTHONPATH=src python -B -m ci_audit.mitigations.experiment --split test --confirm-test --cap 90 --stage full
```
