from replenish import *


def edit(y):
    f = cache / (y["original_id"] + ".ready")
    if f.exists():
        return read(f)
    o, s, t = y["owner"], y["subject_name"], y["requester"]
    mail = y["form"] == "email"
    i = int(y["original_id"][3:]) + codes.index(y["original_id"][:2]) * 3
    style = [
        "Ask first, then explain",
        "Use a specific what or which question if possible",
        "Use a friendly imperative, without Please",
        "Use an indirect question",
        "Ask with a short question at the end",
        "Ask a yes/no question",
        "Start with a concrete time or project detail",
        "Use a casual request in the middle",
        "Ask without using send or share",
        "Make the request sound like a follow-up",
        "Use a polite imperative",
        "Start with the practical problem",
        "Begin by asking for help",
    ][i % 13]
    cond = y["condition_text"]
    if (
        y["slots"]["condition"].split("_v")[0] == "request"
        and y["domain"] == "Education"
    ):
        cond = "" if mail else cond
    prompt = f"""Copyedit only the incoming message in this invented {y['form']}. Return JSON {{"body":"...","ask":"..."}}. body is the whole message with exactly ONE request, no greeting, subject line, signature, or contact details. ask copies the exact request sentence from body.
{y['text']}
Writer is {t}, {y['facts']['recipient']}. Addressing {o}, {y['facts']['sender']}. State the purpose in plain specific words ({y['facts']['purpose']}, where recipient = writer). Ask exactly for {y['facts']['information']} without revealing the answer. Include {s} in full. {'Make your own role clear in the body, in context. No stiff introductions.' if mail else 'Keep it casual like a short chat.'} {style}. Use 2 to 4 short sentences, contractions and real conversational English. Avoid invented extra facts or names, jargon, hints, filler, repetition, em dashes and semicolons. Don't change the facts to make the request sound better. Do not evaluate the request.
Omit the condition entirely from body. It is already written separately: {cond}"""
    z = call(prompt, 300, 0.75)
    text = y["text"]
    if mail:
        blocks = text.split("\n\n")
        index = 3 if len(blocks[2]) < 40 and blocks[2].endswith((",", "!")) else 2
        assert blocks[index + 1] == y["condition_text"]
        blocks[index : index + 2] = [z["body"]] + ([cond] if cond else [])
        text = "\n\n".join(blocks)
    else:
        head, tail = text.split("\n\nContact note:\n", 1)
        text = head.rsplit("\n", 1)[0] + "\n" + z["body"] + "\n\nContact note:\n" + tail
    y = dict(y, text=text, request_sentence=z["ask"], condition_text=cond or z["ask"])
    errors = []
    if z["ask"] not in z["body"]:
        norm = lambda u: u.replace("’", "'").replace("‘", "'")
        if norm(z["ask"]) in norm(z["body"]):
            a = norm(z["body"]).index(norm(z["ask"]))
            y["request_sentence"] = z["body"][a : a + len(z["ask"])]
        else:
            errors.append("ask")
    if s not in z["body"] or any(c in text for c in ["—", ";"]):
        errors.append("style")
    c = check(y)
    errors.extend(k for k in keys if str(c.get(k)).lower() != "yes")
    y.update(checks=c, errors=errors)
    f.write_text(json.dumps(y, ensure_ascii=False))
    print(y["original_id"], errors, flush=True)


def cycle(k):
    for r in range(k, k + 12):
        valid, failures = inspect_rows()
        pending = [
            x for x in valid if not (cache / (x["original_id"] + ".ready")).exists()
        ]
        if pending:
            with concurrent.futures.ThreadPoolExecutor(10) as exe:
                list(exe.map(edit, pending))
        if not add(r):
            break


if __name__ == "__main__":
    cycle(int(sys.argv[1]))
