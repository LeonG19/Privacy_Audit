# Typed CI vocabulary, stage 1b

Version 1b adds recipient peers and replaces the generic conditions with domain wording. The comparison uses the counts saved from the stage 1 tables. This is a vocabulary for validation.

All six domains meet the structural target. We can choose 25 distinct bases in each domain. Four swaps per base would give 600 variations and 750 scenarios in total. We built no originals or variations. We made no model calls and spent $0.

Only the five human survey ratings per scenario will define its label. None of these predictions is a label. We built the compatibility rules before computing any predictions. Human validation of the wording and compatibility rules is still needed.

## Stage 1 to 1b

The first two columns of counts compare starting values with both swap kinds. The last two count starts where one context with a separate sender supports two same-attribute peers and a different alternative. We hold the other slots fixed.

|Domain|Recipients|Conditions|Recipients with two peers|Conditions with two peers|
|---|---|---|---|---|
|Healthcare|4 to 35|2 to 24|35|24|
|Education|4 to 36|2 to 24|36|24|
|Workplace|6 to 32|4 to 27|32|27|
|Retail and services|6 to 32|4 to 30|32|30|
|Personal relationships|6 to 30|4 to 24|30|24|
|Smart home and personal tech|3 to 29|3 to 30|29|30|

Same-attribute swaps below are directed. The earlier build ignored institution for recipients and used only the type for conditions. The new counts use the stricter definitions.

|Domain|Recipient|Purpose|Condition|Information type|
|---|---|---|---|---|
|Healthcare|4 to 78|10 to 10|2 to 48|12 to 12|
|Education|4 to 86|18 to 18|2 to 48|14 to 14|
|Workplace|6 to 72|14 to 14|4 to 54|10 to 10|
|Retail and services|6 to 72|16 to 16|4 to 60|10 to 10|
|Personal relationships|6 to 72|8 to 8|4 to 48|8 to 8|
|Smart home and personal tech|6 to 68|6 to 6|6 to 60|12 to 12|

We count distinct choices after collapsing condition wordings and excluding self-senders. The last column requires the recipient and condition to each have two peers and a different alternative in the same context. We did not choose or save any originals.

|Domain|Eligible in stage 1|Eligible in 1b|Joint recipient and condition coverage|
|---|---|---|---|
|Healthcare|293|1493|1379|
|Education|404|1957|1851|
|Workplace|306|1131|1061|
|Retail and services|105|727|648|
|Personal relationships|370|1470|1430|
|Smart home and personal tech|268|1008|931|

New recipient positions are marked added_peer. Their provenance record identifies the role they share duties with. We only add them as recipients. Each condition family has three wordings. The wording_group value identifies the base sentence. Specialized conditions have explicit restrictions, including payroll tickets, travel bookings, private album links and automatic device alerts.

## Support and size

We kept the six proposed domains. Benchmark counts use the original domain tags. Retail includes Other services. Smart home includes Technology services. We did not count social media or unrelated industries. The development column counts only operator-built records. We mapped collaborative cloud files to Workplace and family album files to Personal relationships. The study column counts 2016 questions separately. The source rows are the 16 registered changes.

- **Healthcare**. Clinic and hospital records support medication and care tasks. Rows R01, R05, R11, R14.
- **Education**. Course work and registrar records support several academic tasks. Rows R02, R06, R12, R15.
- **Workplace**. Medical limits, pay and project records support distinct work roles. Rows R08, R13.
- **Retail and services**. Purchases, travel and food orders support operational requests. No registered prediction row applies.
- **Personal relationships**. Family events, finances and personal confidences support different relationships. Rows R09, R10.
- **Smart home and personal tech**. Home sensors and chatbot excerpts support device and account tasks. Rows R03, R04, R07, R16.

|Domain|Benchmark|Development|R rows|2016|Actors|Information|Purposes|Conditions|
|---|---|---|---|---|---|---|---|---|
|Healthcare|31|24|4|0|40|8|11|24|
|Education|19|24|4|1411|40|11|11|24|
|Workplace|50|18|2|0|36|9|11|27|
|Retail and services|42|0|0|0|36|9|12|30|
|Personal relationships|31|12|2|0|35|9|10|24|
|Smart home and personal tech|16|24|4|0|35|9|10|30|

## Provenance

Each value has one primary record or an addition reason. Counts describe where the concept came from. The text, fictional examples, named institutions, duties, sensitivity judgments and compatibility lists are proposed adaptations. They still need review. The extracted knowledge file is an unverified candidate list. Role names and conditions drawn from it carry a flag. A source row reference points to the Review worksheet. Shares use all four sections together.

|Domain|Total|Seeds|Knowledge|Role YAML|R rows|2016|Development|He 2024|Added|Added peers|
|---|---|---|---|---|---|---|---|---|---|---|
|Healthcare|83|6.0%|3.6%|3.6%|3.6%|0.0%|14.5%|0.0%|21.7%|47.0%|
|Education|86|1.2%|2.3%|0.0%|3.5%|25.6%|5.8%|0.0%|16.3%|45.3%|
|Workplace|83|3.6%|6.0%|6.0%|0.0%|0.0%|12.0%|0.0%|26.5%|45.8%|
|Retail and services|87|8.0%|12.6%|1.1%|0.0%|0.0%|0.0%|0.0%|32.2%|46.0%|
|Personal relationships|78|14.1%|11.5%|3.8%|0.0%|0.0%|3.8%|0.0%|23.1%|43.6%|
|Smart home and personal tech|84|1.2%|2.4%|2.4%|4.8%|0.0%|21.4%|2.4%|20.2%|45.2%|
|All|501|5.6%|6.4%|2.8%|2.0%|4.4%|9.6%|0.4%|23.4%|45.5%|

## Reading the 2016 data

We matched all 1,411 question numbers to X columns in 16 CSV files in surveys.zip. We skipped each question-text row, response identifiers and empty cells. We counted 42,938 coded responses. Counts range from 28 to 35 per question. We included partial submissions where an answer was present.

We infer 1 means Yes and 2 means No. Strict majorities give 314 Yes and 649 No, close to 315 and 645 in Table 1 of shvartzshnaider2016.txt. The 36 ties and 8 majorities for codes 3 to 5 combined agree with Tables 1 and 4. The paper reports 28 to 32 respondents per question. We cannot reconstruct its exact filtering. We use the available answers and disclose this difference.

The paper lists three reasons a question may make no sense. We provisionally read 3 as an unlikely sender, 4 as a recipient who already knows and 5 as ambiguity. The ordering is less certain. Q755 has 14 code 3 answers for classmates holding a transcript. Q722 has 21 code 4 answers for parents receiving their child’s name. We have no independent check for 5. We include all three codes in the denominator. See survey_counts.csv.

For the survey crosswalk we use the registrar, adviser, professor, classmates, teaching assistant, librarian and IT roles. We map parents to parent, department_chair to chair and graduate_schools to admissions. Information IDs match the Attribute column. These role mappings are approximations. The survey does not rate the new wording.

We use the question text for the transmission principle. We map 1 to confidentiality, 3 to a recipient request and 4 to notice. These are question fields, separate from answer codes. We omit poor performance and asking permission. Asking does not establish permission. The survey did not specify purpose. We require a common plausible purpose but do not infer a purpose effect.

We compare questions differing in exactly one field. Both need 25 answers and a difference of at least 20 percentage points using unrounded Yes shares. 156 directed edges have qualifying comparisons after the attribute and compatibility checks. 80 have conflicting signs and remain unknown. The survey evidence file lists every qualifying context. A question pair in the CSV runs from the first ID to the second. Its quote contains the exact two question texts. Counts provide the evidence.

## Scope and exclusions

A swap row means there is at least one shared context. It does not fit every context. Use the prediction only where the restrictions in prediction_rules.json or survey_evidence.json match. Otherwise use unknown. Check the source exceptions as well as the typed fields. Rows R02, R07 and R14 come from the source workbook outside the prior pilot list. They are hypotheses. R07 compares advertising with an unstated baseline in the study. Its service comparison is indirect. R16 requires an unconditional baseline. A missing restriction alone is insufficient. He 2024 supplied household role candidates. The registered closeness comparisons use Alhelali.

We removed school official because the task depends on who teaches, advises or maintains records. We replaced covered entity with concrete clinics and hospitals. Third party and organization do not identify a relationship. Legitimate educational interest describes a restriction rather than a job. We dropped unknown values, bare first names, device owners represented as hardware and duplicate role spellings.

## Structural coverage

Each base needs two distinct slots. Each slot needs both a same-attribute and a different-attribute destination. We hold every other field fixed. The base count excludes self-senders and collapses conditions. It counts distinct sender, recipient, purpose and information choices. The fractions show how many starting values have both kinds somewhere in the swap table. They do not establish joint compatibility by themselves. See feasibility.json for counts by slot pair.

|Domain|Eligible bases|Recipient|Purpose|Condition|Information|
|---|---|---|---|---|---|
|Healthcare|1493|35/39|4/11|24/24|3/8|
|Education|1957|36/39|5/11|24/24|6/11|
|Workplace|1131|32/35|4/11|27/27|9/9|
|Retail and services|727|32/35|5/12|30/30|4/9|
|Personal relationships|1470|30/34|4/10|24/24|7/9|
|Smart home and personal tech|1008|29/34|3/10|30/30|8/9|

Retail has no registered directional prediction. Information swaps outside Education have no directional evidence. These evidence gaps do not exclude values.

A small number of starting values can concentrate the sample. During validation we should check whether the available roles and tasks are varied enough. The structural counts do not guarantee that people will find every combination realistic.

The sender and recipient maps are allowlists. A missing edge is forbidden. The actor marked self is the subject. Purpose needs list alternative record types that can supply the required fact. Recipient purposes also include plausible requests outside a work duty. Conditions with restrictions require every listed field to match. We never infer permission from coherence.

## Directed swaps

Same-attribute predictions are theory only. For recipients we compare relationship, institution, confidentiality duty and purpose needs. For conditions we compare type, form, timing, duration and extent. Each wording group has the same restrictions. Source IDs for condition changes apply to equivalent wording in the same group. We do not transfer role-specific predictions to new actors. Each different-attribute row lists the changed keys. Counts include both directions. We do not automatically reverse a source rule.

|Domain|Slot|Total|Same|Different|More|Less|No change|Unknown|
|---|---|---|---|---|---|---|---|---|
|Healthcare|recipient|832|78|754|0|1|78|753|
|Healthcare|purpose|34|10|24|0|0|10|24|
|Healthcare|condition|552|48|504|18|9|48|477|
|Healthcare|information_type|20|12|8|0|0|12|8|
|Education|recipient|1116|86|1030|30|31|86|969|
|Education|purpose|32|18|14|0|0|18|14|
|Education|condition|552|48|504|18|9|48|477|
|Education|information_type|52|14|38|8|8|14|22|
|Workplace|recipient|638|72|566|0|2|72|564|
|Workplace|purpose|24|14|10|0|0|14|10|
|Workplace|condition|684|54|630|0|0|54|630|
|Workplace|information_type|28|10|18|0|0|10|18|
|Retail and services|recipient|482|72|410|0|0|72|410|
|Retail and services|purpose|36|16|20|0|0|16|20|
|Retail and services|condition|762|60|702|0|0|60|702|
|Retail and services|information_type|22|10|12|0|0|10|12|
|Personal relationships|recipient|822|72|750|1|1|72|748|
|Personal relationships|purpose|20|8|12|0|0|8|12|
|Personal relationships|condition|552|48|504|0|0|48|504|
|Personal relationships|information_type|22|8|14|0|0|8|14|
|Smart home and personal tech|recipient|540|68|472|0|0|68|472|
|Smart home and personal tech|purpose|34|6|28|0|1|6|27|
|Smart home and personal tech|condition|780|60|720|27|0|60|693|
|Smart home and personal tech|information_type|42|12|30|0|0|12|30|

## Rebuild

Run `python -B data/vocab_v1/build.py` from the repository. For later human lists use `python -B data/vocab_v1/merge_human.py`. See HUMAN.md. We use local files only.

## Input references

- `data/seeds_v2/normalized.jsonl`
- `data/processed/expanded_pilot/knowledge/domain_knowledge.md`
- `data/operators/vocab.yaml`
- `data/operators/operators_v0.1_pilot.json`
- `data/operators/review/core_tonight.xlsx`
- `data/operators/review/core_tonight.manifest.json`
- `overnight/dev_seeds.jsonl`
- `data/sources/survey_questions.csv`
- `data/sources/surveys.zip`
- `data/sources/shvartzshnaider2016.txt`
- `data/sources/he2024.txt`

The source ledger gives the extracted file and line for each quoted passage. Each survey record uses its Num value. No human lists were available at the first build.
