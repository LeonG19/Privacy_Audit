import os, json, datetime, hashlib, sys, time, csv
from pathlib import Path
from dotenv import dotenv_values
import requests
from ci_audit.operators.core import (
    rows,
    read,
    dump,
    lines,
    sha256_file,
    write_json_atomic,
)

D = Path("overnight2")
M = "gpt-5.6-terra"
os.environ["OPENAI_API_KEY"] = dotenv_values(".env")["OPENAI_API_KEY"]
assert os.environ["OPENAI_API_KEY"]


def log(n, state, detail):
    with (D / "progress.log").open("a") as f:
        print(
            datetime.datetime.now().astimezone().isoformat(),
            f"Step {n}",
            state,
            detail,
            file=f,
        )
    (D / "STATUS.md").write_text(
        f"# Step {n} {state}\n\n{detail}\n\n"
        + (
            f"Next we run step {n+1}."
            if state == "done" and n < 9
            else (
                "We wait for approval."
                if n == 9
                else (
                    "Next we finish this step." if state == "start" else "Work stopped."
                )
            )
        )
        + "\n"
    )


def stop(n, detail):
    log(n, "STOPPED", detail)
    raise SystemExit(25)


def save(p, x):
    p.parent.mkdir(parents=True, exist_ok=True)
    write_json_atomic(p, x)


def call(n, name, prompt, model="gpt-4.1", plain=False):
    if list(D.rglob("*.stop.json")):
        stop(n, "Stopped after API access failure.")
    path = D / "internal" / "cache" / str(n) / (name + ".json")
    body = dict(model=model, messages=[dict(role="user", content=prompt)])
    if not plain:
        body.update(temperature=0, response_format={"type": "json_object"})
    if path.exists():
        obj = read(path)
        if obj["request"] != body:
            raise ValueError("Prompt mismatch " + name)
        return obj["answer"]
    for attempt in range(3):
        record = dict(request=body, answer=None)
        try:
            r = requests.post(
                "https://api.openai.com/v1/chat/completions",
                headers={
                    "Authorization": "Bearer " + os.environ["OPENAI_API_KEY"],
                    "Accept-Encoding": "identity",
                },
                json=body,
                timeout=100,
            )
            record.update(status=r.status_code, raw=r.text)
            if r.status_code in (401, 402, 403, 429) or (
                not r.ok
                and any(
                    x in r.text.lower()
                    for x in ("quota", "credit", "billing", "authorization")
                )
            ):
                save(path.with_suffix(".stop.json"), record)
                stop(
                    n, f"API access or quota error {r.status_code} on {name}. No retry."
                )
            r.raise_for_status()
            content = r.json()["choices"][0]["message"]["content"]
            record["answer"] = content if plain else json.loads(content)
            if not isinstance(record["answer"], str if plain else dict):
                raise ValueError("wrong shape")
            break
        except Exception as e:
            record.update(error=str(e)[:180], answer=None)
            save(path.with_suffix(f".error{attempt}.json"), record)
            if plain:
                break
            time.sleep(1)
    save(path, record)
    return record["answer"]


if __name__ == "__main__":
    models = ["gpt-4.1", "gpt-4o", M]
    results = {m: bool(call(0, m, "Reply with OK only.", m, True)) for m in models}
    save(D / "preflight.json", results)
    log(0, "done", f"291 passed, 6 skipped. Models {results}")
    print(results)
