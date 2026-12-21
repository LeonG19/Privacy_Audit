# Student lists

Place independent UTF-8 CSV files in `data/vocab_v1/human/`. Keep the received files there. Run `python -B data/vocab_v1/merge_human.py` from the repository root. It rebuilds from the base catalog and every supplied list. It updates the tables and report. It never changes the lists. With no lists it does nothing.

Use one section per file or a union of the headers. Use `domain`, `section` and `id` in each file. Use the displayed domain or its lowercase filename stem. IDs must be unique in their section and contain letters, digits and underscores. Start with a letter. Use a vertical bar between multiple IDs. Use existing domain IDs for references. Process additions in filename and row order. Put dependencies first.

|Section|Additional columns|
|---|---|
|actors|name, kind, relation_to_subject, institution, confidentiality_duty, needs_to_know, can_send, can_receive, holds, plausible_purposes|
|information_types|name, example_record, sensitivity, sensitivity_reason, special_category, senders, purposes|
|purposes|phrase, category, needs, recipients|
|conditions|sentence, type, form, timing, duration, extent|

Use the types in the domain YAML. Actor flags use true or false. A sender must list information IDs in holds. A recipient lists plausible purpose IDs. These default to needs_to_know. A new information type needs at least one existing sender and purpose. A new purpose needs at least one existing recipient. For conditions, optional requires_sender, requires_recipient, requires_information_type and requires_purpose columns restrict contexts. Leave nonapplicable facets blank.

We record the filename and row for each contribution. Existing wording gains a second provenance entry. Conflicting IDs, incomplete values and unresolved references stay in the original CSV for review. Check `merge_log.json` and the rebuilt report. We never guess missing attributes, accept student labels or change the source rules. Running the base builder alone restores the base catalog.
