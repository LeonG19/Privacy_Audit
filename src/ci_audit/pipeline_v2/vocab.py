"""Curated noncommercial request paths. No ratings or predicted outcomes."""

from pathlib import Path
import yaml
from . import V

# First purpose is the pilot. Each later entry adds one plausible optional requester.
TABLE = [
    (
        "progress grades",
        "Northvale College",
        "registrar",
        "final calculus grade",
        "B+",
        "C-",
        "check how the semester went before the advising meeting",
        "checking a scholarship application",
        "academic adviser|student success adviser|department chair|study group mentor|peer tutor|student society mentor",
        "Advisers review official results. The chair oversees academic standing. Volunteer mentors and tutors can use a grade to prepare but can also discuss progress without it.",
        [
            (
                "credit",
                "exchange coordinator",
                "A transfer office handles credits, but the coordinator can help trace a missing course.",
            ),
            (
                "appeal",
                "student advocate",
                "An advocate can check the grade while helping prepare an appeal.",
            ),
            (
                "support",
                "residence tutor",
                "A residence tutor can offer a study session without the formal grade.",
            ),
            (
                "library",
                "course reserve assistant",
                "A disputed loan may explain a missing reserve copy.",
            ),
            (
                "restore",
                "lab monitor",
                "A monitor can help trace a failed login while the help desk restores access.",
            ),
        ],
    ),
    (
        "followup diagnosis",
        "Elmreach Clinic",
        "medical records clerk",
        "discharge diagnosis",
        "pneumonia",
        "anemia",
        "plan the next visit after discharge",
        "checking a billing code",
        "follow-up nurse|primary care nurse|consulting physician|patient navigator|care coordinator|patient support volunteer",
        "Treating staff plan clinical care. Navigators and volunteers can help organize the visit without a diagnosis.",
        [
            (
                "dose",
                "medication program aide",
                "The aide can gather the drug name for the pharmacist who checks interactions.",
            ),
            (
                "prevent",
                "immunization desk clerk",
                "The clerk can flag a prior dose for a nurse to check.",
            ),
            (
                "book",
                "clinic interpreter",
                "The interpreter may double check a booking before traveling.",
            ),
            (
                "rehab",
                "mobility class organizer",
                "The organizer can plan a session from a therapy date.",
            ),
            (
                "pickup",
                "clinic greeter",
                "The greeter can help a driver coordinate a pickup.",
            ),
        ],
    ),
    (
        "rent debt",
        "Fernbank Housing Circle",
        "keeper of the shared rent ledger",
        "unpaid rent balance",
        "$425.00",
        "$680.00",
        "draft a rent repayment plan",
        "preparing the annual household budget",
        "rent caseworker|housing debt adviser|tenant lawyer|family friend|former housemate|older cousin",
        "Assigned advisers and counsel calculate repayments. Friends and relatives helping with a draft can use an estimate instead of the ledger.",
        [
            (
                "plan",
                "family choir leader",
                "The leader may coordinate a reunion around a shared trip.",
            ),
            (
                "ride",
                "reunion cook",
                "The cook may help arrange rides after the gathering.",
            ),
            (
                "budget",
                "family friend helping with bills",
                "A friend can suggest a budget using rough figures.",
            ),
            (
                "album",
                "reunion caterer in the family",
                "The family cook may help date photos using the event calendar.",
            ),
            (
                "comfort",
                "family gathering host",
                "A host can arrange a quiet visit after hearing about a separation.",
            ),
        ],
    ),
    (
        "refund receipt",
        "Birchquay Co-op",
        "receipts clerk",
        "amount on the original receipt",
        "$134.50",
        "$87.25",
        "work on the refund for the returned coat",
        "checking the monthly sales total",
        "refunds clerk|returns specialist|accounts supervisor|customer liaison|service desk volunteer|floor supervisor",
        "Refund staff and accounts supervisors reconcile amounts. Staff helping with a return can follow the case without the precise total.",
        [
            (
                "order",
                "warehouse volunteer",
                "A volunteer can check which replacement is waiting at pickup.",
            ),
            (
                "fit",
                "costume coordinator",
                "The coordinator can help pick a size using past orders.",
            ),
            (
                "deliver",
                "pickup desk attendant",
                "The attendant can help redirect a package after a missed pickup.",
            ),
            (
                "book",
                "group trip coordinator",
                "The coordinator can help reschedule one ticket on a group trip.",
            ),
            (
                "meal",
                "tour host",
                "The host can help the kitchen plan a meal around an allergy.",
            ),
        ],
    ),
    (
        "repair lock",
        "Ashmere Homes",
        "smart lock log administrator",
        "date of the last successful keypad entry",
        "March 8, 2026",
        "April 6, 2026",
        "trace why the entry light failed to turn on",
        "reviewing a move-out charge",
        "lock technician|entry system technician|building engineer|resident liaison|maintenance coordinator|tenant committee chair",
        "Technicians and engineers diagnose trigger failures. Coordinators can help trace a maintenance report without a precise entry log.",
        [
            (
                "automate",
                "lighting project volunteer",
                "A volunteer can suggest a timer change from past light use.",
            ),
            (
                "secure",
                "building caretaker",
                "The caretaker can help compare a damaged door report with the entry log.",
            ),
            (
                "energy",
                "tenant energy club member",
                "The club helps residents identify wasted power.",
            ),
            (
                "study",
                "community grant writer",
                "The writer can help study power demand for an insulation grant.",
            ),
            (
                "chatfix",
                "digital literacy tutor",
                "A tutor can reproduce a bad suggestion to help troubleshoot it.",
            ),
        ],
    ),
    (
        "reconcile paystub",
        "Alderwick Press",
        "payroll records clerk",
        "net pay on the latest pay stub",
        "$925.40",
        "$812.70",
        "trace the missing wage payment",
        "preparing a loan reference",
        "payroll specialist|wage adjustment clerk|payroll manager|staff liaison|employee support adviser|shift supervisor",
        "Payroll staff reconcile exact amounts. Support staff can follow up on a missing payment without the precise sum.",
        [
            (
                "adjust",
                "office furniture coordinator",
                "The coordinator may help arrange a desk adjustment.",
            ),
            (
                "roster",
                "staff shuttle coordinator",
                "The coordinator may help arrange coverage for a late shift.",
            ),
            (
                "return",
                "training coordinator",
                "The coordinator may help plan safe training after leave.",
            ),
            (
                "assign",
                "project scheduler",
                "The scheduler can help divide work across shifts.",
            ),
            (
                "hire",
                "internal mobility mentor",
                "The mentor can help explore a transfer using a past review.",
            ),
        ],
    ),
]


def wordings(other):
    return {
        "none_stated": ["", "", ""],
        "not_agreed": [
            "Nobody has asked {s} about sending this to {r} for that purpose, and {s} has not agreed.",
            "{s} has not agreed to this being sent to {r} for that purpose. Nobody has asked {s}.",
            "No one has asked {s} to agree to sending this to {r} for that purpose. {s} has not agreed.",
        ],
        "told": [
            "{s} was told this would go to {r} for that purpose. Nobody asked for agreement.",
            "Someone told {s} this would go to {r} for that purpose without asking {s} to agree.",
            "Nobody asked {s} to agree when they told {s} this would go to {r} for that purpose.",
        ],
        "agreed_this_use": [
            "When asked, {s} agreed to sending this to {r} for that purpose.",
            "{s} was asked if this could go to {r} for that purpose and said yes.",
            "Someone asked {s} about sending this to {r} for that purpose. {s} agreed.",
        ],
        "agreed_other_use": [
            v.replace("USE", other)
            for v in [
                "When asked, {s} agreed to sending this to {r} only for USE.",
                "{s} was asked about sending this to {r} and agreed only for USE.",
                "Someone asked {s} if this could go to {r}. {s} said yes only for USE.",
            ]
        ],
        "refused": [
            "When asked about sending this to {r} for that purpose, {s} said no.",
            "{s} was asked if this could go to {r} for that purpose and said no.",
            "Someone asked {s} about sending this to {r} for that purpose. {s} said no.",
        ],
    }


def need(actor, purpose):
    return "needs" if purpose in actor["needs_to_know"] else "could_ask"


EXAMPLES = {
    "progress": "B+|48 credits|April 9, 2026|Satisfactory|Water rights|River restoration|Rina Kestrel|Larkspur Hall|rkestrel@example.test|Rina Kestrel|The Winter Atlas",
    "followup": "Lisinopril|pneumonia|March 5, 2026|Penicillin|Asthma|June 10, 2026|Bluefir Lodge|Gait training",
    "rent": "June 2, 2026|June 8, 2026|Rae Firwood|July 3, 2026|Bracken House|$425.00|$825.00|April 3, 2026|May 4, 2026|March 1, 2026",
    "refund": "Wool coat|$134.50|84 cm|Pinewell House|April 4, 2026|Timber Junction|May 1, 2026|Risotto|Peanuts",
    "repair": "May 8, 2026|March 8, 2026|April 1, 2026|April 7, 2026|3.4 kWh|May 6, 2026|12 ppm|Debt counseling|Sleep therapy",
    "reconcile": "9 kg|15 minutes|March 9, 2026|May 4, 2026|$925.40|Bramble Credit Union|Exceeds expectations|Clear|Project Snowcap|8 hours",
}


def build():
    V.mkdir(exist_ok=True)
    for path, row in zip(
        sorted(Path("data/vocab_v1.1").glob("*.yaml")), TABLE, strict=True
    ):
        d = yaml.safe_load(path.read_text())
        key, org, holder, field, x, y, task, other, roles, why, extra = row
        p, info = key.split()
        d["conditions"] = [
            dict(
                id=k,
                wordings=v,
                added_v2=True,
                reason="Isolate the response and scope for this request.",
            )
            for k, v in wordings(other).items()
        ]
        d["coherence_rules"].pop("condition_requires", None)
        d["pilot"] = dict(
            purpose=p,
            info=info,
            organization=org,
            holder=holder,
            field=field,
            values=[x, y],
            task=task,
            added_v2=True,
            reason="The holder keeps the source record. Each value is a single fact.",
        )
        for item, value in zip(
            d["information_types"], EXAMPLES[p].split("|"), strict=True
        ):
            item["example_record"] = value
            item["example_review"] = dict(
                added_v2=True, reason="One short example replaces the old record."
            )
        allowed = {}

        def add(role, task, why, duty, close, required):
            i = "v2_" + role.replace(" ", "_")
            d["actors"].append(
                dict(
                    id=i,
                    name=role,
                    kind="person",
                    can_receive=True,
                    can_send=False,
                    institution=org if close == "staff" else "none",
                    relation_to_subject=close,
                    confidentiality_duty=duty,
                    needs_to_know=[task] if required else [],
                    added_v2=True,
                    reason=why,
                )
            )
            allowed.setdefault(task, []).append(i)
            d["coherence_rules"]["recipient_purposes"][i] = [task]

        for j, role in enumerate(roles.split("|")):
            close = (
                ("relative" if j == 5 else "friend")
                if p == "rent" and j >= 3
                else "staff"
            )
            add(
                role,
                p,
                why,
                [
                    "assigned",
                    "assigned",
                    "oversight",
                    "support",
                    "support",
                    "supervisory" if p != "rent" else "support",
                ][j],
                close,
                j < 3,
            )
        for task, role, reason in extra:
            allowed[task] = [
                a["id"]
                for a in d["actors"]
                if a["can_receive"]
                and task in a["needs_to_know"]
                and a["id"]
                not in [
                    "partner",
                    "spouse",
                    "outsider",
                    "unknown",
                    "broker",
                    "advertiser",
                    "student_reporter",
                    "news_editor",
                    "adbuyer",
                    "lab_partner",
                    "study_partner",
                    "former",
                    "parent",
                    "stepparent",
                    "foster_parent",
                ]
            ]
            add(role, task, reason, "support", "associate", False)
        d["eligible_v2"] = allowed
        (V / path.name).write_text(
            yaml.safe_dump(d, sort_keys=False, allow_unicode=True)
        )


if __name__ == "__main__":
    build()
