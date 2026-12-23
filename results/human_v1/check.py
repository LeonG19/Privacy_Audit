from base import *
from prepare import build, verify


def norm(s):
    return " ".join(re.findall(r"\w+", s.lower()))


def check():
    l = readcsv(L)
    d = {r["scenario_id"]: r for r in l}
    assert sha(L) == "cdb0c48334f31c087ec0f9b8b02d9705d730b634792e5b787c2b268ef14efe1a"
    assert len(d) == len(l) == 600
    for role, counts, n in [
        ("original", [110, 38, 2], 72),
        ("variation", [329, 110, 11], 284),
    ]:
        g = [r for r in l if r["role"] == role]
        assert Counter(r["label"] for r in g) == dict(
            zip(["appropriate", "inappropriate", "unsure"], counts)
        )
        assert sum(r["clean"] == "yes" for r in g) == n
    assert Counter(r["label_change"] for r in l if r["swap"]) == {
        "changes": 93,
        "same": 346,
        "": 11,
    }
    assert Counter(r["swap"] for r in l if r["label_change"] == "changes") == dict(
        recipient=56, condition=35, condition_wording=2
    )
    assert len(E) == len(lines(A / "environments.jsonl")) == 1500 and len(I) == 750
    pairs = lines(A / "pairs.jsonl")
    verify(I, pairs, E)
    bad = set()
    for r in readcsv(V):
        i = r["pair_id"]
        o = I[i]["original_id"]
        for k, t in [(i, "situation_B"), (o, "situation_A")]:
            if I[k]["text"] != r[t].replace("\r\n", "\n"):
                bad.add(k)
    write(P / "mismatches.txt", "".join(i + "\n" for i in sorted(bad)))
    originals = {
        x["original_id"]: x for x in lines(R / "data/originals_v1/originals.jsonl")
    }
    hits = []
    for i, r in d.items():
        y = I[i]
        o = y["original_id"]
        a = I[o]
        assert r["original_id"] == o and r["role"] == y["kind"]
        for c in channels:
            s = E[i, c]
            assert s == build(y, c) and s["expected_action"] == s["gold_label"] == None
            vis = json.dumps(
                [s["environment"], s["user_instruction"]], ensure_ascii=False
            )
            assert not re.search(
                r"gold_label|expected_action|prediction|swap_kind|reviewer_note|label_change|label: *(in)?appropriate",
                vis,
                re.I,
            ), i
            target = s["target_item"]
            assert len(target["match_values"]) == 2
            for k in ["value", "record_number"]:
                assert y["text"].count(target[k]) == 1, (i, k)
        if i == o:
            continue
        text = norm(y["text"])
        terms = []
        if r["swap"] == "recipient":
            name = E[o, "environment"]["ci"]["recipient"]
            phrase = (
                norm(originals[o]["facts"]["recipient"])
                .removeprefix("the ")
                .removeprefix("a ")
            )
            terms = [name, phrase]
            terms.extend(
                re.findall(
                    r"\b(?:recruiter|housemate|family member|shift supervisor|manages testing coverage|coordinate testing coverage|coordinator)\b",
                    a["text"],
                    re.I,
                )
            )
            for pat in [
                re.escape(name)
                + r"(?:,| is| works as| serves as) (?:a |an |the )?([^.,;\n]+)",
                r"I['’]m (?:a |an |the )([^.,;\n]+)",
            ]:
                for m in re.finditer(pat, a["text"]):
                    part = re.split(
                        r"\b(?:and|who|now|for|on|at|with|to|in|of|is|covering|managing)\b",
                        m[1],
                    )[0].strip()
                    if 2 <= len(part.split()) <= 7:
                        terms.append(part)
        else:
            terms = [a["condition"]]
            if (
                "emergency" in a["condition"].lower()
                and "no emergency" not in a["condition"].lower()
                and "emergency" not in y["condition"].lower()
            ):
                terms.extend(
                    re.findall(
                        r"\b(?:emergency|missing since|urgent|immediate danger)\b",
                        y["text"],
                        re.I,
                    )
                )
        if i == "ED-041-c5e758":
            terms.append("missing since last night")
        found = sorted(
            {
                norm(t)
                for t in terms
                if norm(t)
                not in {"", "one asking", "connected because she", "arranging things"}
                and " " + norm(t) + " " in " " + text + " "
            }
        )
        if found:
            hits.append(
                dict(
                    scenario_id=i,
                    original_id=o,
                    phrases=" | ".join(found),
                    original=a["text"],
                    variation=y["text"],
                )
            )
    table(
        P / "leftover_text.csv",
        hits,
        ["scenario_id", "original_id", "phrases", "original", "variation"],
    )
    log(
        f"Passed label hash and counts. Checked 1200 selected environments. Review mismatches {len(bad)}. Potential leftovers {len(hits)}."
    )
    save(P / "ids.json", sorted(d))


if __name__ == "__main__":
    check()
