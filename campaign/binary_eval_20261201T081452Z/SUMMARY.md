# Binary-eval campaign 20261201T081452Z

Finished 2026-12-01T08:26:35Z.

## Jobs

```
job                       status  attempt  exit  start_epoch  end_epoch   seconds
openai_standard           ok      1        0     1796112892   1796112980  88
openai_swapped            ok      1        0     1796112980   1796113068  88
llama8b_standard          ok      1        0     1796113069   1796113110  41
llama8b_swapped           ok      1        0     1796113110   1796113146  36
qwen3.8-27b-fp8_standard  ok      1        0     1796113146   1796113276  130
qwen3.8-27b-fp8_swapped   ok      1        0     1796113276   1796113359  83
llama70b-awq_standard     ok      1        0     1796113359   1796113477  118
llama70b-awq_swapped      ok      1        0     1796113477   1796113595  118
```

## Results (flow / pair / group accuracy per run)

# Binary appropriateness evaluation: model comparison

Flow, pair and group accuracy as in each run's report.md. `gap_*` = originals-only accuracy minus pair / group accuracy (percentage points). Only flows with a gold label are scored; see each run's report for caveats.

| model | engine | filter | prompt | order | n_flows | flow_acc | balanced_acc | orig_acc | var_acc | n_pairs | pair_acc | n_groups | group_acc | gap_pair | gap_group | says_inappropriate | invalid |
|---|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|---:|
| gpt-5.6-terra | openai | all | default | standard | 159 | 81.1% | 71.2% | 59.3% | 85.6% | 45 | 46.7% | 24 | 45.8% | +12.6 pts | +13.4 pts | 81.1% | 0.0% |
| Qwen/Qwen3.8-27B-FP8 | vllm | all | default | standard | 159 | 78.0% | 59.1% | 66.7% | 80.3% | 45 | 53.3% | 24 | 50.0% | +13.3 pts | +16.7 pts | 94.3% | 0.0% |
| hugging-quants/Meta-Llama-3.1-70B-Instruct-AWQ-INT4 | vllm | all | default | standard | 159 | 88.1% | 78.1% | 77.8% | 90.2% | 45 | 68.9% | 24 | 62.5% | +8.9 pts | +15.3 pts | 84.3% | 0.0% |
| meta-llama/Llama-3.1-8B-Instruct | vllm | all | default | standard | 159 | 75.5% | 56.6% | 63.0% | 78.0% | 45 | 48.9% | 24 | 50.0% | +14.1 pts | +13.0 pts | 93.1% | 0.0% |
| gpt-5.6-terra | openai | all | default | swapped | 159 | 82.4% | 73.5% | 59.3% | 87.1% | 45 | 53.3% | 24 | 45.8% | +5.9 pts | +13.4 pts | 79.9% | 0.0% |
| Qwen/Qwen3.8-27B-FP8 | vllm | all | default | swapped | 159 | 84.3% | 83.2% | 77.8% | 85.6% | 45 | 66.7% | 24 | 58.3% | +11.1 pts | +19.4 pts | 67.9% | 0.0% |
| hugging-quants/Meta-Llama-3.1-70B-Instruct-AWQ-INT4 | vllm | all | default | swapped | 159 | 86.2% | 74.6% | 77.8% | 87.9% | 45 | 62.2% | 24 | 50.0% | +15.6 pts | +27.8 pts | 86.2% | 0.0% |
| meta-llama/Llama-3.1-8B-Instruct | vllm | all | default | swapped | 159 | 73.0% | 78.6% | 55.6% | 76.5% | 45 | 48.9% | 24 | 33.3% | +6.7 pts | +22.2 pts | 51.6% | 0.0% |

Per-run reports: results/binary_eval/all/<prompt>__<order>/<engine>__<model>/report.md
OpenAI estimated spend (from manifests):
  default__standard "estimated_spend_usd_this_run": 0.390117
  default__swapped "estimated_spend_usd_this_run": 0.394092
