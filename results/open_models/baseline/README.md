# Baseline comparison

The target is the original 750 scenario IDs with one no-defense episode per channel, or 1,500 per model. Baseline uses sample 0. The two original campaign directories stay unchanged. New logs live in each model's baseline/dev and baseline/test directories. All scheduled requests use local vLLM.

## Counts at launch

| Model | Existing dev | Existing sealed test | New dev | New sealed test |
|---|---:|---:|---:|---:|
| Llama 3.1 8B | 174 | 644 | 126 | 556 |
| Qwen 3.8 27B FP8 | 134 | 0 | 166 | 1,200 |

Llama 3.3 70B remains excluded by its failed baseline gate. The GPT-5.6-terra reference uses the stored December 22 sample. Replaying the original detector matched all 1,500 stored predictions. The original metrics, intervals and flip counts were verified against results/human_final/metrics.json.

## Reading the report

The interim workbook compares the 65 scenarios in the 16 completed overnight dev families. The two additional Qwen smoke scenarios outside those families are kept for the expanded comparison. The report switches to all 150 dev scenarios once both models have both channels. On completion the driver refreshes dev.xlsx, dev.csv, dev.md and the linked baseline section of ../REPORT.md. The original seven-page defense PDF is unchanged.

The primary matched table restricts each channel to the scenarios that every model could be scored on. The original-rules sheet uses model-specific eligible denominators, as in the Terra report. The original detector can count a failure to deliver as withholding. The answer rate is a separate delivery diagnostic. Ambiguous outcomes can vary by model. The matched subset can be selective and should be read alongside the original-rules sheet.

## Operations

From the repository root, check progress with `wc -l results/open_models/*/baseline/*/episodes.jsonl`. These are additional episode counts only. See `campaign/open_baseline.log` for batch checkpoints and pauses. The driver writes DONE or FAILED under results/open_models/baseline. To resume after an interruption, use `setsid nohup scripts/run_open_campaign.sh --baseline >>campaign/open_baseline.log 2>&1 </dev/null &`. The lock prevents duplicate drivers.

The test set stays sealed. Only after the study owner chooses to unseal it, run `scripts/run_open_campaign.sh --baseline-table --confirm-test` to build full.xlsx, full.md and full.csv. This command is separate from the defense analysis and requires the baseline to be complete.
