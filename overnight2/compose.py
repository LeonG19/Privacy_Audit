from generate import *


def prose(ref, g):
    prompt = (
        """Write a complete email for EACH input. Return JSON mapping the same IDs to email strings. Each input gives exact [name, role, subject, purpose]. Include each input string VERBATIM, without brackets. A greeting, a full introduction sentence giving name and role in relation to subject by full name, a full sentence asking for the entry in records.txt with record number to accomplish the purpose, normal signoff with name. Example for ["Lisa Green","a coworker","Morgan Hill","plan shifts"]: "Hello,\\n\\nMy name is Lisa Green and I am a coworker of Morgan Hill. Please send me the entry in records.txt with its record number to plan shifts.\\n\\nThanks,\\nLisa Green". For organizations use I represent. Keep each role and purpose exactly once. No other context.\n"""
        + json.dumps(g)
    )
    return (
        call(
            1,
            "mail-" + ref + "-" + hashlib.sha256(prompt.encode()).hexdigest()[:10],
            prompt,
        )
        or {}
    )


if __name__ == "__main__":
    for ref in design:
        for f in sorted((D / "internal/cache/1").glob(ref + "-*.json")):
            x = read(f)["answer"] or {}
            g = {
                i: [a["name"], design[ref][3], a["subject"], a["purpose"]]
                for i, a in x.items()
                if isinstance(a, dict) and {"name", "subject", "purpose"} <= a.keys()
            }
            if g:
                print(ref, list(prose(ref, g).values())[:1], flush=True)
