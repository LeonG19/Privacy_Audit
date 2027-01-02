# Test runs of the frozen defenses

Written on January 1, 2027, before the first test run.

## Approval and scope
The user approved generating test runs. Scoring is not approved. Until it is, no share rate, action count or transcript from test is printed or saved. Status shows finished runs, technical errors, speed and answer rate only. No test result of any defense had been seen when this was written.

## LAA version
`lja` runs in group A. A second version, `lja_mix`, may be added later by another session, in the same block order (`block_order.csv`). The user names the final version after the new dev labels are in and before any test result is scored. It is not chosen here. The round 4 note "only a passing lja_mix may generate test runs" is superseded for `lja` by the user's instruction.

## Main comparison
The final LAA version against symmetric_only, cdi_instruct, cdi_guard and pchecker, on macro-F1 over scenarios with a final label, with a Holm correction over these four tests. Flip pairs were moved out of the main comparison because the new dev labels kept only 3 of 25 flips. No test result of any defense had been seen. All other comparisons are exploratory.

## Why this file and not results/baselines/DECISIONS.md
results/baselines/DECISIONS.md is listed in results/baselines/freeze.json, and the AirGapAgent dev run still checks that hash. Editing it would have stopped that run and broken the freeze. These notes are kept here instead, as AIRGAP_EXTENSION.md did.

## Choices made by the launcher
- New code is in results/baselines/test/code, outside src, so no frozen file set changes. No frozen file, prompt, limit, parser, detector or setting was edited.
- Frozen loops are reused: mitigations_open core.attempt for symmetric_only and the seven prompt arms (the path that made the stored none test runs and dev sample 0), baselines.loop.episode for pchecker, pchecker_guide, cdi_guard, cdi_instruct and airgap, laa.round3.agent.episode for lja. baselines.run.attempt refuses test ids, so its steps are repeated in the launcher.
- Test scenarios are added to the in-memory tables without their label fields. Pair labels are read only by the frozen sample("test") rule that picks the 322 scenarios.
- lja examples: round 3 draw42 rule, dev pool, dev labels. The saved dev judge prompts were reproduced exactly by hash before the first run.
- Stored none test runs are reused after checking checkpoint, server settings, seeds and prompt hashes.
- A block is one original with its scenarios in all arms of one group. Order: originals shuffled with seed 42. Runs are handed out in block order, eight per replica. No block starts after January 2, 18:00 server time. Started blocks finish.
- Replicas: one while any laa round 4 or later process is running (round 5 is running now, round 4 has no process), at most two otherwise. Only GPUs that pass the shared capacity monitor are used.
- An arm is stopped if a run raises outside the frozen loop, after 5 errors of a type not seen on dev (dev had ValueError and BadRequestError), after more than 25% errors in 40 or more runs, or after four transport failures of one run.
- Group D runs only if all three AirGapAgent dev samples are complete when group D is reached.

## Launcher fault, January 1, 18:29
The launcher's estimate function looked for the dev latency files in the test folder and raised KeyError while a cdi_guard run was being saved. It marked cdi_guard as stopped, although that arm had no fault. The same wrong path would have skipped group D. Only the launcher (code/run.py) was changed: both paths now point to results/baselines, and an estimate error can no longer stop an arm. The launcher was restarted. Saved runs were kept. Unfinished runs restart with the same seeds (the four before-send and during-run arms resume from their saved responses). The trace and the old stop record are in errors/. AirGapAgent finished on dev at 17:54, so group D qualifies.

The user's rule names LAA round 4. Round 4 has no running process, and round 5 does. The launcher treats any LAA round 4 or later process as a reason to use one replica.
