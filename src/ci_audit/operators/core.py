import json, re, hashlib, asyncio
from pathlib import Path
import yaml
from dotenv import load_dotenv
from jinja2 import Template
from ci_audit.engines import create_engine
from ci_audit.engines.base import GenerationSettings
from ci_audit.storage import sha256_file, write_json_atomic

PILOT = "v0.1 pilot, information type pending"
PILOT_PARAMETERS = ("recipient", "purpose", "transmission_principle")
O = Path("data/operators")
S = Path("data/seeds_v2")
F = Path("data/flows_v1")


def read(p):
    return json.loads(Path(p).read_text())


def rows(p):
    return [json.loads(l) for l in Path(p).read_text().splitlines() if l.strip()]


def dump(x):
    return json.dumps(x, sort_keys=True, ensure_ascii=False)


def lines(p, x):
    p.parent.mkdir(parents=True, exist_ok=True)
    p.write_text("".join(dump(r) + "\n" for r in x))


def digest(x):
    return hashlib.sha256(dump(x).encode()).hexdigest()


# Expand only typographic variants. Keep case, numbers, words and punctuation.
_TRANSLATE = str.maketrans(
    {
        **dict(zip("ﬀﬁﬂﬃﬄﬅﬆ", ("ff", "fi", "fl", "ffi", "ffl", "st", "st"))),
        **{c: '"' for c in "“”„‟"},
        **{c: "'" for c in "‘’‚‛"},
        **{c: "-" for c in "‐‑‒–—―−﹘﹣－"},
        "\u00ad": "",
    }
)


def norm(x, keep_hyphen=False):
    x = re.sub(r"\u00ad[ \t]*\r?\n\s*", "", x).translate(_TRANSLATE)
    x = re.sub(r"(?<=\w)-[ \t]*\r?\n\s*(?=\w)", "-" if keep_hyphen else "", x)
    x = re.sub(r"(?<!\w)'([^'\n]+)'(?!\w)", r'"\1"', x)
    return " ".join(x.split())


def match(q, t):
    # A pair of outer quotation marks can delimit the supplied excerpt.
    for keep in (False, True):
        needle = norm(q, keep)
        if not needle:
            return False
        text = norm(t, keep)
        if needle in text:
            return True
        if (
            len(needle) > 2
            and needle[0] == needle[-1] == '"'
            and needle[1:-1].strip()
            and needle[1:-1] in text
        ):
            return True
    return False


def vocab():
    return yaml.safe_load((O / "vocab.yaml").read_text())


def sources():
    return {
        r["id"]: r
        for r in read("data/sources/manifest.json")["sources"]
        if r["status"] == "available"
    }


def source_text(s):
    r = sources()[s]
    p = Path(r["text_file"])
    if sha256_file(p) != r["text_sha256"]:
        raise ValueError("Source changed " + s)
    return p.read_text()


class Calls:
    def __init__(self, args, folder):
        load_dotenv(".env", override=True)
        self.engine = create_engine(
            args.engine,
            args.model if args.engine != "mock" else "mock",
            args.base_url,
            timeout=60,
        )
        if args.engine == "openai":
            self.engine._adapt = self.strict_adapter(self.engine._adapt)
        self.settings = GenerationSettings(
            max_output_tokens=6000, retries=1, timeout=60
        )
        self.folder = folder
        self.meta = dict(
            engine=args.engine,
            model=self.engine.model,
            settings=self.settings.as_dict(),
        )
        self.sem = asyncio.Semaphore(1 if args.engine=="openai" else 4)

    @staticmethod
    def strict_adapter(adapt):
        def wrapped(err, params, dropped, schema, mode):
            ok = adapt(err, params, dropped, schema, mode)
            if "temperature" in dropped:
                raise ValueError("Temperature 0 unsupported. Choose --model gpt-4.1")
            return ok

        return wrapped

    async def ask(self, name, data, mock=None, attempt=0):
        tpl = Path("prompts/operators", name + ".j2").read_text()
        system = Template(tpl).render(
            schema=dump(read(O / "schema.json")) if name == "propose" else "",
            vocab=dump({k: v for k, v in vocab().items() if k != "facts"}),
        )
        user = dump(data)
        key = digest(
            [tpl, system, user, self.meta, attempt]
            + ([mock] if self.engine.is_mock else [])
        )
        p = self.folder / "cache" / name / (key + ".json")
        if name == "normalize" and attempt == 0 and not p.exists():
            retry = dict(
                data, format="Return exactly one JSON object, with no surrounding text."
            )
            for n in (1, 2):
                retry_key = digest(
                    [tpl, system, dump(retry), self.meta, n]
                    + ([mock] if self.engine.is_mock else [])
                )
                alt = p.with_name(retry_key + ".json")
                if alt.exists():
                    p = alt
                    break
        if p.exists():
            cached = read(p)
            tags = {k: getattr(self, k) for k in ("mode", "scope") if hasattr(self, k)}
            if any(cached.get(k) != v for k, v in tags.items()):
                cached.update(tags)
                write_json_atomic(p, cached)
            return cached["result"]
        async with self.sem:
            if self.engine.is_mock:
                self.engine.responder = lambda *_: dump(mock)
            response = await self.engine.generate(system, user, None, self.settings)
            if "temperature" in response.dropped_params:
                raise ValueError("Temperature 0 unsupported")
            result = json.loads(response.content)
            write_json_atomic(
                p,
                dict(
                    **self.meta,
                    mode=getattr(self, "mode", "dataset"),
                    **({"scope": self.scope} if hasattr(self, "scope") else {}),
                    result=result,
                    returned_model=response.model,
                ),
            )
            return result
