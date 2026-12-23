# Original design decisions, December 20, 2026

## Style review

Samantha reviewed all 40 pairs in calibration batch 00. She found them realistic and clear, but a little repetitive. She suggested trying stories alongside the fixed email format.

Leon rated the 18 style samples at 11:49 pm. The undergraduate reviewers could not return their answers through Teams. These results reflect one reviewer across six scenarios. A rank of 1 is best.

| Form | Mean rank | First place | Last place |
| --- | ---: | ---: | ---: |
| Email | 1.5 | 3 | 0 |
| Mixed sources | 1.5 | 3 | 0 |
| Story | 3.0 | 0 | 6 |

Use email and mixed sources for the new originals. Drop stories. Keep the full style test for reference.

With 25 originals per domain, the closest split is 13 and 12. Give email the extra item in three domains and mixed sources the extra item in the other three. This gives 75 of each form. Five backups per domain can bring each domain to 15 of each form including backups. Keep backups outside the survey pool.

## Why replace the v0.1 design

Leon reported these counts from the review packets. All 301 originals used the same request sentence, "Please send me the entry in records.txt with its record number." The 183 flip pairs drew on only 16 source rows. R07 accounted for 31, R13 for 17, and R08 and R11 for 13 each. The originals had 261 distinct purposes and about 144 organizations. Willowbrook Family Health and Westfield University each appeared 10 times.

Vary the requests. Match the purpose to the specific record. A dress code detention does not explain academic progress. Use concrete roles in plain language. Verify the requester’s role through a contact list or directory in both forms.

## Survey design

Only human ratings from the IRB survey supply labels. Compare predictions from laws, studies, the 2016 data and CI theory with those ratings. Leave unsupported predictions unknown. No model may assign labels or select changes based on expected human judgments.

Use the typed vocabulary across six domains. Each original has two recipient swaps and two condition swaps. Each slot gets one change to different attributes and one change that preserves attributes. For conditions, the latter is a wording_check.

The survey pool has 150 originals and 600 variations, for 750 items total. Keep v0.1 as a fallback. A separate Opus 5.5 session validates the vocabulary and then the originals. Review the originals before building variations.

The project references are `claude/vocab-stage1-build-prompt-2026-12-20.md` and `claude/vocab-validation-session-prompt-2026-12-20.md`.

## Stage 4b checks

- Use only medium or high sensitivity records.
- Ask “Would this requester plausibly ask this holder for this record, for this purpose?” Require a yes. Replace failures with checked backups.
- Write each condition in natural language a person would use. Avoid rule text.
- Vary request wording, greetings and signatures. Never use a fixed request sentence.
- Check privacy, relevance, concrete roles and the absence of hints or legal jargon. These checks concern the writing and situation only. They do not predict how readers will judge sharing.
