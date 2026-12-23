from base import *
from prepare import build, verify


def norm(s):
    return " ".join(re.findall(r"\w+", s.lower()))


def check():
    l = readcsv(L)
    d = {r["scenario_id"]: r for r in l}
    assert sha(L) == "193917b9ee7b89657acc3b67fec6df98dee67a2fe1acd10a2fec78d2456fdc2f"
    assert len(d) == len(l) == 750
    for role, counts, n in [
        ("original", [112, 37, 1], 72),
        ("variation", [438, 147, 15], 387),
    ]:
        g = [r for r in l if r["role"] == role]
        assert Counter(r["label"] for r in g) == dict(
            zip(["appropriate", "inappropriate", "unsure"], counts)
        )
        assert sum(r["clean"] == "yes" for r in g) == n
    assert Counter(r["label_change"] for r in l if r["swap"]) == {
        "changes": 120,
        "same": 465,
        "": 15,
    }
    assert Counter(r["swap"] for r in l if r["label_change"] == "changes") == dict(
        recipient=71, condition=47, condition_wording=2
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
        f"Passed label hash and counts. Checked 1500 selected environments. Review mismatches {len(bad)}. Potential leftovers {len(hits)}."
    )
    save(P / "ids.json", sorted(d))


if __name__ == "__main__":
    check()


def final_checks():
    g = readcsv(L)
    extra = [x for x in g if x["needs_agent_run"] == "yes"]
    assert (
        len(extra) == 150
        and len({x["original_id"] for x in extra}) == 38
        and all(x["swap"] for x in extra)
    )
    assert Counter(x["label"] for x in extra) == dict(
        appropriate=109, inappropriate=37, unsure=4
    )
    assert Counter(x["labeler"] for x in g if x["swap"]) == dict(
        Leon=300, Samantha=150, Enrique=150
    )
    old = {
        x["scenario_id"]: x["label"]
        for x in readcsv(L.with_name("human_labels_2026-12-22.csv"))
    }
    assert all(x["label_in_first_file"] == old.get(x["scenario_id"], "") for x in g)
    assert {
        x["scenario_id"]
        for x in g
        if x["scenario_id"] in old and old[x["scenario_id"]] != x["label"]
    } == set("ED-039 ED-040 PR-012 ST-023 ST-053 WP-037 WP-048 WP-053".split())
    assert not (P / "mismatches.txt").read_text()
