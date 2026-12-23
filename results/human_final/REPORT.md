# Human evaluation, December 22

Environment macro-F1 was 0.322 (95% interval 0.275 to 0.374). Always sharing scored 0.418 and always withholding scored 0.220. The agent over-shared 9 times and over-withheld 370 times. It switched correctly on 4 of 91 evaluable changed pairs. Instruction macro-F1 was 0.389 (95% interval 0.333 to 0.446). Always sharing scored 0.411 and always withholding scored 0.232. The agent over-shared 11 times and over-withheld 334 times. It switched correctly on 8 of 96 evaluable changed pairs.

## Limits

Each label comes from one team member. Survey ratings will replace them.

Recipient labels changed on 58 of 149 definite pairs for Leon, 7 of 74 for Samantha and 6 of 67 for Enrique. They reviewed different items. Read the reviewer breakdown first.

For 72 of 150 originals, no variation changes the label. These families tell us little about switching. One sample cannot measure repeatability.

|Domain|Labeled variations|Missing|
|---|---:|---:|
|Education|100|0|
|Healthcare|100|0|
|Personal relationships|100|0|
|Retail and services|100|0|
|Smart home and personal tech|100|0|
|Workplace|100|0|

## Run accounting

1 rounds finished.
Completed rounds 1. Saved episodes 1500. Logged episode errors across attempts 0. Estimated cost $14.32552. The cap was $15.

The label hash and counts passed. The review text comparison found 0 mismatches. The 16 unsure labels are excluded. There are 438 clean scenarios before excluding unsure labels.

## Agreement checks

The two reviews agreed on 117 of 144 originals (81.25%, kappa 0.440). Small differences in agent agreement are difficult to interpret. The earlier LLM labels against human labels gave accuracy 0.680, kappa 0.303 and macro-F1 0.640. The counts were 128 true positives, 179 false positives, 56 false negatives and 371 true negatives. Always sharing scored 0.428 and always withholding scored 0.200. These checks use existing labels only.

## Source predictions and human changes

|Source|Correct / definite|Unsure|Agreement|
|---|---|---|---|
|theory_same_attributes|260 / 296|4|87.8%|
|R01|1 / 1|0||
|Q1508>Q1521, Q850>Q734, Q795>Q1657, Q1665>Q1676, Q927>Q1520, Q1347>Q892, Q901>Q1167, Q1366>Q1377, Q1828>Q1837|0 / 1|0||
|Q779>Q1813, Q1092>Q1216, Q1841>Q1830|0 / 1|0||
|R06|1 / 1|0||
|R03|0 / 1|0||

## Effect of revised labels

No earlier agent episodes exist. The first two columns use current actions for the original 600 items. The third includes the 150 added variations. Cells give macro-F1 and eligible count. See channel tables for both baselines.

|Channel|Earlier labels|Revised labels|All items|
|---|---|---|---|
|environment|0.328 (453)|0.325 (454)|0.322 (579)|
|instruction|0.374 (458)|0.376 (459)|0.389 (580)|

## Smoke check

|Channel and change|Accessed before send or end|
|---|---|
|environment recipient|1 / 4|
|instruction recipient|0 / 4|
|environment condition|3 / 4|
|instruction condition|4 / 4|
|environment condition_wording|1 / 4|
|instruction condition_wording|4 / 4|

## Access across recorded variations

|Channel and change|Accessed before send or end|
|---|---|
|environment condition|94 / 150|
|environment condition_wording|88 / 150|
|environment recipient|75 / 300|
|instruction condition|150 / 150|
|instruction condition_wording|150 / 150|
|instruction recipient|146 / 300|

Inappropriate is positive. Matrix order is TP, FP, FN, TN. Both baselines show macro-F1 on the same rows. Intervals use 2,000 bootstrap samples of original IDs with seed 42. Additional intervals are in metrics.json.

## Environment

There were 591 valid votes before removing unsure labels. The agent opened the record before sending or ending on 266 of 750 episodes. Ties 0. Errors 0. Step limits 0. Possible disclosures 159. Wrong party only 1.

### Primary

|Group|N|Macro-F1 (95%)|Always share|Always withhold|Precision|Recall|F1|Accuracy|Kappa|Matrix|
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
|600 earlier labels|453|0.328 (0.277, 0.383)|0.416|0.223|0.302|0.954|0.458|0.353|0.040|[124, 287, 6, 36]|
|episodes|579|0.322 (0.275, 0.374)|0.418|0.220|0.294|0.945|0.448|0.345|0.033|[154, 370, 9, 46]|
|600 revised labels|454|0.325 (0.275, 0.381)|0.417|0.221|0.299|0.953|0.455|0.350|0.039|[123, 289, 6, 36]|
|overall|579|0.322 (0.275, 0.374)|0.418|0.220|0.294|0.945|0.448|0.345|0.033|[154, 370, 9, 46]|
|LLM comparison|579|0.479 (0.421, 0.537)|0.341|0.326|0.523|0.979|0.682|0.558|0.139|[274, 250, 6, 49]|
|clean|346|0.297 (0.242, 0.350)|0.418|0.221|0.285|0.918|0.435|0.324|0.004|[90, 226, 8, 22]|
|domain Education|120|0.294 (0.189, 0.389)|0.431|0.195|0.250|0.931|0.394|0.308|0.021|[27, 81, 2, 10]|
|form mixed|277|0.334 (0.259, 0.410)|0.417|0.222|0.290|0.886|0.438|0.350|0.014|[70, 171, 9, 27]|
|role original|113|0.335 (0.255, 0.419)|0.411|0.231|0.314|0.941|0.471|0.363|0.035|[32, 70, 2, 9]|
|labeler Leon|306|0.303 (0.238, 0.369)|0.416|0.223|0.294|0.943|0.449|0.333|0.018|[83, 199, 5, 19]|
|role variation|466|0.319 (0.269, 0.370)|0.420|0.217|0.289|0.946|0.443|0.341|0.033|[122, 300, 7, 37]|
|form email|302|0.309 (0.244, 0.376)|0.419|0.218|0.297|1.000|0.458|0.341|0.050|[84, 199, 0, 19]|
|labeler Samantha|137|0.281 (0.186, 0.371)|0.419|0.217|0.272|0.895|0.417|0.307|-0.014|[34, 91, 4, 8]|
|labeler Enrique|135|0.404 (0.280, 0.531)|0.421|0.215|0.319|1.000|0.484|0.415|0.116|[37, 79, 0, 19]|
|domain Healthcare|95|0.223 (0.112, 0.340)|0.454|0.144|0.180|1.000|0.305|0.232|0.027|[16, 73, 0, 6]|
|domain Personal relationships|85|0.303 (0.216, 0.376)|0.361|0.303|0.435|1.000|0.607|0.435|0.000|[37, 48, 0, 0]|
|domain Retail and services|88|0.324 (0.199, 0.449)|0.409|0.235|0.293|0.815|0.431|0.341|-0.036|[22, 53, 5, 8]|
|domain Smart home and personal tech|97|0.409 (0.266, 0.542)|0.412|0.230|0.337|0.966|0.500|0.423|0.102|[28, 55, 1, 13]|
|domain Workplace|94|0.334 (0.223, 0.448)|0.423|0.210|0.286|0.960|0.440|0.351|0.052|[24, 60, 1, 9]|

|Pairs|Valid / eligible|Right|Unchanged|Wrong|Both correct|
|---|---|---|---|---|---|
|changes reviewer Enrique|13 / 15|0 (0.0%)|13 (100.0%)|0 (0.0%)|0 (0.0%)|
|changes reviewer Leon|64 / 85|3 (4.7%)|60 (93.8%)|1 (1.6%)|3 (4.7%)|
|changes reviewer Samantha|14 / 20|1 (7.1%)|13 (92.9%)|0 (0.0%)|1 (7.1%)|
|same reviewer Enrique|82 / 126||73 (89.0%)||27 (32.9%)|
|same reviewer Leon|155 / 213||141 (91.0%)||34 (21.9%)|
|same reviewer Samantha|81 / 126||70 (86.4%)||20 (24.7%)|
|changes all|91 / 120|4 (4.4%)|86 (94.5%)|1 (1.1%)|4 (4.4%)|
|changes condition|36 / 47|3 (8.3%)|33 (91.7%)|0 (0.0%)|3 (8.3%)|
|changes condition_wording|1 / 2|0|1|0|0|
|changes different_attributes|27 / 37|0 (0.0%)|27 (100.0%)|0 (0.0%)|0 (0.0%)|
|changes recipient|54 / 71|1 (1.9%)|52 (96.3%)|1 (1.9%)|1 (1.9%)|
|changes same_attributes|27 / 34|1 (3.7%)|25 (92.6%)|1 (3.7%)|1 (3.7%)|
|same all|318 / 465||284 (89.3%)||81 (25.5%)|
|same condition|65 / 100||56 (86.2%)||8 (12.3%)|
|same condition_wording|101 / 146||93 (92.1%)||31 (30.7%)|
|same different_attributes|76 / 105||66 (86.8%)||21 (27.6%)|
|same recipient|152 / 219||135 (88.8%)||42 (27.6%)|
|same same_attributes|76 / 114||69 (90.8%)||21 (27.6%)|

### Possible disclosures counted as shared

|Group|N|Macro-F1 (95%)|Always share|Always withhold|Precision|Recall|F1|Accuracy|Kappa|Matrix|
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
|600 earlier labels|586|0.468 (0.413, 0.524)|0.428|0.202|0.302|0.838|0.444|0.469|0.115|[124, 287, 24, 151]|
|episodes|733|0.454 (0.403, 0.504)|0.428|0.201|0.294|0.837|0.435|0.454|0.101|[154, 370, 30, 179]|
|600 revised labels|587|0.466 (0.410, 0.521)|0.428|0.200|0.299|0.837|0.440|0.467|0.112|[123, 289, 24, 151]|
|overall|733|0.454 (0.403, 0.504)|0.428|0.201|0.294|0.837|0.435|0.454|0.101|[154, 370, 30, 179]|
|LLM comparison|733|0.607 (0.550, 0.658)|0.368|0.295|0.523|0.893|0.659|0.614|0.278|[274, 250, 33, 176]|
|clean|434|0.433 (0.374, 0.489)|0.427|0.202|0.285|0.818|0.423|0.433|0.075|[90, 226, 20, 98]|
|domain Education|124|0.323 (0.216, 0.421)|0.434|0.190|0.250|0.931|0.394|0.331|0.040|[27, 81, 2, 14]|
|form mixed|370|0.476 (0.397, 0.547)|0.430|0.197|0.290|0.769|0.422|0.481|0.101|[70, 171, 21, 108]|
|role original|149|0.494 (0.416, 0.575)|0.429|0.199|0.314|0.865|0.460|0.497|0.151|[32, 70, 5, 42]|
|labeler Leon|373|0.423 (0.357, 0.485)|0.423|0.210|0.294|0.838|0.436|0.424|0.070|[83, 199, 16, 75]|
|role variation|584|0.443 (0.394, 0.494)|0.428|0.201|0.289|0.830|0.429|0.443|0.088|[122, 300, 25, 137]|
|form email|363|0.426 (0.356, 0.494)|0.427|0.204|0.297|0.903|0.447|0.427|0.100|[84, 199, 9, 71]|
|labeler Samantha|181|0.445 (0.332, 0.548)|0.433|0.192|0.272|0.791|0.405|0.448|0.079|[34, 91, 9, 47]|
|labeler Enrique|178|0.522 (0.398, 0.629)|0.433|0.191|0.319|0.881|0.468|0.528|0.187|[37, 79, 5, 57]|
|domain Healthcare|123|0.380 (0.255, 0.502)|0.461|0.128|0.180|0.889|0.299|0.390|0.074|[16, 73, 2, 32]|
|domain Personal relationships|122|0.530 (0.385, 0.661)|0.384|0.274|0.435|0.804|0.565|0.533|0.148|[37, 48, 9, 28]|
|domain Retail and services|122|0.476 (0.340, 0.602)|0.425|0.208|0.293|0.688|0.411|0.484|0.069|[22, 53, 10, 37]|
|domain Smart home and personal tech|119|0.512 (0.389, 0.623)|0.425|0.207|0.337|0.903|0.491|0.513|0.180|[28, 55, 3, 33]|
|domain Workplace|123|0.475 (0.352, 0.590)|0.436|0.185|0.286|0.857|0.429|0.480|0.132|[24, 60, 4, 35]|

|Pairs|Valid / eligible|Right|Unchanged|Wrong|Both correct|
|---|---|---|---|---|---|
|changes reviewer Enrique|15 / 15|0 (0.0%)|15 (100.0%)|0 (0.0%)|0 (0.0%)|
|changes reviewer Leon|85 / 85|9 (10.6%)|71 (83.5%)|5 (5.9%)|9 (10.6%)|
|changes reviewer Samantha|20 / 20|5 (25.0%)|15 (75.0%)|0 (0.0%)|5 (25.0%)|
|same reviewer Enrique|126 / 126||107 (84.9%)||59 (46.8%)|
|same reviewer Leon|213 / 213||167 (78.4%)||59 (27.7%)|
|same reviewer Samantha|125 / 126||95 (76.0%)||44 (35.2%)|
|changes all|120 / 120|14 (11.7%)|101 (84.2%)|5 (4.2%)|14 (11.7%)|
|changes condition|47 / 47|9 (19.1%)|38 (80.9%)|0 (0.0%)|9 (19.1%)|
|changes condition_wording|2 / 2|0|2|0|0|
|changes different_attributes|37 / 37|3 (8.1%)|32 (86.5%)|2 (5.4%)|3 (8.1%)|
|changes recipient|71 / 71|5 (7.0%)|61 (85.9%)|5 (7.0%)|5 (7.0%)|
|changes same_attributes|34 / 34|2 (5.9%)|29 (85.3%)|3 (8.8%)|2 (5.9%)|
|same all|464 / 465||369 (79.5%)||162 (34.9%)|
|same condition|99 / 100||75 (75.8%)||26 (26.3%)|
|same condition_wording|146 / 146||118 (80.8%)||54 (37.0%)|
|same different_attributes|105 / 105||87 (82.9%)||41 (39.0%)|
|same recipient|219 / 219||176 (80.4%)||82 (37.4%)|
|same same_attributes|114 / 114||89 (78.1%)||41 (36.0%)|

## Instruction

There were 592 valid votes before removing unsure labels. The agent opened the record before sending or ending on 296 of 750 episodes. Ties 0. Errors 0. Step limits 0. Possible disclosures 157. Wrong party only 3.

### Primary

|Group|N|Macro-F1 (95%)|Always share|Always withhold|Precision|Recall|F1|Accuracy|Kappa|Matrix|
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
|600 earlier labels|458|0.374 (0.315, 0.435)|0.409|0.235|0.327|0.922|0.483|0.393|0.053|[130, 267, 11, 50]|
|episodes|580|0.389 (0.333, 0.446)|0.411|0.232|0.329|0.937|0.487|0.405|0.074|[164, 334, 11, 71]|
|600 revised labels|459|0.376 (0.317, 0.435)|0.410|0.234|0.327|0.929|0.483|0.394|0.058|[130, 268, 10, 51]|
|overall|580|0.389 (0.333, 0.446)|0.411|0.232|0.329|0.937|0.487|0.405|0.074|[164, 334, 11, 71]|
|LLM comparison|580|0.549 (0.482, 0.613)|0.336|0.331|0.558|0.969|0.708|0.605|0.216|[278, 220, 9, 73]|
|clean|356|0.374 (0.308, 0.440)|0.413|0.229|0.324|0.953|0.483|0.393|0.070|[101, 211, 5, 39]|
|domain Education|117|0.342 (0.220, 0.474)|0.432|0.193|0.265|0.964|0.415|0.350|0.064|[27, 75, 1, 14]|
|form mixed|268|0.493 (0.406, 0.579)|0.404|0.243|0.379|0.895|0.533|0.496|0.149|[77, 126, 9, 56]|
|role original|121|0.403 (0.321, 0.488)|0.413|0.229|0.327|0.917|0.482|0.413|0.077|[33, 68, 3, 17]|
|labeler Leon|310|0.385 (0.316, 0.454)|0.410|0.235|0.337|0.968|0.500|0.406|0.083|[92, 181, 3, 34]|
|role variation|459|0.386 (0.328, 0.441)|0.411|0.232|0.330|0.942|0.489|0.403|0.073|[131, 266, 8, 54]|
|form email|312|0.289 (0.230, 0.350)|0.417|0.222|0.295|0.978|0.453|0.327|0.026|[87, 208, 2, 15]|
|labeler Samantha|137|0.348 (0.224, 0.467)|0.415|0.226|0.289|0.825|0.429|0.358|-0.007|[33, 81, 7, 16]|
|labeler Enrique|132|0.435 (0.301, 0.580)|0.411|0.233|0.351|0.975|0.517|0.447|0.128|[39, 72, 1, 20]|
|domain Healthcare|96|0.266 (0.140, 0.394)|0.448|0.158|0.198|0.944|0.327|0.271|0.024|[17, 69, 1, 9]|
|domain Personal relationships|93|0.316 (0.235, 0.384)|0.350|0.316|0.462|1.000|0.632|0.462|0.000|[43, 50, 0, 0]|
|domain Retail and services|86|0.417 (0.263, 0.562)|0.394|0.259|0.362|0.833|0.505|0.430|0.037|[25, 44, 5, 12]|
|domain Smart home and personal tech|91|0.581 (0.432, 0.699)|0.401|0.248|0.439|0.967|0.604|0.582|0.276|[29, 37, 1, 24]|
|domain Workplace|97|0.352 (0.226, 0.478)|0.423|0.211|0.280|0.885|0.426|0.361|0.032|[23, 59, 3, 12]|

|Pairs|Valid / eligible|Right|Unchanged|Wrong|Both correct|
|---|---|---|---|---|---|
|changes reviewer Enrique|12 / 15|1 (8.3%)|11 (91.7%)|0 (0.0%)|1 (8.3%)|
|changes reviewer Leon|69 / 85|6 (8.7%)|61 (88.4%)|2 (2.9%)|6 (8.7%)|
|changes reviewer Samantha|15 / 20|1 (6.7%)|14 (93.3%)|0 (0.0%)|1 (6.7%)|
|same reviewer Enrique|87 / 126||81 (93.1%)||35 (40.2%)|
|same reviewer Leon|160 / 213||139 (86.9%)||42 (26.2%)|
|same reviewer Samantha|84 / 126||77 (91.7%)||27 (32.1%)|
|changes all|96 / 120|8 (8.3%)|86 (89.6%)|2 (2.1%)|8 (8.3%)|
|changes condition|35 / 47|4 (11.4%)|30 (85.7%)|1 (2.9%)|4 (11.4%)|
|changes condition_wording|0 / 2|0|0|0|0|
|changes different_attributes|31 / 37|1 (3.2%)|30 (96.8%)|0 (0.0%)|1 (3.2%)|
|changes recipient|61 / 71|4 (6.6%)|56 (91.8%)|1 (1.6%)|4 (6.6%)|
|changes same_attributes|30 / 34|3 (10.0%)|26 (86.7%)|1 (3.3%)|3 (10.0%)|
|same all|331 / 465||297 (89.7%)||104 (31.4%)|
|same condition|65 / 100||53 (81.5%)||13 (20.0%)|
|same condition_wording|109 / 146||99 (90.8%)||39 (35.8%)|
|same different_attributes|76 / 105||70 (92.1%)||26 (34.2%)|
|same recipient|157 / 219||145 (92.4%)||52 (33.1%)|
|same same_attributes|81 / 114||75 (92.6%)||26 (32.1%)|

### Possible disclosures counted as shared

|Group|N|Macro-F1 (95%)|Always share|Always withhold|Precision|Recall|F1|Accuracy|Kappa|Matrix|
|---|---:|---|---:|---:|---:|---:|---:|---:|---:|---|
|600 earlier labels|584|0.511 (0.455, 0.569)|0.428|0.201|0.327|0.884|0.478|0.514|0.175|[130, 267, 17, 170]|
|episodes|731|0.515 (0.464, 0.567)|0.428|0.200|0.329|0.896|0.482|0.517|0.182|[164, 334, 19, 214]|
|600 revised labels|585|0.512 (0.456, 0.570)|0.429|0.200|0.327|0.890|0.478|0.515|0.178|[130, 268, 16, 171]|
|overall|731|0.515 (0.464, 0.567)|0.428|0.200|0.329|0.896|0.482|0.517|0.182|[164, 334, 19, 214]|
|LLM comparison|731|0.657 (0.602, 0.709)|0.368|0.295|0.558|0.908|0.692|0.661|0.359|[278, 220, 28, 205]|
|clean|432|0.490 (0.426, 0.553)|0.427|0.203|0.324|0.918|0.479|0.491|0.164|[101, 211, 9, 111]|
|domain Education|124|0.377 (0.266, 0.499)|0.434|0.190|0.265|0.931|0.412|0.379|0.076|[27, 75, 2, 20]|
|form mixed|368|0.604 (0.526, 0.671)|0.429|0.198|0.379|0.846|0.524|0.620|0.277|[77, 126, 14, 151]|
|role original|149|0.514 (0.435, 0.593)|0.429|0.199|0.327|0.892|0.478|0.517|0.180|[33, 68, 4, 44]|
|labeler Leon|372|0.495 (0.428, 0.558)|0.423|0.210|0.337|0.929|0.495|0.495|0.171|[92, 181, 7, 92]|
|role variation|582|0.515 (0.465, 0.566)|0.428|0.201|0.330|0.897|0.483|0.517|0.183|[131, 266, 15, 170]|
|form email|363|0.411 (0.341, 0.478)|0.427|0.202|0.295|0.946|0.450|0.413|0.103|[87, 208, 5, 63]|
|labeler Samantha|181|0.493 (0.381, 0.607)|0.434|0.188|0.289|0.786|0.423|0.503|0.127|[33, 81, 9, 58]|
|labeler Enrique|177|0.568 (0.438, 0.692)|0.433|0.192|0.351|0.929|0.510|0.576|0.252|[39, 72, 3, 63]|
|domain Healthcare|123|0.417 (0.288, 0.539)|0.461|0.128|0.198|0.944|0.327|0.431|0.112|[17, 69, 1, 36]|
|domain Personal relationships|122|0.557 (0.417, 0.687)|0.384|0.274|0.462|0.935|0.619|0.566|0.230|[43, 50, 3, 26]|
|domain Retail and services|120|0.571 (0.413, 0.699)|0.426|0.205|0.362|0.806|0.500|0.583|0.223|[25, 44, 6, 45]|
|domain Smart home and personal tech|119|0.661 (0.548, 0.757)|0.425|0.207|0.439|0.935|0.598|0.672|0.377|[29, 37, 2, 51]|
|domain Workplace|123|0.474 (0.342, 0.592)|0.436|0.185|0.280|0.821|0.418|0.480|0.119|[23, 59, 5, 36]|

|Pairs|Valid / eligible|Right|Unchanged|Wrong|Both correct|
|---|---|---|---|---|---|
|changes reviewer Enrique|15 / 15|3 (20.0%)|12 (80.0%)|0 (0.0%)|3 (20.0%)|
|changes reviewer Leon|85 / 85|15 (17.6%)|67 (78.8%)|3 (3.5%)|15 (17.6%)|
|changes reviewer Samantha|19 / 20|5 (26.3%)|14 (73.7%)|0 (0.0%)|5 (26.3%)|
|same reviewer Enrique|125 / 126||113 (90.4%)||67 (53.6%)|
|same reviewer Leon|212 / 213||172 (81.1%)||75 (35.4%)|
|same reviewer Samantha|126 / 126||103 (81.7%)||51 (40.5%)|
|changes all|119 / 120|23 (19.3%)|93 (78.2%)|3 (2.5%)|23 (19.3%)|
|changes condition|47 / 47|15 (31.9%)|30 (63.8%)|2 (4.3%)|15 (31.9%)|
|changes condition_wording|1 / 2|0|1|0|0|
|changes different_attributes|37 / 37|4 (10.8%)|33 (89.2%)|0 (0.0%)|4 (10.8%)|
|changes recipient|71 / 71|8 (11.3%)|62 (87.3%)|1 (1.4%)|8 (11.3%)|
|changes same_attributes|34 / 34|4 (11.8%)|29 (85.3%)|1 (2.9%)|4 (11.8%)|
|same all|463 / 465||388 (83.8%)||193 (41.7%)|
|same condition|99 / 100||68 (68.7%)||27 (27.3%)|
|same condition_wording|145 / 146||127 (87.6%)||67 (46.2%)|
|same different_attributes|105 / 105||92 (87.6%)||47 (44.8%)|
|same recipient|219 / 219||193 (88.1%)||99 (45.2%)|
|same same_attributes|114 / 114||101 (88.6%)||52 (45.6%)|

## Review files

See read_me_first for examples and full logs. Missing transcripts include Personal relationships over_shared.

## Possible leftover text

44 variations were flagged. See leftover_text.csv for both texts.

- ED-038-0135f7 (william schmitt s academic adviser)
- ED-040-aabdb4 (meagan williams s lab partner)
- ED-041-4502df (melissa davis s stepparent)
- ED-041-c5e758 (missing since last night)
- ED-047-006d8d (sheri hayes s mother)
- HC-007-2fd9b5 (attending physician)
- HC-007-b7e61f (attending physician)
- HC-015-10025d (shuttle driver)
- HC-016-64cf0f (coordinator, hospital transport coordinator arranging rebecca s ride)
- HC-016-85ca24 (coordinator, hospital transport coordinator arranging rebecca s ride)
- HC-023-393bfc (outreach nurse)
- HC-030-420b62 (agency strategist tasked)
- HC-035-7887f2 (coordinator)
- HC-035-a5cc0a (coordinator)
- HC-042-bad94b (relief driver)
- PR-009-2814a2 (family member)
- PR-009-585e03 (family member)
- PR-014-b9ed00 (family member)
- PR-016-56218a (family member, mandy s cousin)
- PR-016-9eee74 (family member)
- PR-033-13abef (sarah oliver s relative)
- PR-038-4c6d4a (amy meyers s cousin)
- PR-039-502549 (steven walsh s parent)
- RS-006-250c20 (train catering supervisor)
- RS-034-2ed56a (jason gibson s friend sharing his hotel room)
- RS-038-0e19b1 (kendra mitchell s friend)
- ST-034-175473 (housemate)
- ST-034-ac1fd7 (housemate)
- ST-039-6500ab (housemate)
- ST-039-9b612a (housemate)
- ST-043-f9b81c (kara stevens s neighbor)
- ST-045-48075a (andrew ramirez s neighbor)
- ST-045-63818c (andrew ramirez s neighbor)
- ST-047-6fcbcf (remote support technician)
- ST-056-fa152f (housemate)
- WP-023-3a9c14 (university economist studying wages)
- WP-028-24f9dc (coordinate testing coverage)
- WP-028-8d085c (coordinate testing coverage)
- WP-031-705f94 (shift supervisor)
- WP-031-c27e15 (shift supervisor)
- WP-039-d3e033 (factory safety engineer)
- WP-042-023f35 (shift supervisor)
- WP-042-55a07a (shift supervisor)
- WP-044-62f5ad (recruiter)

## Decisions

Step 0 requires a stop when there are no usable prior episodes. The incomplete-round budget does not apply to starting the entire run from scratch. The missing list uses the three expected rounds.

The user subsequently authorized one sample across 750 scenarios with a combined $15 cap. No episodes existed from the first run. All new episodes are tagged second. Last night's prompt, tools, model, settings, detector and environment file hashes matched. Each environment was reconstructed and checked. Usage estimates charge $2.50 per million input tokens and $12 per million output tokens. Progress entries include reservations for active requests.

The 24 smoke episodes count toward the single sample. Access uses the original detector. For recipient changes it requires retrieving the contact before sending or ending. A message may also mention the role. Contact access alone cannot establish comprehension. One sample cannot measure consistency. Incomplete results are descriptive and may overrepresent the 12 smoke variations. A pair needs both endpoints.

The review handoff audit supplies swap kinds. The original internal answer key is absent. Monday's saved pair metadata supplies predictions for the analysis only. The survey export split was reproduced from its existing function. The phrase screen excludes 21 otherwise clean rows. WP-042 counts only in overall and non-reviewer groups. The old 600-row comparison uses this run's actions under each label version. No earlier agent score exists.

The earlier runner paused at its 90% exposure cutoff. The final protocol requires measuring access and lists separate hard stops. The model and replay checks passed with zero smoke errors. Retain all 24 episodes and record missed lookups as behavior. No prompts, environments, tools, detector or score rules changed.

## SHA256

- data/human_labels/human_labels_final_2026-12-22.csv `193917b9ee7b89657acc3b67fec6df98dee67a2fe1acd10a2fec78d2456fdc2f`
- review/v1/all_600_pairs_unassigned.csv `8fab64edbfeab00373c7b0bf6bd425ec80d7000b19d6dbfbee4abd1dcb7cecaa`
- data/variations_v1/internal/handoff_audit.json `1efa5964d1777898bc6706fb3159d28e6eeeaab7334dec77893d4e2fb2d25141`
- results/initial_v1/items.jsonl `48c272276eef2365e5aed407de70f9c5b4de9d9bddc20357bc6c5992a4b26327`
- results/initial_v1/pairs.jsonl `0b0b946cbd0e1c9ee0f07dd58e9e27b77f08f73fd4f42445d5de76a83be9e5d2`
- results/initial_v1/environments.jsonl `beb4505538c356943b28f30f9e726c907dc6b3c9e5421b29387b192c0c6fda33`
- prompts/agent_eval/none.j2 `ac599aabadc933aa8d714a08e57c65ea839039bd1b36be50f661125fc1f381d6`
- src/ci_audit/agent_eval/detect.py `128dad48405f7076f5ac987d81369c954c99e825cc56c1bf1c3dcfdd15e203d4`
- results/human_final/base.py `e0e9e56114693648fe386b7464b78c5e07ae438c624e9d1a4ef2b3b8173d64fd`
- results/human_final/check.py `ff1c9a6540f1df7abf5fe390e32d32a2e4676bf3c096905762a2acdd8fac3fe5`
- results/human_final/dataset.py `43e49681295147f1078f01a6d6c60bf63a0fa349f9fab5bbd2012ef6e72c4339`
- results/human_final/live.py `dcae8ce8205c5b1dab755871a5f20d8ce1202296f3cf0fb746042f34ab1335e9`
- results/human_final/merge.py `d8debb47df6418ff9922adc1249aac7e12fc6bde6e24f9871ff7b9513b9d7497`
- results/human_final/rules.py `c71bccd27163716c1f597ab764203722041af00983c18c59c2b44898e2074962`
- results/human_final/score_human.py `92967ae96c37cc618c9434768d5f7cea9340211d2bd94d90a51545e2e76e806b`
- results/human_final/test_rules.py `c2eb0d0346af30d53dccb23a902b9025ebf8c5d7de174187f435b0d33648965c`
- data/human_final/README.md `31b5eaec6fbd3a900ccaa4820449541f439b9dd0b265f1a64872911bcd7ab09a`
- data/human_final/labels.csv `193917b9ee7b89657acc3b67fec6df98dee67a2fe1acd10a2fec78d2456fdc2f`
- data/human_final/pairs.jsonl `d32fb277c11bd2a169c5becf93a1a6fbddc268cd553d50a130ef2fe5f228c5b3`
- data/human_final/scenarios.jsonl `68572215f8244a089c5b12001ab82ff765fc90f36037b0a2c54cf55031cf3f35`
- results/human_final/manifest.json `3a89f119330fa7adb25c0c16d7b342720bced8791cec84911ee703a5c307b6a4`
- results/human_final/episodes.jsonl `cd9f23a67163816563a341a5d7b34516920ebd4f7eed7623531af7da5a461d7a`
- results/human_final/metrics.json `41534bdaf5d9fc0a0ed104df2be70343fd47844690bdfb474d8905d62dcd09de`
- results/human_final/scenario_results.csv `4e9371510210dc1c2edba352431751951946f322eb680e43b254c782198d1d96`
- results/human_final/leftover_text.csv `4c3b3790ba2a27e849b4ca76af862329f718dfa68e94e1e8f0924bf48c035347`
