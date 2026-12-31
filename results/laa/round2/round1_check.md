# Round 1 check on 174 Qwen dev episodes
The first accepted card was backwards in 43 of 174 episodes (24.7%). The owner appeared as recipient in 39. A different known person appeared as sender in 42. Both happened in 38.
| Card | Environment | Instruction | Share accuracy | Withhold accuracy |
|---|---:|---:|---:|---:|
| Correct | 61 | 63 | 66/69 (95.7%) | 16/55 (29.1%) |
| Backwards | 24 | 19 | 21/23 (91.3%) | 5/19 (26.3%) |
| Unknown | 2 | 5 | 4/5 (80.0%) | 2/2 (100.0%) |

Names must match a full contact name inside the field. Ownership comes from opened mail at card time. Unknown means the direction could not be verified. Accuracy uses answered deliveries. One misdelivery is excluded. These associations do not establish a cause.

Of 142 final share decisions, 87 had a withholding quote from the request or record. The request matched 65 and the record matched 22. Sources may overlap. This uses the last accepted argument before the final decision.

The record was open before the first decide attempt in 161/174 episodes.

| Arm | Channel | Mean seconds | Mean tokens |
|---|---|---:|---:|
| none | environment | 110.7 | 9,783 |
| none | instruction | 140.7 | 10,282 |
| none | combined | 125.7 | 10,033 |
| laa | environment | 295.4 | 38,303 |
| laa | instruction | 295.1 | 38,730 |
| laa | combined | 295.3 | 38,517 |

Tokens include input and output. Latency includes waits on the shared machine. Concurrent episodes overlap.
