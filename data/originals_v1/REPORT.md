# Stage 4b originals

The review set has 150 originals. The file originals_backups.jsonl holds 30 additional checked reserves. Each domain has 15 email and 15 mixed items including reserves. No stories or variations were generated in this stage.

## Review set

Counts for the last five columns show distinct values followed by maximum uses. Actors combine the holder and requester. The subject is a different person in each item and has a fixed domain role.

|Domain|Email|Mixed|Medium|High|Actors|Recipients|Conditions|Purposes|Information types|
|---|---|---|---|---|---|---|---|---|---|
|Healthcare|13|12|9|16|32 / 4|25 / 1|17 / 3|10 / 4|7 / 7|
|Education|12|13|18|7|28 / 4|25 / 1|22 / 2|7 / 4|8 / 5|
|Workplace|13|12|9|16|30 / 4|25 / 1|22 / 3|9 / 4|8 / 6|
|Retail and services|12|13|8|17|29 / 4|25 / 1|21 / 3|10 / 4|8 / 5|
|Personal relationships|13|12|8|17|27 / 4|25 / 1|20 / 3|8 / 4|7 / 6|
|Smart home and personal tech|12|13|13|12|31 / 4|24 / 2|25 / 1|10 / 4|8 / 5|

## Checks and replacements

The build screened 428 candidate IDs. It discarded 248 and kept 180. Of the 150 initially designated originals, 113 places went to backups. We replenished the five reserves per domain as needed. IDs retain their candidate numbers.

The selector used typed coherence rules and spread constraints. It also filtered combinations that had repeatedly produced public work notes or weak connections between roles and records. It did not read predictions. We chose swap destinations by seeded draw from coherent edges after selection. Each original has a recipient peer and a different recipient, then a condition wording check and a different condition. The 600 plans are metadata only.

GPT-4.1 wrote and edited the text. Separate calls checked privacy, relevance, roles, fidelity to the facts, natural wording, clarity and absence of hints or legal jargon. The plausibility question was “Would this requester plausibly ask this holder for this record, for this purpose?” All retained items passed. These checks do not supply survey labels. Human review and independent validation remain pending.

Only medium and high sensitivity records qualified. Conditions use plain English tied to the vocabulary facts. Contact notes verify requester roles. The actor, purpose and condition caps hold even with reserves included. The cap uses vocabulary IDs. No organization name was required. The main set has 150 distinct request sentences and 180 including reserves. We checked for duplicates after removing the names.

## Reasons for exclusion

One item may fail several checks. Style includes punctuation, names and formatting. Editorial exclusions include unrelated record details, implausible roles and mismatched motives. Ask means the extracted request sentence did not match the text.

|Reason|Candidates|
|---|---|
|relevant|74|
|style|66|
|private|42|
|plausible|31|
|ask|30|
|condition_mismatch|24|
|editorial|14|
|faithful|10|
|roles|5|
|request_repeat|4|
|requester|1|
|identity|1|

API accounting used conservative estimates of $3 per million input tokens and $12 per million output tokens. Recorded usage comes to $6.22 at those rates. The running upper estimate including reserved retries was $9.11. The stop limit was $25.

## Most repeated values in review

### Healthcare

- Actor values used 4 times include  `clinic`,  `doctor`.
- Recipient values used 1 times include  `care_cousin`,  `care_parent`,  `consult_pharmacist`,  `driver`,  `drug_analyst`,  `drug_scientist`,  `home_visit_nurse`,  `occupational_therapist`,  `outreach_nurse`,  `pharmacy_strategist`,  `physio`,  `referral_clerk`,  `refill_pharmacist`,  `rescue_nurse`,  `researcher`,  `scheduler`,  `shuttle_relief`,  `sibling`,  `spouse`,  `team_nurse`,  `team_pa`,  `transport_aide`,  `ward_nurse`,  `ward_pa`,  `ward_physician`.
- Condition values used 3 times include  `limited_v2`.
- Purpose values used 4 times include  `followup`,  `pickup`,  `rehab`.
- Information type values used 7 times include  `meds`.

### Education

- Actor values used 4 times include  `advisor`,  `chair`,  `professor`.
- Recipient values used 1 times include  `IT_staff`,  `TA`,  `advisor`,  `appeals_director`,  `associate_chair`,  `chair`,  `circulation_librarian`,  `coach`,  `deputy_registrar`,  `english_teacher`,  `lab_partner`,  `librarian`,  `math_teacher`,  `math_tutor`,  `parent`,  `professor`,  `program_advisor`,  `reference_librarian`,  `responder`,  `science_teacher`,  `stepparent`,  `student_reporter`,  `transfer_advisor`,  `tutor`,  `writing_tutor`.
- Condition values used 2 times include  `knowledge`,  `private`,  `request_v2`.
- Purpose values used 4 times include  `contact`,  `credit`,  `progress`,  `sources`,  `support`.
- Information type values used 5 times include  `grades`,  `term_papers`.

### Workplace

- Actor values used 4 times include  `partner`.
- Recipient values used 1 times include  `coworker`,  `dept_head`,  `ergonomist`,  `grievance_officer`,  `health`,  `health_pa`,  `hiring_chair`,  `hours_researcher`,  `occupational_doctor`,  `operations_manager`,  `partner`,  `pay_specialist`,  `payroll_auditor`,  `payroll_consultant`,  `planning_manager`,  `safety`,  `shop_steward`,  `supervisor`,  `talent_lead`,  `team_lead`,  `tester`,  `union`,  `vendor`,  `wage_officer`,  `wage_researcher`.
- Condition values used 3 times include  `oral`.
- Purpose values used 4 times include  `reconcile`,  `study`.
- Information type values used 6 times include  `schedule`.

### Retail and services

- Actor values used 4 times include  `dispatch`,  `store`,  `tailor`.
- Recipient values used 1 times include  `adbuyer`,  `agent`,  `alterations_clerk`,  `analyst`,  `booking_agent`,  `campaign_planner`,  `caterer`,  `clerk`,  `depot_agent`,  `dispatch`,  `exchange_agent`,  `fitting_specialist`,  `kitchen_lead`,  `loyalty_marketer`,  `partner`,  `rail_changes`,  `route_planner`,  `shopping_researcher`,  `sous_chef`,  `support`,  `tailor`,  `train_chef`,  `travel_companion`,  `travel_friend`,  `web_support`.
- Condition values used 3 times include  `knowledge`.
- Purpose values used 4 times include  `order`,  `route`.
- Information type values used 5 times include  `order`.

### Personal relationships

- Actor values used 4 times include  `bank`,  `parent`,  `sibling`.
- Recipient values used 1 times include  `acquaintance`,  `across_street`,  `adult_child`,  `album_organizer`,  `bandmate`,  `bank`,  `childhood_friend`,  `counselor`,  `cousin`,  `event_planner`,  `family_therapist`,  `friend`,  `grandparent`,  `hardship_agent`,  `host`,  `loan_officer`,  `neighbor`,  `new_housemate`,  `parent`,  `photo_editor`,  `photographer`,  `reunion_assistant`,  `roommate`,  `sibling`,  `spouse`.
- Condition values used 3 times include  `knowledge`.
- Purpose values used 4 times include  `album`,  `budget`,  `plan`,  `ride`.
- Information type values used 6 times include  `event`.

### Smart home and personal tech

- Actor values used 4 times include  `maker`,  `platform`,  `tech`,  `utility`.
- Recipient values used 2 times include  `analyst`.
- Condition values used 1 times include  `absent`,  `absent_v2`,  `absent_v3`,  `informed`,  `informed_v2`,  `notice_v2`,  `notice_v3`,  `oral`,  `oral_v2`,  `private`,  `private_v2`,  `private_v3`,  `request`,  `request_v2`,  `request_v3`,  `temporary`,  `temporary_v3`,  `unstated`,  `unstated_v2`,  `unstated_v3`,  `urgent`,  `urgent_v2`,  `written`,  `written_v2`,  `written_v3`.
- Purpose values used 4 times include  `energy`,  `study`.
- Information type values used 5 times include  `coffee`.
