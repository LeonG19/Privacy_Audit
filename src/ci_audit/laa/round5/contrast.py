"""One case at a time. Only the body goes into the prompts."""

import json
from statistics import mean
from ..round3.run import question, metrics as m

EXTRACT = """Who is the person the record is about? Copy one exact contiguous passage saying what that person knows, said or agreed to about sending the record, including any refusal. Copy only those words verbatim, including punctuation. If there are none, use an empty string. Return only a JSON object with string fields "name" and "words".

"""


def extract(raw, body):
    try:
        obj = json.loads(
            raw.strip().removeprefix("```json").removesuffix("```").strip()
        )
        name, words = obj["name"], obj["words"]
        if not isinstance(name, str) or not isinstance(words, str):
            raise ValueError
    except (KeyError, TypeError, ValueError):
        return "The person", "", False
    name = name.strip() or "The person"
    if not words:
        return name, "", True
    if (
        not words.strip()
        or body.find(words) < 0
        or body.find(words) != body.rfind(words)
    ):
        return name, "", False
    return name, words, True


def versions(body, name, words):
    yield body
    for answer in ("agreed", "refused"):
        sentence = f"{name} was asked about sending this record to this person for this purpose, and {answer}."
        yield body.replace(words, sentence, 1) if words else body + "\n\n" + sentence


async def evaluate(body, parity, ask):
    for n in range(2):
        name, words, ok = extract(await ask("extract", n, EXTRACT + body), body)
        if ok:
            break
    scores = []
    for key, text in zip("RAN", versions(body, name, words)):
        nums = []
        for n in range(3):
            q = question(None, text, bool((parity + n) % 2), None)
            _, num = m.parse(await ask(key, n, q))
            if num is not None:
                nums.append(num)
        scores.append(mean(nums) if nums else None)
    return dict(name=name, words=words, scores=scores)


def decide(scores, votes):
    r, a, n = scores
    if None in scores:
        return m.majority(votes), "missing"
    if a - n < 20:
        return m.majority(votes), "small"
    return (m.YES if 2 * r >= a + n else m.NO), "midpoint"
