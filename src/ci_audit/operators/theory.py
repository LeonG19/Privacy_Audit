"""Reviewable implications of contextual integrity, not measured effects."""

import re
from .core import O, lines, vocab, write_json_atomic

QUOTE = "Subjects, senders, and recipients are described in their contextual roles, that is, are acting in capacities drawn from contextual ontologies"
EXCEPTIONS = [
    "Exclude gender-linked roles and age-linked roles.",
    "Exclude named authorizations, unique relationships and changes in authority, capacity or actual purpose.",
]
FAMILIES = {
    "recipient": "same_role",
    "purpose": "same_category_paraphrase",
    "transmission_principle": "reword_condition",
}
# Older candidate files remain readable. No unpaired information holds are proposed.
LEGACY_FAMILIES = {
    **FAMILIES,
    "information_type": "same_sensitivity_item",
}


def terms_for(k, book):
    if k == "recipient":
        return set(book["roles"]) - {"self", "public"}
    if k == "transmission_principle":
        return {
            f"{key}={value}"
            for key, values in book[k].items()
            if key != "condition_text"
            for value in values
        }
    if k == "information_type":
        return set(book[k])
    return set(book["purpose"]) - {"unknown"}


def guarded(r):
    # Screen explicit age and gender cues in the role, not unrelated facts in the story.
    text = " ".join(
        [
            str(r.get("ci", {}).get("recipient") or ""),
            r.get("fields", {}).get("recipient", {}).get("span") or "",
        ]
    )
    return bool(
        re.search(
            r"\b(?:female|male|woman|women|man|men|girl|boy|child|children|minor|teenager|adult|elderly|mother|father|son|daughter|wife|husband|sister|brother|grandmother|grandfather|gender|aged?|\d+[- ]years?[- ]old)\b",
            text,
            re.I,
        )
    )


def check(op, book):
    k = op["parameter"]
    if (
        k not in LEGACY_FAMILIES
        or op.get("family") != LEGACY_FAMILIES[k]
        or op["direction"] != "no_change"
        or op["change"]["from"] not in terms_for(k, book)
        or op["change"]["to"] != LEGACY_FAMILIES[k]
        or op["source_id"] != "nissenbaum2019"
        or op["statistic"] is not None
        or not set(EXCEPTIONS) <= set(op["exceptions"])
    ):
        raise ValueError(
            "Theory requires a role-preserving or purpose-preserving hold with exceptions"
        )


def generate():
    from .review import verify, validate

    book = vocab()
    out = []
    for k, family in FAMILIES.items():
        for t in sorted(terms_for(k, book)):
            inference = (
                "Substitute a different actor with the identical role, authority and relationship."
                if k == "recipient"
                else "Paraphrase the same concrete goal within its category without changing the action or beneficiary."
            )
            exclusions = EXCEPTIONS.copy()
            if k == "transmission_principle":
                inference = "Reword only. Preserve every structured key, form, timing, duration and extent of permission."
                exclusions.append(
                    "Exclude any change to the condition, including scope, form, timing or any structured state."
                )
            op = dict(
                basis="theory_inference",
                id=f"theory-{family}-{t}",
                family=family,
                parameter=k,
                change={"from": t, "to": family},
                direction="no_change",
                preconditions={},
                guards={},
                scope_domains=[
                    d for d in book["domains"] if d != "Technology services"
                ],
                exceptions=exclusions,
                source_id="nissenbaum2019",
                location="Page 9",
                quote=QUOTE,
                evidence_type="theory",
                statistic=None,
                rationale="Nissenbaum CI T3 (roles and capacities), theoretical inference. "
                + inference,
                status="candidate",
                reviewers=[],
                version=1,
            )
            op["quote_verified"] = verify(op)
            validate(op, book)
            out.append(op)
    lines(O / "candidates/theory.jsonl", out)
    write_json_atomic(
        O / "candidates/theory.manifest.json",
        dict(
            mode="TEST ONLY",
            model="gpt-4.1",
            temperature=0,
            llm_used=False,
            count=len(out),
            failed=sum(not x["quote_verified"] for x in out),
            method="CI T3, deterministic instances for review",
        ),
    )
