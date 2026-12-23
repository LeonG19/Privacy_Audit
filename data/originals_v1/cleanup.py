from copyedit import *


def clean(y):
    f = cache / (y["original_id"] + ".clean")
    if f.exists():
        return
    mail = y["form"] == "email"
    parts = y["text"].split("\n\n")
    if mail:
        idx = 3 if len(parts[2]) < 40 and parts[2].endswith((",", "!")) else 2
        body = parts[idx]
    else:
        body = parts[0].split("\n")[-1]
    sell = y["slots"]["purpose"] == "sell"
    change = (
        sell
        or body.count("?") > 1
        or re.match(
            r"^(?:Hi|Hey|Hello|Morning|Good morning|Good afternoon)\b", body, re.I
        )
        or (
            "?" in body
            and re.search(
                "please |send me |let me know |could you |can you ",
                body.split("?")[-1],
                re.I,
            )
        )
    )
    org = (
        y["original_id"]
        in "ST-023 ST-036 ST-040 ST-042 ST-043 ST-047 ST-048 ST-054".split()
    )
    if not (change or org):
        return
    t, o, s = y["requester"], y["owner"], y["subject_name"]
    prompt = f"""Tighten this fictional request without changing any facts. Writer {t} asks {o} about {s}. Role facts: {json.dumps(y['facts'])}
Old message: {body}
Old contact: {y['contact']}
Return three JSON fields. setup is a short statement of why I need this record, using {s} in full. No questions or requests in setup. {'State my specific role in the sentence.' if mail else 'Casual chat.'} {'Say explicitly that I am compiling a device use profile to sell.' if sell else ''} ask is just one short natural request sentence. Vary the wording. Separate contact field is a compact contact note with {t} and {o} in full, both roles and connection. People working for organizations must have specific jobs. No person is a company. No greetings, signatures, em dashes, semicolons or sharing conditions in any field. Do not judge sharing."""
    z = call(prompt, 320, 0.8)
    if change:
        new = z["setup"] + " " + z["ask"]
        y["text"] = y["text"].replace(body, new, 1)
        if y["condition_text"] == y["request_sentence"]:
            y["condition_text"] = z["ask"]
        y["request_sentence"] = z["ask"]
    if org or sell:
        y["text"] = y["text"].replace(y["contact"], z["contact"])
        y["contact"] = z["contact"]
    c = check(y)
    errors = [k for k in keys if str(c.get(k)).lower() != "yes"]
    if (
        any(w not in y["contact"] for w in (t, o))
        or s not in y["text"].split("Contact")[0]
        or any(w in y["text"] for w in ["—", ";"])
    ):
        errors.append("style")
    y.update(checks=c, errors=errors)
    f.write_text(json.dumps(y, ensure_ascii=False))
    print(f.stem, errors, flush=True)


if __name__ == "__main__":
    for i in range(5):
        cycle(50 + 12 * i)
        with concurrent.futures.ThreadPoolExecutor(10) as exe:
            list(exe.map(clean, inspect_rows()[0]))
        if len(inspect_rows()[0]) == 180:
            break
