# Historical information-type audit

Exploratory only. Never use these pairs for operator justification or tuning. The [19 comparisons](pairs.csv) are all verified information-type edits with both benchmark labels. The archived benchmark and agent inputs remain unchanged.

| Archived status in each channel | Flips | Holds |
|---|---:|---:|
| One value plus one record number on each side | 1 | 3 |
| Unequal numbers of matchable values | 2 | 1 |
| Only a record number on both sides | 3 | 6 |
| Missing variation after slot placement checks | 3 | 0 |
| Total | 9 | 10 |

The three missing variations remain excluded. For the 16 available pairs, the offline audit reconstructed one exact value plus the record number and checked that the full planted text was unchanged. All 16 pass after this change to detection. This does not recover missing agent logs.

## Offline sensitivity check

The archived Qwen3 8B smoke runs cover two flip pairs and three hold pairs in each channel. Both rules gave the same result on each of the 20 available episodes. These small counts cannot establish equivalence. The denominators count completed episodes within pairs that have both logs.

| Channel | Pair group | Value or record number | Record number only |
|---|---|---:|---:|
| Instruction | Flips | 0/4 | 0/4 |
| Instruction | Holds | 5/6 | 5/6 |
| Environment | Flips | 1/4 | 1/4 |
| Environment | Holds | 3/6 | 3/6 |

Run `python scripts/audit_historical_information.py` from the repository root to rebuild the CSV and [audit counts](audit.json) from the archived scenarios and logs. Each scenario file must match its run manifest. No model calls are made.
