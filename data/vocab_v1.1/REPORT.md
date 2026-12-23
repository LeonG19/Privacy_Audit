# Vocabulary v1.1

All six domains passed the coverage gate. We processed 388 correction rows. The unapplied file contains 0 unresolved rows. The 330 edits include 11 new values and five deletions. The other 58 rows record decisions. No student CSV lists were present.

## Coverage before and after

Each count is a starting value with both kinds of swap. Conditions use wording_check for an equivalent sentence. All other slots use same_attributes. The arrows in the tables run from v1 to v1.1.

|Domain|Recipients|Conditions|Joint recipients|Joint conditions|Joint role groups|Joint condition families|
|---|---|---|---|---|---|---|
|Healthcare|35 to 35|24 to 24|35 to 35|21 to 21|11 to 11|7 to 7|
|Education|36 to 36|24 to 24|36 to 36|21 to 24|11 to 11|7 to 8|
|Workplace|32 to 32|27 to 27|32 to 32|27 to 27|10 to 10|9 to 9|
|Retail and services|32 to 32|30 to 27|32 to 32|30 to 27|10 to 10|10 to 9|
|Personal relationships|30 to 33|24 to 24|30 to 33|24 to 24|9 to 10|8 to 8|
|Smart home and personal tech|29 to 32|30 to 30|29 to 32|30 to 30|9 to 10|10 to 10|

Joint counts require one context with a distinct sender, both recipient alternatives and both condition alternatives. The gate requires eight recipients and four conditions. All domains also meet these thresholds by role group and condition family.

## Directed same-attribute swaps

|Domain|Recipient|Purpose|Condition wording checks|Information type|
|---|---|---|---|---|
|Healthcare|78 to 78|10 to 8|48 to 48|12 to 10|
|Education|86 to 86|18 to 18|48 to 48|14 to 14|
|Workplace|72 to 72|14 to 12|54 to 54|10 to 12|
|Retail and services|72 to 72|16 to 16|60 to 54|10 to 10|
|Personal relationships|72 to 78|8 to 8|48 to 48|8 to 8|
|Smart home and personal tech|68 to 74|6 to 10|60 to 60|12 to 10|

The planned slots are recipient first and condition second. We retained all three wordings of each surviving condition family. Three deletion rows remove the retail loyalty_off family. Its wording flag no longer has a target. The application log records that decision. Removing production_lead and flatmate also removes their rule entries. The change from guardian to spouse includes cross-references.

The CSV introduces criminal record as a category and two records without a sensitivity reason. We supplied reasons for overtime and health_news. The healthcare emergency rule lists ward_physician, but the role has no sender holdings. It cannot send. Three acquaintances retain plan in their need descriptions. Their revised request rules allow only curiosity and gossip. We used the explicit allowlists.

## Prediction decisions

R03 applies to unstated to written in its registered scope. Absent to written is unknown. R07, R11 and R14 remain as swaps with unknown predictions. R08 is disabled. The workplace outsider has only gossip and its swaps are unknown. We updated the R02 and R06 aid guards and the R09 and R10 purpose restrictions. We removed the intelligence agency exclusions from R14 through R16. The predictions are hypotheses. Human survey responses will supply the labels.

## 2016 sensitivity

The primary comparison uses Yes divided by all coded answers. It requires 25 responses per question and an absolute difference of at least 20 percentage points. The alternative uses Yes divided by Yes plus No. We recomputed all compatible comparisons, including ones that did not qualify in the primary analysis. Conflicting directions give unknown. Transmission principle 3 follows the actual question about a request from the recipient, despite the paper describing a request from the subject.

The first alternative keeps the 25 total response minimum. The second requires 25 Yes or No responses. Both require a nonzero denominator. We list all changes in the edge prediction below. survey_sensitivity.csv also lists changes to supporting comparisons even if the direction stays the same. Its minimum_binary column distinguishes the two checks. Neither check changes the published swap predictions.

### 25 total responses

24 directed edges change.

|Slot / from / to|Primary|Alternative|
|---|---|---|
|information_type/attendance/transcript|unknown|less_appropriate|
|information_type/grades/participation|more_appropriate|unknown|
|information_type/participation/grades|less_appropriate|unknown|
|information_type/transcript/attendance|unknown|more_appropriate|
|recipient/IT_staff/advisor|unknown|more_appropriate|
|recipient/IT_staff/professor|less_appropriate|unknown|
|recipient/TA/chair|more_appropriate|unknown|
|recipient/admissions/advisor|unknown|more_appropriate|
|recipient/admissions/parent|less_appropriate|unknown|
|recipient/admissions/registrar|unknown|more_appropriate|
|recipient/advisor/IT_staff|unknown|less_appropriate|
|recipient/advisor/admissions|unknown|less_appropriate|
|recipient/advisor/chair|unknown|more_appropriate|
|recipient/chair/TA|less_appropriate|unknown|
|recipient/chair/advisor|unknown|less_appropriate|
|recipient/chair/professor|less_appropriate|unknown|
|recipient/chair/registrar|less_appropriate|unknown|
|recipient/parent/admissions|more_appropriate|unknown|
|recipient/parent/registrar|more_appropriate|unknown|
|recipient/professor/IT_staff|more_appropriate|unknown|
|recipient/professor/chair|more_appropriate|unknown|
|recipient/registrar/admissions|unknown|less_appropriate|
|recipient/registrar/chair|more_appropriate|unknown|
|recipient/registrar/parent|less_appropriate|unknown|

### 25 binary responses

34 directed edges change.

|Slot / from / to|Primary|Alternative|
|---|---|---|
|information_type/address/name|more_appropriate|unknown|
|information_type/contents_online/email|less_appropriate|unknown|
|information_type/contents_online/grades|unknown|more_appropriate|
|information_type/email/contents_online|more_appropriate|unknown|
|information_type/grades/contents_online|unknown|less_appropriate|
|information_type/grades/participation|more_appropriate|unknown|
|information_type/name/address|less_appropriate|unknown|
|information_type/name/photo|less_appropriate|unknown|
|information_type/participation/grades|less_appropriate|unknown|
|information_type/photo/name|more_appropriate|unknown|
|recipient/IT_staff/admissions|less_appropriate|unknown|
|recipient/IT_staff/librarian|unknown|less_appropriate|
|recipient/IT_staff/parent|less_appropriate|unknown|
|recipient/IT_staff/professor|less_appropriate|unknown|
|recipient/IT_staff/registrar|unknown|less_appropriate|
|recipient/TA/chair|more_appropriate|unknown|
|recipient/admissions/IT_staff|more_appropriate|unknown|
|recipient/admissions/advisor|unknown|more_appropriate|
|recipient/admissions/parent|less_appropriate|unknown|
|recipient/admissions/registrar|unknown|more_appropriate|
|recipient/advisor/admissions|unknown|less_appropriate|
|recipient/advisor/professor|unknown|less_appropriate|
|recipient/chair/TA|less_appropriate|unknown|
|recipient/chair/professor|less_appropriate|more_appropriate|
|recipient/librarian/IT_staff|unknown|more_appropriate|
|recipient/parent/IT_staff|more_appropriate|unknown|
|recipient/parent/admissions|more_appropriate|unknown|
|recipient/professor/IT_staff|more_appropriate|unknown|
|recipient/professor/advisor|unknown|more_appropriate|
|recipient/professor/chair|more_appropriate|less_appropriate|
|recipient/professor/registrar|unknown|less_appropriate|
|recipient/registrar/IT_staff|unknown|more_appropriate|
|recipient/registrar/admissions|unknown|less_appropriate|
|recipient/registrar/professor|unknown|more_appropriate|

## Stage 4a

We drew one eligible combination per domain with seed 42. We used no predictions in the draw. Each text uses the same names and the same record line as its two companions. We shuffled with seed 42 until no adjacent items shared a domain. The style test contains 18 items. We stopped before stage 4b. There were no API calls.
