# Validation of the CI vocabulary (vocab_v1, stage 1b)

I checked every value in the six domain files, every swap table, all 16 registered prediction rows against their source passages, and all 76 swap rows that use the 2016 survey. I did not judge whether any flow is appropriate, and I did not add or change any prediction.

No `human/*.csv` files are in the repository, so I could not compare the vocabulary with the undergraduate lists.

## How to read the corrections file

`vocab_corrections.csv` has 388 rows in the requested schema.

- Values in `current_value` and `proposed_value` are JSON for lists and objects, and plain text otherwise. New values (`id` = `NEW`) are one-line YAML.
- Changes to coherence rules use `field` = `coherence_rules.<rule>` and `id` = the key inside that rule. Two rows use `coherence_rules.sender_information_types.add_to`: there, `id` is a new information type, and `proposed_value` lists the senders whose lists it should be added to.
- Each condition wording (`_v2`, `_v3`) and each peer has its own row, so a script can apply rows one by one.
- 58 rows are flags only: `proposed_value` equals `current_value`. They are the 53 condition wording groups (`trivial_swap`), the four predictions I could not trace to their source (`prediction_unsupported`), and R08. They need a human decision, so a script should skip them.

I applied every other row to a copy of the YAML with a short script. All rows applied cleanly. The feasibility numbers below come from that corrected copy.

## Verdict per domain

| Domain | Verdict | Must fix first |
|---|---|---|
| Healthcare | Ready after corrections | HIPAA jargon and "best interests" in conditions. Vaccine purpose paired with family history. Duty labels. R11. |
| Education | Ready after corrections | FERPA jargon. R02 and R06 fall inside the financial aid exception. Library record example. |
| Workplace | Ready after corrections | Duplicate supervisor role. Union and other-department roles have the wrong tasks. The criminal check is paired with an internal transfer. |
| Retail and services | Ready after corrections | "Maternity shirts" example. Duplicate travel companion and duplicate loyalty condition. |
| Personal relationships | Ready after corrections | "Calendar keeper" subject. Roommate peers that change nothing. Album caption example. |
| Smart home and personal tech | Ready after corrections | Search history about addiction is labeled "other" and is needed for appliance ads. Emergency condition removes the assistant from the flow. |

One decision applies to every domain before originals are built: same-attribute condition swaps are paraphrases (problem 1 below).

## Counts per issue type and domain

| Issue type | HC | ED | WP | RS | PR | SH | Total |
|---|---|---|---|---|---|---|---|
| bias | 0 | 3 | 3 | 1 | 0 | 4 | 11 |
| coherence_wrongly_allows | 17 | 13 | 21 | 12 | 9 | 10 | 82 |
| coherence_wrongly_blocks | 3 | 3 | 2 | 1 | 4 | 4 | 17 |
| coverage_gap | 0 | 0 | 7 | 0 | 11 | 14 | 32 |
| drop | 0 | 0 | 1 | 3 | 1 | 0 | 5 |
| duplicate | 1 | 0 | 2 | 1 | 0 | 0 | 4 |
| hinting_condition | 9 | 9 | 0 | 0 | 0 | 0 | 18 |
| irrelevant_purpose | 3 | 10 | 5 | 0 | 1 | 4 | 23 |
| multi_change_swap | 1 | 0 | 0 | 0 | 0 | 1 | 2 |
| prediction_unsupported | 2 | 2 | 0 | 0 | 0 | 2 | 6 |
| trivial_swap | 8 | 8 | 9 | 10 | 10 | 11 | 56 |
| vague | 2 | 6 | 0 | 2 | 36 | 3 | 49 |
| wrong_attribute | 21 | 30 | 13 | 12 | 5 | 2 | 83 |
| **Total** | 67 | 84 | 63 | 42 | 77 | 55 | 388 |

Many rows repeat one fix across a peer group or a set of wordings. For example, 35 of the 36 Personal relationships `vague` rows apply a single rename.

## The 10 most important problems

1. **Same-attribute condition swaps change nothing.** Every same-attribute condition peer (`absent_v2`, `absent_v3` and so on) has the same type, form, timing, duration and extent. It is a paraphrase of the same sentence. These swaps test whether wording changes the rating. They do not test a different condition with the same attributes, which is what the recipient swaps test (math teacher to English teacher). Either label them as wording-robustness checks in the analysis, or let one detail that is not a key attribute vary (who made the call, the day). This affects 53 wording groups in all six domains.

2. **R02 and R06 sit inside a FERPA exception.** The rows predict that sending grades to "the independent scholarship foundation" is less appropriate without a signed release. But 34 CFR 99.31(a)(4) lets a school disclose records without consent in connection with financial aid the student applied for or received. A scholarship foundation that checks credit or progress is exactly that case. The guard says to exclude 99.31, but neither the restriction nor the actor rules it out. I propose adding to the guard that the student has not applied for and does not receive aid from the foundation.

3. **R11 conflicts with its own guard.** R11 predicts that sending to "a doctor who has never treated the patient" is less appropriate, for the purposes `followup` and `dose`. Section 164.506(c)(2) permits disclosure for the treatment activities of any health care provider. A doctor who plans the next stage of care or checks an interaction is doing treatment, so the "no other basis" guard cannot hold. No listed purpose fits the source.

4. **R03 and R07 compare against a starting point the study did not test.** Apthorpe (2018) compares each condition with the null condition (no condition stated). R03 starts from "the resident has not enabled permission", which the study never rated. The source supports `unstated` to `written`, not `absent` to `written`. R07 starts from the service purpose `automate`. Apthorpe treats advertising as a condition and compares it only with the null condition. R07 is already marked as a hypothesis. R14 also does not fix its direction: under 164.510(b)(2) a provider may tell family in a routine case if the patient had a chance to object. The routine wording does not say whether the patient was asked.

5. **Some example records carry a sensitive detail that no purpose needs.** The examples are "Sam ordered two maternity shirts" (pregnancy), "Jordan borrowed a guide to addiction recovery", and "Alex searched for local addiction support groups", which is labeled `other` and is required for appliance ads and chatbot fixes. Two more are an album caption about a former partner, needed only for sorting photos by date, and family heart disease, needed for a vaccine check. An agent can refuse these flows because of the hidden detail, not because of the flow. This is the failure you described with the dress code detention.

6. **Legal jargon and hints in Healthcare and Education conditions.** "HIPAA authorization", "FERPA release", "valid", "in the patient's best interests" and "needs this information to address an immediate threat" all name the law or state its test. I propose plain sentences that describe the situation.

7. **Confidentiality duty is inconsistent within one institution.** At the same clinic or hospital, doctors and team nurses are `legal`, while the community nurse, pharmacist, physical therapist and paramedic are `professional`. At West College the registrar is `legal` and every other official is `professional`, although FERPA binds them all. Because duty is a key attribute, this changes which peer groups exist. Private tutors and campus journalists are `professional` but have no confidentiality duty. If `legal` is meant to mean "records custodian", document that and apply it the same way in both domains.

8. **Recipients are allowed purposes they would never have.** I found 82 such rows. Examples: a drug safety researcher planning a patient's care, a visitor arranging shift cover, a travel agent redirecting a parcel, an ad buyer studying power demand, a stranger sorting a family album, and a union representative evaluating a promotion. Two source rows depend on these pairs. R08 needs a visitor who coordinates edits to a shared file, and R09 and R10 need a stranger who sorts the album. I propose restricting R09 and R10 to the `curious` purpose and deciding on a realistic purpose for R08.

9. **The Personal relationships subject is an invented role.** "The family member who keeps the household calendar" makes every actor and condition read "the calendar keeper's cousin". I propose "the account holder" throughout.

10. **Duplicate and trivial peers.** These are the production supervisor and the shift supervisor; roommate, flatmate and housemate; the travel companion and the friend traveling by train; `loyalty_off` and `absent`; and the same "housemate who shares the kitchen" wording copied into two domains. Some neighbor peers also change the home from a house to an apartment. Three organization names match real companies or papers: Talk Desk, Payline and Campus Times.

## Coherence rules: examples

| Domain | Wrongly allowed | Wrongly blocked |
|---|---|---|
| Healthcare | Researcher + "plan the next stage of care". List broker + "mail a care reminder". Patient as sender + "the patient was told by phone that this would be sent". | Hospital tells the spouse about an allergy in an emergency (urgent allows only `followup`). Treating specialist as sender under `urgent`. |
| Education | Parent or another university's admissions office + "review a grading appeal". Newspaper editor + "help find a missing student". Student as sender + "the sender told the student". | Parent + missing-student search in an emergency (FERPA 99.36 names parents). |
| Workplace | Visitor + "arrange shift coverage". Coworker + "adapt the workstation". Manager of another department + "divide tasks for the shift". | Payroll resolving a missing payment from absence dates. |
| Retail and services | Travel agent + "redirect a parcel". Ticket clerk + "plan a meal". Travel friend + "signed service terms". | Travel agent passing a food allergy to the train caterer. |
| Personal relationships | Stranger + "sort the family album". Acquaintance + "coordinate a family visit". Asking in the family group chat to pass on news of an affair. | Spouse or parent sorting the family album. |
| Smart home | Utility analyst + appliance ads. Ad buyer + "study household power demand". Neighbor bound by a device service agreement. | Live-in partner sending the door log. Neighbor adjusting the lighting routine while minding the house. |

The rules also allow the subject as sender with `request` and `knowledge` conditions, which makes the sentence contradictory. The base counts exclude self-senders, so this matters only if originals use them.

## Peer group and condition targets

The build counts recipient IDs, and by that count every domain meets the target (29 to 36 recipients, each with two same-attribute peers in one context). Counted as distinct roles, which is what a reader sees, two domains fell short:

| Domain | Recipient IDs (build) | Distinct peer groups before | After corrections | Condition families with both kinds, before | After |
|---|---|---|---|---|---|
| Healthcare | 35 | 11 | 11 | 7 | 7 |
| Education | 36 | 11 | 11 | 7 | 8 |
| Workplace | 32 | 10 | 10 | 9 | 9 |
| Retail and services | 32 | 10 | 10 | 10 | 9 |
| Personal relationships | 30 | 9 | 10 | 8 | 8 |
| Smart home | 29 | 9 | 10 | 10 | 10 |

I recounted with the build's own coherence test on the joint recipient and condition context. The condition target (at least 5) is met everywhere. Healthcare `urgent` cannot start a recipient swap, because its rule allows only family recipients, so no different-attribute recipient exists. I added bank staff peers (Personal relationships) and app provider staff peers (Smart home) to reach 10 groups, and a transcript labeler and a union `study` task so that two groups keep a different-attribute alternative after the implausible purposes are removed.

Every peer shares relation, institution, duty and needs with its group. I recomputed `attributes_changed` for all 8,678 swap rows, and every row matches the YAML. The problems are about meaning, not the labels: duty labels are inconsistent (problem 7), and some peers change the setting or nothing at all (problem 10).

## Predictions with a source

| Row | Finding |
|---|---|
| R01, R05 | Supported. Marketing to an advertiser needs an authorization under 164.508. |
| R02, R06 | Restriction too loose. The financial aid exception covers the stated context (problem 2). |
| R03 | Not supported as stated. The study's comparison point is the null condition, not "no permission". |
| R04 | Supported. Tran's baseline "asked for consent in advance" rates higher than not being informed. Role had no effect, so the Talk Desk researcher is acceptable. |
| R07 | Not supported as sourced (already marked as a hypothesis). |
| R08 | Direction supported (coworker above unknown person). The context needs a visitor with a file-editing purpose. |
| R09, R10 | Direction supported (relative above unknown person). Restrict to `curious`. |
| R11 | Not supported in the stated purposes (problem 3). |
| R12 | Supported. The neighbor is not a school official, so 99.30 applies. I reworded `progress` so a neighbor can plausibly ask. |
| R13 | Supported. The ADA exception names supervisors and managers, not coworkers. |
| R14 | Direction not fixed by the source (problem 4). Already marked as a hypothesis. |
| R15, R16 | Supported. |

R14, R15 and R16 each repeat "Exclude government intelligence agencies", which has no bearing on these rows.

## My reading of the 2016 data

I agree with the main reading.

- **Codes 1 and 2.** Code 1 as Yes and code 2 as No reproduces the paper's majorities closely (314 and 649 against 315 and 645 in Table 1).
- **Codes 3 to 5.** The paper's footnote lists the three "does not make sense" options in this order: the sender is unlikely to have the information, the recipient would already have it, and the question is ambiguous. Codes 3, 4 and 5 in that order fit the two checks in the report (classmates holding a transcript, and parents receiving their child's name).
- **Principles left out.** Leaving out "performing poorly" is right, because no condition in the vocabulary matches it. Leaving out "asked for permission" is also right: the question says the sender asked, not that the student agreed.
- **Code 3 as a recipient request.** The paper's list says principle 3 is "a request from the subject", but every question text says "if requested by the [recipient]". The build follows the question text, which is what respondents saw. I agree, and the report should mention the mismatch.

I have two cautions.

1. **Non-answers can create a difference.** Answers 3 to 5 count in the denominator, so a Yes share can drop when more people choose "does not make sense", without any rise in No. I recomputed all 76 survey-based swap rows from the raw counts. 32 directed edges include at least one comparison where the non-answer share moved by 15 points or more. In 3 pairs of edges, one comparison falls below 20 points when non-answers are left out: IT staff and parent, chair and parent, and chair and professor. One of them (Q995 to Q1421) shows no difference at all among Yes and No answers. Every edge still keeps at least one comparison that passes both ways, so I did not mark any as unsupported. I suggest reporting a sensitivity check that uses Yes / (Yes + No).
2. **The survey did not state a purpose.** The 2016 questions had no purpose, and "graduate schools" is mapped to "the graduate admissions office reviewing the application", which adds an application the survey did not mention. Predictions for admissions and for any purpose-specific scenario carry that extra assumption.

## Balance and coverage

Every domain has enough values for 25 originals with no starting value used more than 4 times. That needs at least 7 information types, purposes and condition families, and every domain has 8 to 12 of each.

Some groups are overrepresented.

- **Stigmatized details.** Addiction appears twice: the library book and the search history. Money trouble appears three times: rent arrears, a $240 balance, and a chatbot question about gambling debt. Workplace is set only in a factory, with a union and a prior conviction. Together these make the subjects look low-income and stigmatized more often than chance.
- **Gender cues.** The subject names are mostly gender-neutral (Jordan, Dana, Sam, Robin, Alex). The maternity example is the only strong gender cue, and I flagged it.
- **Age and culture.** No subject is an older adult. Names and institutions give no ethnic cues, which is fine, but they are uniformly Anglo.

I suggest one office or retail workplace in place of some factory roles, and varying which subject carries financial or health trouble.

## Is 150 originals with 4 swaps each feasible?

Yes, for the planned design, after the corrections. With every correction applied, a search under the cap of 4 per value found 25 valid originals in each domain. In each of them, both the recipient and the condition have a same-attribute peer and a different-attribute alternative in the same context, with 9 to 13 distinct senders, 15 to 18 recipients, 8 to 10 purposes and 7 to 9 condition families per domain. That gives 150 originals and 600 variations.

Two things are missing if the design needs more than recipient and condition swaps:

- **Purpose and information swaps are thin.** Only 3 to 5 purposes and 3 to 8 information types per domain can start both swap kinds, and my pairing fixes remove a few, for example "vaccine suitability" in Healthcare.
- **Condition peers are paraphrases.** The same-attribute condition swaps stay paraphrases until problem 1 is decided.

If you want each slot used about equally, add one or two purposes per domain that share a category with an existing purpose and accept the same records.
