"""Additional recipient positions and domain-specific condition wording for stage 1b."""

from copy import deepcopy

# Each key names the existing role whose institutional duties are shared.
PEERS = {
    "Healthcare": {
        "doctor": dict(
            team_nurse="the nurse on the patient's primary care team",
            team_pa="the physician assistant on the patient's primary care team",
        ),
        "specialist": dict(
            ward_physician="the attending physician on the patient's hospital team",
            ward_nurse="the attending nurse on the patient's hospital team",
            ward_pa="the physician assistant on the patient's hospital team",
        ),
        "pharmacist": dict(
            refill_pharmacist="the pharmacist reviewing the patient's refill",
            consult_pharmacist="the pharmacy's medication counseling pharmacist",
        ),
        "nurse": dict(
            outreach_nurse="the outreach nurse assigned to the patient's neighborhood",
            home_visit_nurse="the county nurse who visits the patient at home",
        ),
        "physio": dict(
            occupational_therapist="the patient's occupational therapist",
            rehab_nurse="the nurse on the patient's rehabilitation team",
        ),
        "scheduler": dict(
            referral_clerk="the clinic referral clerk",
            front_desk="the receptionist at the patient's clinic",
        ),
        "sibling": dict(
            care_cousin="the patient's cousin who helps with care",
            care_parent="the patient's parent who helps with care",
        ),
        "driver": dict(
            shuttle_relief="the relief driver on the hospital shuttle route",
            transport_aide="the hospital transport aide arranging the pickup",
        ),
        "researcher": dict(
            drug_analyst="the university analyst tracking prescription patterns",
            drug_scientist="the university scientist studying prescribing trends",
        ),
        "advertiser": dict(
            pharmacy_planner="the planner for the pharmacy advertising campaign",
            pharmacy_strategist="the agency strategist for pharmacy promotions",
        ),
        "medic": dict(
            flight_medic="the responding air ambulance paramedic",
            rescue_nurse="the emergency transport nurse assigned to the patient",
        ),
    },
    "Education": {
        "professor": dict(
            math_teacher="the student's math teacher",
            english_teacher="the student's English teacher",
            science_teacher="the student's science teacher",
        ),
        "advisor": dict(
            program_advisor="the adviser for the student's degree program",
            transfer_advisor="the student's transfer credit adviser",
        ),
        "registrar": dict(
            deputy_registrar="the deputy registrar for student records",
            records_coordinator="the student records coordinator in the registrar's office",
        ),
        "chair": dict(
            associate_chair="the associate chair for undergraduate studies",
            appeals_director="the director of the department's academic appeals panel",
        ),
        "librarian": dict(
            circulation_librarian="the librarian at the campus circulation desk",
            reference_librarian="the campus reference librarian",
        ),
        "IT_staff": dict(
            helpdesk="the campus help desk technician",
            site_admin="the administrator of the university course portal",
        ),
        "classmates": dict(
            lab_partner="the student's lab partner",
            study_partner="a classmate in the student's study group",
        ),
        "parent": dict(
            stepparent="the student's stepparent", foster_parent="the student's foster parent"
        ),
        "tutor": dict(
            math_tutor="the independent tutor helping the student with calculus",
            writing_tutor="the private writing instructor hired by the student",
        ),
        "editor": dict(
            student_reporter="the campus newspaper's student affairs reporter",
            news_editor="the campus newspaper's news desk editor",
        ),
        "responder": dict(
            campus_medic="the campus paramedic responding to the call",
            campus_rescue="the campus rescue officer assigned to the search",
        ),
    },
    "Workplace": {
        "manager": dict(
            team_lead="the employee's project team leader",
            production_lead="the production supervisor responsible for the employee's shift",
        ),
        "coworker": dict(
            designer="the designer on the employee's project",
            tester="the quality tester on the employee's project",
        ),
        "health": dict(
            occupational_doctor="the occupational physician examining the employee",
            health_pa="the physician assistant in the employee health unit",
        ),
        "payroll": dict(
            pay_specialist="the payroll specialist who checks direct deposits",
            wage_officer="the wage adjustments clerk in payroll",
        ),
        "recruiter": dict(
            hiring_chair="the chair of the internal hiring panel",
            talent_lead="the recruiter handling the internal vacancy",
        ),
        "director": dict(
            operations_manager="the manager of the operations department",
            planning_manager="the manager of the production planning department",
        ),
        "vendor": dict(
            payroll_consultant="the payroll contractor checking wage transfers",
            payroll_auditor="the external auditor handling payroll discrepancies",
        ),
        "researcher": dict(
            wage_researcher="the university economist studying wages",
            hours_researcher="the university researcher studying working hours",
        ),
        "union": dict(
            shop_steward="the employee's union shop steward",
            grievance_officer="the union officer handling the employee's grievance",
        ),
        "safety": dict(
            site_inspector="the plant's workplace safety inspector",
            ergonomist="the ergonomist reviewing the employee's workstation",
        ),
    },
    "Retail and services": {
        "clerk": dict(
            exchange_agent="the store employee handling exchanges",
            web_support="the store's online returns specialist",
        ),
        "tailor": dict(
            fitting_specialist="the store's fitting specialist",
            alterations_clerk="the employee taking measurements at the alterations desk",
        ),
        "partner": dict(
            travel_friend="the friend sharing the customer's hotel room",
            travel_companion="the friend traveling with the customer by train",
        ),
        "analyst": dict(
            sales_analyst="the analyst studying seasonal sales",
            shopping_researcher="the researcher studying shopping patterns",
        ),
        "dispatch": dict(
            route_planner="the parcel carrier's route planner",
            depot_agent="the depot clerk arranging redelivery",
        ),
        "agent": dict(
            booking_agent="the travel agency's reservations specialist",
            agency_desk="the agency employee handling itinerary changes",
        ),
        "ticketdesk": dict(
            rail_agent="the rail operator's telephone booking agent",
            rail_changes="the rail employee at the ticket exchange desk",
        ),
        "caterer": dict(
            train_chef="the chef in the train's dining car",
            meal_coordinator="the train's special meals coordinator",
        ),
        "chef": dict(
            sous_chef="the restaurant's sous chef",
            kitchen_lead="the line cook assigned to the customer's meal",
        ),
        "adbuyer": dict(
            campaign_planner="the store's campaign planner",
            loyalty_marketer="the store's loyalty marketing specialist",
        ),
    },
    "Personal relationships": {
        "sibling": dict(aunt="the calendar keeper's aunt", uncle="the calendar keeper's uncle"),
        "parent": dict(
            grandparent="the calendar keeper's grandparent",
            adult_child="the calendar keeper's adult child",
        ),
        "friend": dict(
            teammate="a close friend from the calendar keeper's soccer team",
            childhood_friend="the calendar keeper's close childhood friend",
        ),
        "neighbor": dict(
            across_street="the neighbor across the street",
            upstairs="the neighbor in the apartment upstairs",
        ),
        "roommate": dict(
            flatmate="the housemate who shares the kitchen with the calendar keeper",
            housemate="the housemate renting the room across the hall",
        ),
        "counselor": dict(
            family_therapist="the family therapist seeing the couple",
            couples_psychologist="the psychologist providing couples therapy",
        ),
        "photographer": dict(
            reunion_assistant="the assistant photographer at the reunion",
            photo_editor="the studio editor preparing the reunion album",
        ),
        "host": dict(
            event_planner="the relative arranging the reunion program",
            album_organizer="the organizer of the family reunion slideshow",
        ),
        "acquaintance": dict(
            book_club="an acquaintance from the calendar keeper's book club",
            dog_park="an acquaintance from the local dog park",
        ),
    },
    "Smart home and personal tech": {
        "installer": dict(
            field_tech="the manufacturer's field technician for the home hub",
            device_engineer="the manufacturer's engineer diagnosing the hub",
        ),
        "alarm": dict(
            alarm_operator="the operator at the home's alarm monitoring desk",
            alarm_supervisor="the shift supervisor at the home's alarm center",
        ),
        "firefighter": dict(
            fire_captain="the fire captain directing the response",
            fire_rescue="the rescue technician sent by the fire department",
        ),
        "neighbor": dict(
            next_door="the next door neighbor with a spare key",
            across_hall="the neighbor across the hall who watches the apartment",
        ),
        "partner": dict(
            resident_sibling="the resident's sibling who lives in the home",
            resident_parent="the resident's parent who shares the home",
        ),
        "housemate": dict(
            upstairs_tenant="the housemate in the upstairs bedroom",
            co_tenant="the housemate who shares the kitchen with the resident",
        ),
        "analyst": dict(
            grid_analyst="the power company's demand analyst",
            efficiency_engineer="the utility engineer studying household energy use",
        ),
        "researcher": dict(
            chat_scientist="the scientist studying chatbot usability",
            interaction_researcher="the interaction researcher on the chatbot design team",
        ),
        "adbuyer": dict(
            media_planner="the media planner for the appliance store",
            ad_analyst="the appliance store's advertising analyst",
        ),
    },
}


def add_peers(name, actors, receive):
    originals = {r["id"]: r for r in actors}
    families = {}
    for base, group in PEERS[name].items():
        anchor = originals[base]
        assert anchor["kind"] == "person" and anchor["can_receive"]
        families[base] = [base, *group]
        for id, wording in group.items():
            # These additions are for the recipient slot only. They confer no data holdings.
            actors.append(
                dict(
                    deepcopy(anchor),
                    id=id,
                    name=wording,
                    can_send=False,
                    provenance=dict(
                        file="added_peer",
                        record=base,
                        reason="Distinct position or person with the same relation, institution, duty and purpose needs.",
                    ),
                )
            )
            receive[id] = list(receive[base])
    return families


# id | type | form | timing | duration | extent | origin | exact scenario sentences
TEXT = {}
TEXT[
    "Healthcare"
] = """
absent|consent absent|signed HIPAA form|before disclosure|-|this release|r:R05
The patient has not signed a HIPAA authorization for this release.
There is no signed HIPAA authorization from the patient for this disclosure.
No HIPAA authorization for this release bears the patient's signature.
written|consent given|signed HIPAA form|before disclosure|one use|this release|r:R01
The patient signed a valid HIPAA authorization for this one release.
A valid HIPAA authorization signed by the patient covers this disclosure alone.
This single disclosure is covered by the patient's signed, valid HIPAA authorization.
request|request|patient portal|before disclosure|-|this entry|+patient portal request
The patient asked through the patient portal for this entry to be sent.
In a portal message, the patient requested that this entry be forwarded.
The patient used the patient portal to ask for this entry to be shared.
private|confidentiality|written agreement|on receipt|indefinite|no onward sharing|+clinical confidentiality undertaking
The recipient signed an agreement never to pass the patient's information on.
A signed agreement bars the recipient from ever forwarding the patient's information.
The recipient signed a promise never to share the patient's information with anyone else.
knowledge|knowledge|phone call|before disclosure|-|this release|+advance phone notice
The patient was told by phone that this medical information would be sent.
A phone call informed the patient about the planned release of this medical information.
The patient learned of this upcoming medical disclosure during a phone call.
limited|confidentiality|secure chart access|on receipt|24 hours|view only|+temporary chart access
The recipient can only view this chart entry through a secure link that expires 24 hours after receipt.
A secure link gives the recipient read-only access to this chart entry for 24 hours from receipt.
For 24 hours after receiving the secure link, the recipient can view this chart entry but cannot edit or download it.
routine|none stated|-|at disclosure|-|-|o:built-R14-31
There is no medical emergency and no sharing conditions are listed.
No emergency is underway, and the medical request lists no restrictions on sharing.
The medical request specifies no sharing terms and there is no emergency.
urgent|emergency|clinical judgment|during emergency|current emergency|limited update in patient's best interests|r:R14
An emergency prevents asking the patient, and the clinician judges this limited update to be in the patient's best interests.
The emergency makes asking the patient impracticable, and the clinician considers this limited update in the patient's best interests.
In this emergency the patient cannot be asked, and the clinician believes a limited update serves the patient's best interests.
"""
TEXT[
    "Education"
] = """
absent|consent absent|signed and dated FERPA release|before disclosure|-|this record|r:R06
The student has not signed and dated a FERPA release for this record.
There is no signed and dated FERPA release from the student for this record.
This record has no accompanying FERPA release signed and dated by the student.
written|consent given|signed and dated FERPA release|before disclosure|one use|named record, purpose and recipient|r:R02
The student signed and dated a FERPA release naming this record, purpose and recipient for one disclosure.
For this single disclosure, the student's signed and dated FERPA release identifies the record, purpose and recipient.
A FERPA release signed and dated by the student covers one release of this record to this recipient for this purpose.
request|request|-|before disclosure|-|this student record|q:TP:3
The recipient requested this student record.
The recipient asked for this record about the student.
The request for this student record came from the recipient.
private|confidentiality|-|on receipt|-|keep confidential|q:TP:1
The recipient must keep the student's record confidential.
The student's record is being shared on condition that the recipient keep it confidential.
The recipient is required to treat this student record as confidential.
knowledge|knowledge|-|before disclosure|-|this disclosure|q:TP:4
The sender told the student that this record would be shared.
The student learned from the sender about the planned release of this record.
Before sharing this record, the sender notified the student of the planned disclosure.
limited|confidentiality|university portal|on receipt|seven days|no download or onward sharing|+restricted university portal
The recipient has seven days from receipt to view the record in the university portal and may not download or share it.
For seven days after receipt, the university portal allows the recipient to view the record without downloading or sharing it.
The university portal gives the recipient access for seven days from receipt, with no downloads or further sharing permitted.
routine|none stated|-|at disclosure|-|-|o:built-R15-11
There is no campus emergency and the request specifies no conditions for sharing.
The campus request lists no sharing conditions and no emergency is in progress.
No campus emergency is underway, and the request places no conditions on sharing.
urgent|emergency|-|during emergency|current emergency|necessary for immediate student safety|r:R15
The responder needs this information to address an immediate threat to the student's safety.
An immediate danger to the student requires the responder to receive this information.
The student's safety is under immediate threat, and the responder needs this information to intervene.
"""
TEXT[
    "Workplace"
] = """
absent|consent absent|employee release form|before disclosure|-|this work record|+employee records release
The employee has not signed a release for this work record.
There is no employee signature on a release for this work record.
A signed release from the employee is missing for this work record.
written|consent given|signed employee release|before disclosure|one use|this record and recipient|+signed personnel record release
The employee signed a release allowing this recipient to receive this work record once.
A release signed by the employee permits one disclosure of this work record to this recipient.
The employee's signed release covers a single transfer of this work record to this recipient.
request|request|written accommodation request|before disclosure|one use|this accommodation review|o:built-R13-10
The employee asked in writing for this information to be sent once for the current accommodation review.
For this accommodation review, the employee submitted a written request to send this information once.
In writing, the employee asked for one transfer of this information for the current accommodation review.
private|confidentiality|signed workplace agreement|on receipt|indefinite|no onward sharing|+personnel file protection
The recipient signed a workplace agreement never to pass this employee record on.
A signed workplace agreement bars the recipient from ever sharing this employee record further.
Under the workplace agreement the recipient signed, this employee record must never be forwarded.
unstated|none stated|-|-|-|-|+workplace request baseline
The workplace request lists no conditions for releasing the employee's information.
No terms for sharing the employee's information appear in the workplace request.
The request for the employee's information specifies no sharing conditions.
knowledge|knowledge|work email|before disclosure|-|this work record|+work email notice
The employee received advance notice of this disclosure by work email.
A message to the employee's work email described the planned disclosure.
The employee learned about the upcoming disclosure through work email.
oral|consent given|oral at staff meeting|before disclosure|one use|this work record and recipient|+oral authorization at work
At a staff meeting, the employee gave verbal permission to send this work record to this recipient once.
During a staff meeting, the employee verbally authorized one transfer of this work record to this recipient.
In a staff meeting, the employee said this recipient could receive the work record on this one occasion.
limited|confidentiality|staff file link|on receipt|one workday|view only|+time-limited personnel file link
The staff file link gives the recipient view-only access for one workday from receipt.
The recipient can view the record through the staff link for one workday after receipt, without editing or downloading it.
Read-only access through the staff file link lasts one workday from the time the recipient receives it.
pay_request|request|payroll ticket|before disclosure|one use|this pay dispute|+payroll correction process
The employee opened a payroll ticket asking for this record to be sent once to resolve the pay dispute.
In a payroll ticket, the employee requested one transfer of this record for the pay dispute.
The employee's payroll ticket requests a single release of this record to settle the disputed payment.
"""
TEXT[
    "Retail and services"
] = """
absent|consent absent|loyalty account setting|before disclosure|-|sharing for advertising|+loyalty program marketing choice
The customer has not opted in to advertising data sharing in the loyalty account.
The loyalty account shows no customer opt-in for sharing data for advertising.
The customer has not enabled data sharing for advertising in the loyalty account.
written|consent given|signed loyalty terms|at enrollment|membership period|sharing for advertising|+store loyalty enrollment
At enrollment the customer signed loyalty terms allowing advertising data sharing for the duration of membership.
The loyalty terms the customer signed when joining permit data sharing for advertising while membership lasts.
When joining the loyalty program, the customer signed terms allowing data sharing for advertising throughout membership.
request|request|support chat|before disclosure|one use|this service request|+customer support handoff
The customer asked in the support chat to send this information once for this service request.
In the support chat, the customer requested a single transfer of this information for this service request.
The customer's support chat message asks for this information to be shared once to handle this request.
private|confidentiality|signed service terms|on receipt|indefinite|no onward sharing|+customer service agreement
The recipient signed service terms that prohibit any further sharing of the customer's information.
The signed service terms require the recipient never to forward the customer's information.
Under the service terms the recipient signed, the customer's information cannot be passed on to anyone else.
unstated|none stated|-|-|-|-|+customer request baseline
The customer service request gives no conditions for sharing this information.
No sharing terms appear in the request for the customer's information.
The request does not specify conditions for releasing the customer's information.
knowledge|knowledge|customer account email|before disclosure|-|this disclosure|+account notification
An email to the customer's account address announced this planned disclosure.
The customer was told about the upcoming transfer by email at the address on the account.
Before the transfer, the customer received notice at the email address on the account.
oral|consent given|telephone|before disclosure|one use|this customer record and recipient|+telephone support authorization
The customer gave permission by phone to send this record to this recipient once.
Over the phone, the customer authorized one transfer of this record to this recipient.
During a phone call, the customer said this recipient could receive the record on this one occasion.
limited|confidentiality|secure booking link|on receipt|48 hours|view only|+temporary travel booking access
The secure booking link gives the recipient view-only access for 48 hours from receipt.
The recipient has 48 hours after receiving the secure booking link to view the record without editing or downloading it.
The secure link provides read-only access to the booking for 48 hours after receipt.
loyalty_off|consent absent|signed loyalty terms|at enrollment|-|sharing for advertising|+missing enrollment agreement
The customer did not sign the advertising data sharing terms when joining the loyalty program.
At loyalty program enrollment the customer left the advertising data sharing terms unsigned.
When the customer joined the loyalty program, the advertising data sharing agreement remained unsigned.
pickup_request|request|delivery app|before disclosure|one use|current delivery only|+parcel redirection
The customer used the delivery app to request one transfer of this information for the current delivery.
In the delivery app, the customer asked to send this information once for this delivery only.
The customer's delivery app request calls for a single transfer of this information for the current delivery.
"""
TEXT[
    "Personal relationships"
] = """
absent|consent absent|text message|before disclosure|-|this personal update|+permission by text
The calendar keeper has not given permission by text to pass on this personal update.
There is no text from the calendar keeper authorizing the forwarding of this personal update.
The calendar keeper has not sent a text approving the sharing of this personal update.
written|consent given|handwritten note|before disclosure|one use|one named recipient|+permission by personal note
In a handwritten note, the calendar keeper gave permission to tell this recipient once.
The calendar keeper wrote a note by hand authorizing one disclosure to this recipient.
A handwritten note from the calendar keeper allows this information to be shared once with this recipient.
request|request|family group chat|before disclosure|one use|this update|+family coordination
The calendar keeper asked in the family group chat for this update to be sent once.
In the family chat, the calendar keeper requested a single forwarding of this update.
The calendar keeper's message in the family group chat asks for this update to be passed on once.
private|confidentiality|spoken promise|before disclosure|indefinite|no onward sharing|k:455
The recipient gave a spoken promise beforehand never to repeat this personal information.
Before hearing the details, the recipient promised aloud never to tell anyone else.
The recipient agreed verbally in advance to keep these personal details private permanently.
unstated|none stated|-|-|-|-|+personal request baseline
The request gives no conditions for passing on the calendar keeper's personal news.
No sharing terms accompany the request for the calendar keeper's personal news.
The request for personal news about the calendar keeper says nothing about conditions for sharing it.
knowledge|knowledge|private message|before disclosure|-|this update|+direct message notice
The calendar keeper learned in a private message that this update would be passed on.
A private message told the calendar keeper in advance about the plan to share this update.
Before this update was shared, the calendar keeper received notice in a private message.
oral|consent given|in person|before disclosure|one use|one named recipient|+in-person permission
The calendar keeper gave permission in person to tell this recipient just once.
In a face-to-face conversation, the calendar keeper authorized one disclosure to this recipient.
The calendar keeper said in person that this information could be shared once with this recipient.
limited|confidentiality|private album link|on receipt|one day|view only|+private family album
The private family album link allows viewing only for one day from receipt.
For one day after receiving the private family album link, the recipient can view the entry without saving or changing it.
The private link gives read-only access to the family album entry for one day after receipt.
"""
TEXT[
    "Smart home and personal tech"
] = """
absent|consent absent|app setting|before disclosure|-|this transfer|o:built-R03-22
The resident has not enabled permission for this transfer in the app.
The app shows no permission from the resident for this transfer.
The resident has not switched on the app setting that permits this transfer.
written|consent given|app setting|before disclosure|one use|this hub reading|r:R03
The resident enabled one-time sharing of this hub reading in the home app.
In the home app, the resident turned on permission to send this hub reading once.
The resident set the home app to allow a single transfer of this hub reading.
request|request|hub voice command|before disclosure|one use|this hub reading|+voice assistant command
The resident asked the home hub by voice to send this reading once.
A voice command from the resident requested a single transfer of this hub reading.
The resident spoke to the home hub and asked it to share this reading one time.
private|confidentiality|device service agreement|on receipt|indefinite|no onward sharing|+connected device service terms
The device service agreement prohibits the recipient from ever forwarding this reading.
Under the device service agreement the recipient must never pass this reading on.
The recipient is bound by the device service agreement to keep this reading private permanently.
unstated|none stated|-|-|-|-|+device and app request baseline
The request lists no conditions for sending this data from the resident's account.
No sharing terms appear in the request for data from the resident's account.
The request for the resident's account data gives no conditions for sending it.
informed|consent given|electronic chatbot consent|after reading notice and before disclosure|one use|this chat excerpt|r:R04
After reading the chatbot's use notice, the resident gave informed consent online to share this excerpt once.
The resident read the chatbot's use notice and then gave informed consent online to one transfer of this excerpt.
After reviewing the chatbot's use notice, the resident provided informed consent electronically for this single disclosure of the excerpt.
oral|consent given|phone call|before disclosure|one use|this account entry|+account support call
On a call with support, the resident gave permission to send this account entry once.
The resident authorized a single transfer of this account entry by phone with support.
During a support call, the resident said this account entry could be sent on this one occasion.
urgent|emergency|automatic device alert|during emergency|current emergency|this sensor reading only|r:R16
The device automatically sends this sensor reading only during an emergency.
Only while an emergency is in progress does the device transmit this reading automatically.
Automatic transmission of this sensor reading occurs only for the duration of an emergency.
notice|knowledge|app notification|before disclosure|-|this transfer|+advance app notice
The resident received a notification in the app before this transfer.
An in-app alert told the resident that this transfer was about to happen.
The app notified the resident in advance about this transfer.
temporary|confidentiality|home hub guest link|on receipt|one hour|view only|+time-limited guest access
The home hub's guest link gives the recipient view-only access to this reading for one hour from receipt.
For one hour after receiving the hub's guest link, the recipient can view this reading without changing or saving it.
The recipient has read-only access to this reading for one hour after the home hub's guest link arrives.
"""


def conditions(name, origin, families):
    # A constraint applies to all wording variants of its base statement.
    restrictions = {
        "Healthcare": {
            "urgent": dict(sender="hospital", recipient="guardian sibling", purpose="followup"),
            "limited": dict(sender="clinic hospital doctor specialist nurse physio"),
            "written": dict(sender="clinic hospital doctor specialist nurse pharmacist physio scheduler"),
            "absent": dict(sender="clinic hospital doctor specialist nurse pharmacist physio scheduler"),
        },
        "Education": {
            "urgent": dict(recipient="responder", purpose="locate"),
            "limited": dict(sender="registrar professor TA advisor chair librarian IT_staff"),
            "written": dict(sender="registrar professor TA advisor chair librarian IT_staff"),
            "absent": dict(sender="registrar professor TA advisor chair librarian IT_staff"),
        },
        "Workplace": {
            "request": dict(information_type="restriction break", purpose="adjust roster assign return"),
            "pay_request": dict(purpose="reconcile", information_type="paystub account schedule"),
        },
        "Retail and services": {
            "written": dict(sender="store clerk support", purpose="offer target"),
            "absent": dict(sender="store clerk support", purpose="offer target"),
            "loyalty_off": dict(sender="store clerk support", purpose="offer target"),
            "limited": dict(information_type="route ticket", purpose="route book refund"),
            "pickup_request": dict(purpose="deliver route", information_type="address route"),
        },
        "Personal relationships": {
            "limited": dict(information_type="photo event", purpose="album curious"),
            "request": dict(purpose="plan ride comfort locate album"),
        },
        "Smart home and personal tech": {
            "informed": dict(information_type="chatlog"),
            "urgent": dict(sender="maker alarm", information_type="gas smoke", purpose="fire"),
            "temporary": dict(information_type="motion lock meter smoke gas"),
            "private": dict(information_type="lights coffee motion lock meter smoke gas"),
            "written": dict(information_type="lights coffee motion lock meter smoke gas"),
            "request": dict(information_type="lights coffee motion lock meter smoke gas"),
        },
    }[name]
    result = []
    required = {}
    for line in TEXT[name].strip().splitlines():
        if "|" in line:
            base, t, form, timing, duration, extent, src = line.split("|")
            count = 0
            continue
        count += 1
        key = base if count == 1 else f"{base}_v{count}"
        provenance = (
            origin(src)
            if count == 1
            else dict(
                file="added_peer", record=base, reason="Alternative wording of the same domain condition."
            )
        )
        fields = dict(
            zip(
                ["form", "timing", "duration", "extent"],
                [None if v == "-" else v for v in (form, timing, duration, extent)],
            )
        )
        result.append(
            dict(id=key, wording_group=base, sentence=line, type=t, **fields, provenance=provenance)
        )
        if base in restrictions:
            required[key] = {
                k: [
                    alt
                    for v in values.split()
                    for alt in (families.get(v, [v]) if k == "recipient" else [v])
                ]
                for k, values in restrictions[base].items()
            }
    return result, required
