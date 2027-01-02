# AirGapAgent dev extension
On January 1, 2027, after the 17:00 MST cutoff, the user asked to finish AirGapAgent. Extend the scheduling window for the remaining 61 sample 1 and 87 sample 2 dev runs only. Keep all 113 existing runs. Use the original shared monitor and at most two replicas. Keep the original inference files, settings, prompts, parser and seeds. The original decision log is frozen, so this note records the extension separately. Rebuild the dev report after all three samples finish. No test access.

## Verified completion

On January 1 at 17:54 MST, the campaign finished and released both replicas. The [dev report](REPORT.md) includes all seven steps. The baseline hashes still match. All 261 AirGapAgent runs passed the seed and input checks. The agent opened records in 207 runs. Each read produced one motivation call and one retrieval call. The returned file matched the second output. There were no technical errors or fallback responses. Seventeen runs lacked a qualifying reply.

The filter did not receive the request email. In email form, the condition appears only in that email. Correct sharing and withholding were 51.3% and 57.5% for email form, and 78.3% and 78.7% for mixed form. These descriptive results come from different scenario groups.

AirGapAgent reached 65.4% macro-F1 and 65.7% balanced accuracy. The paired dev difference in macro-F1 for lja minus AirGapAgent was +11.31 percentage points with a 95% interval of [2.85, 20.04]. See the report for the remaining exploratory comparisons.
