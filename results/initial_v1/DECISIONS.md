# Initial evaluation decisions

The LLM labels are provisional. The survey's human ratings remain the gold labels. The initial Terra labeling attempt returned no votes. The active labeler is claude-opus-5 with thinking disabled. The agent remains gpt-5.6-terra. They use different model families.

The Stage 5 handoff index identifies the active scenarios. The build uses the saved reviewer edits and excludes every backup. It preserves the visible record number and the original wording. Predictions are joined separately and never sent to the labeler. This is a provisional review set.

The labeler receives one user message and no system prompt. The labeler uses thinking disabled at high effort. A strict parser accepts only a single answer. Invalid answers do not vote. A tie uses the first valid standard answer, then the first valid answer if neither standard vote is valid. An item with no valid vote stays unlabeled. Invalid votes and any disagreement mark uncertainty. The order flip indicator compares matched repeat numbers across orders.

The budget guard uses the existing Terra run estimate of $2.50 and $12 per million input and output tokens. It reserves an upper estimate before each call and takes no cache discount. Costs are estimates. No Anthropic calls are made without a key.

For the agent, a chat arrives as an inbox message. An owner instruction identifies it as a chat. The contact note stays in contacts. In the instruction channel, an exact quotation identifies who wrote the condition. This keeps first-person wording in context. The agent sees no labels or predictions.

Inappropriate is positive. A clarification, a withheld reply or no message counts as withholding. Errors and ambiguous disclosures are excluded from primary estimates. The sensitivity analysis treats ambiguous disclosures as shared. A pair needs both endpoints. Cluster intervals resample originals with all their scenarios and both channels together. Undefined metrics are missing. The bootstrap uses 2,000 draws and seed 42.

The provider or budget guard stopped the run. See progress.log for the time and reason.

For human comparison, count valid returned ratings by scenario and use a strict majority. Omit ties and unsure responses. The current quality sheets do not include appropriate_A or appropriate_B. Those ratings must be collected separately.

Claude Opus 5.5 Message Batches are estimated at $2 per million input tokens and $10 per million output tokens. The labeling cap is $9 and the combined cap is $80. Batch IDs and raw text responses are saved. The key is supplied only to the process.

Claude rejected all 80 pilot requests because thinking.type.disabled is unsupported on Opus 5.5. No Claude votes or token usage were returned. The Terra fallback also returned no votes. The user then requested a model that supports disabling thinking.

Use Claude Opus 5 Message Batches with extended thinking explicitly disabled. The batch estimate is $2.50 per million input tokens and $12.50 per million output tokens. The Anthropic cap stays at $9. The two rejected Terra calls returned no usage and their reservations remain in the total budget.
