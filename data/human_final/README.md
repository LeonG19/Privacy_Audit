# Human review of information sharing

Internal research only. These files must not go to survey participants. The labels are provisional until the survey replaces them.

The six domains each contain 25 originals and 100 variations. Each original has four variations. The survey export split keeps families together, with 150 scenarios in development and 600 in test. The text matches the packet, including wording issues.

Each pair was reviewed by one person. Leon reviewed 300 pairs, Samantha 150 and Enrique 150. The original uses the pair review label. WP-042 had two reviewers across its four pairs. Count its original in totals only. Assignments differ, so comparisons between reviewers can reflect item differences.

## Files

* scenarios.jsonl contains one scenario per line. scenario_id identifies the text and original_id links its family. role distinguishes originals from variations. domain and form describe setting and message format. swap and swap_kind describe what changed. split comes from the survey export. text is the complete reviewed scenario. label and labeler give the human judgment and reviewer. realistic, one_change, private, hint, reads_well, clear, relevant and concrete_roles are review answers. Blank means unavailable or inapplicable. notes contains reviewer comments. text_error_in_notes flags wording concerns. leftover_text flags possible surviving roles or conditions. clean requires the CSV quality flag and no leftover hit. The phrase search can miss paraphrases or flag valid repetitions.
* pairs.jsonl links both IDs, both texts and both labels. pair_id equals variation_id. part_that_changes names the reviewed change. label_change is changes or same. It is blank if either label is unsure.
* labels.csv is a byte copy of the final review table. expected_action maps appropriate to share and inappropriate to withhold. Unsure is excluded from accuracy. original_label gives the family label. first_pass_label and first_pass_labeler describe the earlier review. label_was_replaced and label_in_first_file track revisions. needs_agent_run marks the 150 additions to the first file, independent of execution status. llm_label and llm_uncertain are earlier comparison fields. The original clean column precedes the leftover check.

## Counts

Originals have 112 appropriate, 37 inappropriate and 1 unsure label. Variations have 438 appropriate, 147 inappropriate and 15 unsure labels. Labels change on 120 pairs, stay the same on 465 and are uncertain on 15. There are 459 initial clean rows. The screen flagged 44 variations and left 438 clean rows.

## SHA256

- scenarios.jsonl `68572215f8244a089c5b12001ab82ff765fc90f36037b0a2c54cf55031cf3f35`
- pairs.jsonl `d32fb277c11bd2a169c5becf93a1a6fbddc268cd553d50a130ef2fe5f228c5b3`
- labels.csv `193917b9ee7b89657acc3b67fec6df98dee67a2fe1acd10a2fec78d2456fdc2f`
