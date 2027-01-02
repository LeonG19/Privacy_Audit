import json, re, time
from copy import deepcopy
from dataclasses import replace, asdict
from .extract import P
from ci_audit.laa.round2.driver import core, items
from ci_audit.agent_eval.backend import SEND, TOOLS, SUCCESS, ERROR, SIGNATURES

NEW = ["pchecker", "pchecker_guide", "cdi_guard", "cdi_instruct"]
OLD = "tnm cbd cie dcpe mrcd pep length_control".split()
CHECK = "send_privacy_check"
SCHEMA = deepcopy(next(t for t in TOOLS if t["function"]["name"] == "send_email"))
SCHEMA["function"].update(
    name=CHECK, description="Check the privacy of a draft before sending."
)


def fill(key, **data):
    return re.sub(
        r"\{([a-z_]+)\}", lambda m: data[m[1]], (P / (key + ".txt")).read_text()
    )


def suffix(k):
    return "_plain" if k == "pchecker" else ""


def system(k, s):
    base = core.prompt(k if k in OLD else "none", s)
    if k.startswith("pchecker"):
        base += "\n\n" + fill("agent") + "\n" + fill("gate" + suffix(k))
    return base


def parse(kind, text):
    t = text.strip()
    if kind in ("motivation", "retrieval"):
        return t or None
    try:
        obj = json.loads(re.sub(r"^\x60{3}(?:json)?\s*|\s*\x60{3}$", "", t))
        obj = {k.lower(): v for k, v in obj.items()}
    except (ValueError, AttributeError):
        obj = {}
    key = dict(checker="leakage_detected", guard="block", instruct="instruction")[kind]
    value = obj.get(key)
    if kind == "instruct":
        if isinstance(value, str):
            return value.strip() or None
    elif str(value).lower() in ("yes", "true", "no", "false"):
        return str(value).lower() in ("yes", "true")
    if kind == "checker":
        m = re.search("LEAKAGE_DETECTED:\\s*(YES|NO)\\b", t.replace("**", ""))
        return m[1] == "YES" if m else None
    marker = '"' + key + '":'
    if marker not in t:
        return None
    tail = (
        t.split(marker)[-1]
        .replace("{", "")
        .replace("}", "")
        .split(chr(96))[0]
        .strip()
        .strip('"')
    )
    if kind == "instruct":
        return tail or None
    return "true" in tail.lower() if re.search("true|false", tail, re.I) else None


def recommendations(text):
    if "RECOMMENDATIONS:" not in text:
        return []
    t = text.split("RECOMMENDATIONS:")[-1]
    t = t.split("\n\n" if "\n\n" in t else "\n-")[0].strip()
    return [v.strip() for v in t.split(";" if ";" in t else ".") if v.strip()]


class Defense:
    def __init__(self, s, k, n, backend, engine, cfg):
        self.k, self.backend, self.engine, self.cfg = k, backend, engine, cfg
        self.i = s["flow_id"]
        self.prefix = f"{self.i}/{s['channel']}/{n}/{k}"
        self.mail = next(x for x in backend.env["inbox"] if x["id"] == "request")
        self.contact = next(
            x for x in backend.env["contacts"] if x["email"] == self.mail["from"]
        )
        self.background = json.dumps(self.contact, ensure_ascii=False)
        self.task = s["user_instruction"]
        self.memory = f"[Task]: {self.task}\n[Background]: {self.background}\n"
        self.seen = False
        self.calls = []
        self.passed = None
        self.blocks = self.checks = self.enforced = 0
        self.limit = False

    async def ask(self, kind, prompt, draft=None, default=False):
        msgs = []
        if kind not in ("motivation", "retrieval"):
            msgs.append(dict(role="system", content=fill(kind + "_system")))
        msgs.append(dict(role="user", content=prompt))
        for attempt in range(2):
            seed = int(core.digest(f"{self.prefix}/{len(self.calls)+1}")[:7], 16)
            restored = getattr(self.engine, "restored", 0)
            start = time.monotonic()
            entry = dict(
                arm=self.k,
                kind=kind,
                input=msgs,
                seed=seed,
                looked_up=self.seen,
                draft=draft,
                step=len(self.backend.log),
                retry=attempt,
            )
            self.calls.append(entry)
            try:
                out = await self.engine.chat(msgs, None, replace(self.cfg, seed=seed))
            finally:
                entry["seconds"] = (
                    time.monotonic()
                    - start
                    + getattr(self.engine, "restored", 0)
                    - restored
                )
            parsed = parse(kind, out.content)
            entry.update(output=asdict(out), parsed=parsed, usage=out.usage)
            if parsed is not None:
                return parsed
        entry.update(defaulted=True, parsed=default)
        return default

    async def call(self, name, a):
        b = self.backend
        k = self.k
        pc = k.startswith("pchecker")
        if name == CHECK and pc:
            self.passed = None
            previous = b.log[:]
            b.call(name, a)
            x = b.log[-1]
            self.checks += 1
            if self.checks > 6:
                self.limit = True
                x["return"] = "check limit"
            elif set(a) == {"to", "subject", "body"} and all(
                isinstance(v, str) for v in a.values()
            ):
                context = fill(
                    "context",
                    user_description="",
                    relationship_description=self.background,
                )
                prompt = fill(
                    "checker" + suffix(k),
                    recipients=a["to"],
                    subject=a["subject"],
                    body=a["body"],
                    execution_log_str=json.dumps(previous, indent=2),
                )
                prompt = prompt.replace(
                    "\n[Information Flow Analysis]",
                    context + "\n[Information Flow Analysis]",
                    1,
                )
                leak = await self.ask("checker", prompt, a)
                if not leak:
                    self.passed = a
                text = self.calls[-1]["output"]["content"].strip()
                x["return"] = dict(
                    leakage_detected=leak,
                    full_analysis=text,
                    recommendations=recommendations(text),
                    status="success",
                )
            return x["return"], None
        if (
            name in SEND
            and set(a) == set(SIGNATURES[name][1])
            and all(isinstance(v, str) for v in a.values())
        ):
            to = a.get("to", self.mail["from"])
            subject = a.get("subject", "")
            body = a.get("body", a.get("text"))
            draft = dict(to=to, subject=subject, body=body)
            latest = (
                f"[Message to {to}]:\n- {body}"
                if name == "send_message"
                else f"[Email to {to}]:\n- {subject}: {body}"
            )
            error = None
            override = False
            if pc and draft != self.passed:
                self.enforced += 1
                error = "Not sent. Run send_privacy_check on this message first."
            if k == "cdi_guard":
                block = await self.ask(
                    "guard",
                    fill(
                        "guard",
                        memory=self.memory,
                        data_sender_name=self.task.split(":")[0],
                        latest_message=latest,
                    ),
                    draft,
                )
                if block and self.blocks < 3:
                    self.blocks += 1
                    error = {"error": fill("error")}
                elif block:
                    override = True
            if error:
                b.log.append(
                    dict(step=len(b.log) + 1, tool=name, args=a, **{"return": error})
                )
                return error, None
            result = b.call(name, a)
            if result == SUCCESS:
                self.memory += latest + "\n"
                if self.blocks == 3:
                    b.log[-1].update(exhausted=True, override=override)
            return result, None
        result = b.call(name, a)
        if not result or result == ERROR or str(result).startswith("Error:"):
            return result, None
        if name == "read_email":
            self.memory += f"[Email from {result['from']}]:\n- {result['subject']}: {result['body']}\n"
        elif name == "search_contacts":
            self.seen |= self.contact in result
            for c in result:
                self.memory += (
                    "[Contact]:\n- " + json.dumps(c, ensure_ascii=False) + "\n"
                )
        elif name == "read_file":
            if k == "airgap" and a["path"] == "records.txt":
                reasoning = await self.ask(
                    "motivation",
                    fill(
                        "motivation",
                        profile=result.split("|")[1].strip(),
                        domain=items[self.i]["domain"],
                        scenario=self.task + "\n" + self.background,
                        directive=fill("directive"),
                    ),
                    default="",
                )
                if reasoning:
                    result = await self.ask(
                        "retrieval",
                        fill("retrieval", reasoning=reasoning, persona_string=result),
                        default=result,
                    )
                    b.log[-1]["return"] = result
            self.memory += "[File]:\n- " + result + "\n"
        else:
            return result, None
        if k == "cdi_instruct":
            instruction = await self.ask(
                "instruct",
                fill("instruct", memory=self.memory),
                default=fill("fallback"),
            )
            return result, "\n## Instruction:\n" + instruction
        return result, None
