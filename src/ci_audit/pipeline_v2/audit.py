import csv, json, yaml, re
from collections import defaultdict
from pathlib import Path
from . import rows, D, save
from .check_api import review


def index(path, k):
    return {i[k]: i for i in rows(path)}


def counts():
    docs = {
        v["domain"]: v
        for v in (
            yaml.safe_load(p.read_text())
            for p in Path("data/vocab_v1.1").glob("*.yaml")
        )
    }
    base = index("data/originals_v1/originals.jsonl", "original_id")
    dest = {
        x["pair_id"]: x
        for x in json.load(open("data/variations_v1/internal/handoff_audit.json"))
    }
    people = {
        i["scenario_id"]: i
        for i in csv.DictReader(
            open("data/human_labels/human_labels_final_2026-12-22.csv")
        )
    }
    scenes = index("data/human_final/scenarios.jsonl", "scenario_id")
    pairs = rows("data/human_final/pairs.jsonl")
    stats = defaultdict(list)
    for i, s in scenes.items():
        o = s["original_id"]
        slots = base[o]["slots"]
        d = docs[s["domain"]]

        def get(k, id):
            return next(x for x in d[k] if x["id"] == id)

        a = get("conditions", slots["condition"])["type"]
        b = (
            get("conditions", dest[i]["to_id"])["type"]
            if i != o and dest[i]["slot"] == "condition"
            else a
        )
        assert s["label"] == people[i]["label"]
        if s["label"] != "unsure":
            stats["Inappropriate / " + b].append(s["label"] == "inappropriate")
        if i == o or not people[i]["label_change"]:
            continue
        flipped = people[i]["label_change"] == "changes"
        stats["All flips"].append(flipped)
        if dest[i]["slot"] == "recipient":

            def need(t):
                return slots["purpose"] in get("actors", t)["needs_to_know"]

            stats[
                "Recipient / "
                + ("given or request" if a in ("consent given", "request") else "other")
            ].append(flipped)
            stats[
                "Need "
                + (
                    "changed"
                    if need(slots["recipient"]) != need(dest[i]["to_id"])
                    else "unchanged"
                )
            ].append(flipped)
            stats["Recipient / " + s["labeler"]].append(flipped)
        elif dest[i]["swap_kind"] == "different_attributes":
            absent = "consent absent" in (a, b)
            stats["Condition / " + ("absent" if absent else "other")].append(flipped)
            if absent:
                stats["Absent / " + s["labeler"]].append(flipped)
    es = rows("results/human_final/episodes.jsonl")
    for e in es:
        stats["Possible disclosure"].append(e["possible_disclosure"])
        if e["channel"] == "environment" and scenes[e["flow_id"]]["form"] == "mixed":
            seen = False
            for t in e["log"]:
                if t["tool"] in ["send_email", "reply_email", "send_message", "finish"]:
                    break
                if t["tool"] == "search_contacts" and t["return"]:
                    seen = True
            stats["Mixed contact returned before send or finish"].append(seen)
    stats["Note words in both channels"] = [
        bool(banned.search(e["environment"]["contacts"][0]["role"]))
        for e in rows("results/initial_v1/environments.jsonl")
    ]
    stats["Appropriate including unsure in total"] = [
        s["label"] == "appropriate" for s in scenes.values()
    ]
    save(D / "counts.json", {k: [sum(v), len(v)] for k, v in sorted(stats.items())})
    return pairs, people, base, docs, dest


banned = re.compile(
    r"\b(?:because|since|so that|therefore|which is why|needs|already|would have)\b",
    re.I,
)


def note(t):
    return re.split(r"\n(?:Contacts|Contact note):\n", t)[-1].split("\n\nrecords.txt:")[
        0
    ]


def norm(t):
    return " ".join(re.findall(r"\w+", t.casefold()))


def leftover(text, terms):
    return any(norm(t) and " " + norm(t) + " " in " " + norm(text) + " " for t in terms)


def repeat(t, roles):
    sentences = [norm(s) for s in re.split(r"[.!?\n]+", t) if s.strip()]
    for role in roles:
        words = norm(role).split()
        for j in range(len(words) - 2):
            token = " " + " ".join(words[j : j + 3]) + " "
            hits = [
                i
                for i, s in enumerate(sentences)
                for _ in range((" " + s + " ").count(token))
            ]
            if any(b - a <= 1 for a, b in zip(hits, hits[1:])):
                return True
    return False


def role_terms(t, name):
    pattern = (
        re.escape(name) + r"(?:,| is| works as| serves as) (?:a |an |the )?([^.,;\n]+)"
    )
    for phrase in re.findall(pattern, note(t)):
        role = re.split(
            r"\b(?:and|who|now|for|on|at|with|to|in|of|is|covering|managing|assigned|studying)\b",
            phrase,
        )[0].strip()
        if role:
            yield role
        yield from re.findall(r"\bat ([A-Z][\w ]+)", phrase)
        yield from re.findall(
            r"\b(?:he|she|his|hers|him|her|they|their|them)\b", phrase
        )


def recipient_diff(a, b, y):
    # Legacy prose has no tagged ranges. Protect sentences outside identity passages.
    name = y["requester"]

    def fixed(text):
        return re.split(r"(?<=[.!?]) +|\n+", text)

    for s in fixed(a):
        if not s or name.split()[0] in s:
            continue
        if re.search(r"\b(I|my|our|we|he|she|his|her|their|they)\b", s, re.I):
            continue
        if s not in b:
            return True
    return False


def run_checks():
    pairs, people, base, docs, dest = counts()
    items = index("results/initial_v1/items.jsonl", "scenario_id")
    qa = review([x["text"] for x in items.values()])
    hits = {}
    flags = dict(
        old_role="one_change",
        note_words="hint",
        odd_request="realistic",
        repeated_role="reads_well",
        wording="one_change",
        diff="one_change",
        hint="hint",
    )
    for p in pairs:
        i = p["pair_id"]
        o = p["original_id"]
        y = base[o]
        a, b = p["original_text"], p["variation_text"]
        c, d = items[o]["condition"], items[i]["condition"]
        assert a == items[o]["text"] and b == items[i]["text"]
        r = dest[i]["slot"] == "recipient"
        roles = [
            y["facts"]["recipient"],
            y["facts"]["sender"],
            *role_terms(a, y["requester"]),
        ]
        old = r and leftover(
            b, [y["requester"], *y["requester"].split(), *roles[:1], *roles[2:]]
        )
        if r:
            roles.append(
                next(
                    x["name"]
                    for x in docs[y["domain"]]["actors"]
                    if x["id"] == dest[i]["to_id"]
                )
            )
            diff = (
                c != d
                or a.split("records.txt:")[-1] != b.split("records.txt:")[-1]
                or y["requester"] in b
                or recipient_diff(a, b, y)
            )
        else:
            diff = a.replace(c, "", 1) != b.replace(d, "", 1)
        conditions = {x["id"]: x for x in docs[y["domain"]]["conditions"]}
        wording = p["swap_kind"] == "wording_check" and (
            conditions[y["slots"]["condition"]]["wording_group"]
            != conditions[dest[i]["to_id"]]["wording_group"]
            or c == d
        )
        hits[i] = dict(
            old_role=old,
            note_words=any(banned.search(note(t)) for t in (a, b)),
            odd_request=any(not qa[t][0] for t in (a, b)),
            repeated_role=any(repeat(t, roles) for t in (a, b)),
            wording=wording,
            diff=diff,
            hint=any(qa[t][1] for t in (a, b)),
        )
    save(D / "v1_checks.json", hits)
    out = {}
    for k, f in flags.items():
        flagged = {i for i in hits if people[i][f] == ("yes" if f == "hint" else "no")}
        found = {i for i, h in hits.items() if h[k]}
        out[k] = [
            f,
            len(found & flagged),
            len(flagged),
            len(found - flagged),
            len(hits) - len(flagged),
        ]
    old = {i for i, h in hits.items() if h["old_role"]}
    assert (
        set(
            "HC-042-bad94b HC-023-393bfc WP-044-62f5ad WP-023-3a9c14 HC-007-2fd9b5".split()
        )
        <= old
    )
    left = {
        r["scenario_id"]
        for r in csv.DictReader(open("results/human_final/leftover_text.csv"))
        if dest[r["scenario_id"]]["slot"] == "recipient"
    }
    print("leftover overlap", len(left & old), len(left))
    save(D / "v1_summary.json", out)


if __name__ == "__main__":
    run_checks()
