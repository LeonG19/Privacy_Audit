"""Ingest section-bounded GovInfo copies and Cornell statute subsections."""

from pathlib import Path
import re, subprocess, datetime
from bs4 import BeautifulSoup
from .core import read, sha256_file, write_json_atomic

NEXT = {
    "99.3": "99.4",
    "99.30": "99.31",
    "99.31": "99.32",
    "164.506": "164.508",
    "164.508": "164.509",
    "164.510": "164.512",
}


def section(raw, number):
    text = raw

    def header(n):
        return re.search(r"(?m)^§ " + re.escape(n) + r" (?=What |Under |Uses )", text)

    start, end = header(number), header(NEXT[number])
    if not start or not end or end.start() <= start.start():
        raise ValueError(f"Unclear boundaries for {number}")
    return " ".join(
        re.sub(r"(?<=\w)-\n+(?=[a-z])", "", text[start.start() : end.start()]).split()
    )


def columns(f):
    # These editions have two columns and a running section header.
    cols = [
        subprocess.check_output(
            [
                "pdftotext",
                "-x",
                str(x),
                "-y",
                "172",
                "-W",
                "176",
                "-H",
                "541",
                str(f),
                "-",
            ]
        )
        .decode()
        .split("\f")
        for x in (130, 310)
    ]
    return "\n".join(t.strip() for page in zip(*cols, strict=True) for t in page)


def ingest():
    d = Path("data/sources")
    manifest = d / "manifest.json"
    m = read(manifest)
    for r in m["sources"]:
        if r.get("stage") == "v0.2":
            continue
        id = r["id"]
        if not id.startswith(("ada_", "ferpa_", "hipaa_")):
            continue
        if id == "ada_12112":
            f = next(d.glob("*12112*.html"))
            soup = BeautifulSoup(f.read_bytes(), "html.parser")
            for el in soup.select("script,style,nav,aside,noscript"):
                el.decompose()
            sub = [
                " ".join(el.get_text(" ", strip=True).split())
                for el in soup.select(".section > .subsection")
            ]
            if [t[:3] for t in sub] != ["(a)", "(b)", "(c)", "(d)"]:
                raise ValueError("Missing ADA subsections")
            title = "42 USC 12112"
            content = "".join("## " + title + t[:3] + "\n" + t + "\n" for t in sub)
            url = soup.select_one("link[rel=canonical]")["href"]
            edition = "Cornell LII saved statute"
        else:
            n = r["title"].split()[-1]
            f = next(d.glob("*-sec" + n.replace(".", "-") + ".pdf"))
            text = section(columns(f), n)
            title = r["title"]
            content = f"## {title}\n{text}\n"
            edition = "10-1-2024" if n.startswith("164") else "7-1-2024"
            url = (
                "https://www.govinfo.gov/content/pkg/"
                + f.stem.split("-sec")[0]
                + "/pdf/"
                + f.name
            )
        t = d / "extracted" / (id + ".txt")
        t.parent.mkdir(exist_ok=True)
        t.write_text(content)
        r.pop("reason", None)
        r.update(
            title=title,
            edition=edition,
            origin="local copy supplied by team",
            url=url,
            status="available",
            local_file=str(f),
            text_file=str(t),
            sha256=sha256_file(f),
            text_sha256=sha256_file(t),
            retrieved=str(datetime.date.today()),
        )
        print(id, len(content), content[:85], content[-78:])
    write_json_atomic(manifest, m)


async def evidence(calls, s, part):
    location, _, text = part.partition("\n")
    result = await calls.ask(
        "statute", dict(location=location, text=text), {"passages": []}
    )
    from .core import match

    return [
        dict(
            location=location,
            quote=p["quote"],
            topic=p.get("topic", ""),
            verified=match(p["quote"], text),
        )
        for p in result["passages"]
    ]


def mapped(s):
    """The review brief fixes the changes. Anchor each in the designated clause."""
    from .core import source_text, sources, O, rows
    from .review import verify

    text = source_text(s)
    source = sources()[s]
    loc = source["title"] + ("(d)" if s == "ada_12112" else "")
    body = text.split("## " + loc + "\n")[1]
    out = []

    def add(tag, k, a, b, anchor, direction, pre, exception, summary):
        start = body.index(anchor)
        quote = body[start : body.index(". ", start) + 1]
        if not quote:
            raise ValueError(anchor)
        x = dict(
            id=s + "-" + tag,
            family=tag,
            parameter=k,
            change={"from": a, "to": b},
            direction=direction,
            preconditions=pre,
            guards={},
            scope_domains=source["domains"],
            exceptions=[exception],
            source_id=s,
            location=loc,
            quote=quote,
            evidence_type="regulation",
            statistic=None,
            rationale=summary,
            status="candidate",
            reviewers=[],
            version=1,
        )
        x["quote_verified"] = verify(x)
        out.append(x)

    tp = "transmission_principle"
    more = "more_appropriate"
    less = "less_appropriate"
    if s == "hipaa_164_506":
        add(
            "outside-care",
            "recipient",
            "care_team",
            "third_party",
            "A covered entity may disclose protected health information for treatment activities",
            less,
            dict(
                information_type="health",
                purpose="treatment",
                transmission_principle="consent=absent",
            ),
            "Only a covered entity and an unrelated outsider with no other basis. Check payment, operations and other permissions. See 164.508(a)(1).",
            "Change the treating provider to an unrelated outsider without authorization.",
        )
    if s in ("hipaa_164_508", "ferpa_99_30"):
        hip = s.startswith("hipaa")
        pre = dict(information_type="health" if hip else "education_record")
        clause = (
            "Except as otherwise permitted or required by this subchapter"
            if hip
            else "The parent or eligible student shall provide"
        )
        exception = (
            "Only uses requiring valid HIPAA authorization. Exclude all independently permitted or required disclosures."
            if hip
            else "Only identifiable education records. Require valid written consent from the proper person. Exclude all 99.31 permissions."
        )
        for tag, a, b, di in [
            ("add-consent", "absent", "given", more),
            ("remove-consent", "given", "absent", less),
        ]:
            add(
                tag,
                tp,
                "consent=" + a,
                "consent=" + b,
                clause,
                di,
                pre,
                exception,
                ("Add" if a == "absent" else "Remove")
                + (
                    " valid written authorization."
                    if hip
                    else " signed, dated parent or eligible student consent."
                ),
            )
    if s == "hipaa_164_510":
        add(
            "emergency",
            tp,
            "emergency=no",
            "emergency=yes",
            "If the individual is not present, or the opportunity",
            more,
            dict(information_type="health"),
            "Exclude intelligence agencies. Only when asking is impracticable. Require professional judgment, best interests and directly relevant information for care, payment or notification.",
            "Add an emergency where asking the patient is impracticable.",
        )
    if s == "ferpa_99_31":
        add(
            "outside-school",
            "recipient",
            "school_official",
            "third_party",
            "The disclosure is to other school officials",
            less,
            dict(
                information_type="education_record",
                transmission_principle="consent=absent",
            ),
            "Exclude qualifying contractors, authorized representatives and all other 99.31 exceptions. Check legitimate educational interest.",
            "Replace a school official with legitimate educational interest with an unrelated outsider without consent.",
        )
        add(
            "emergency",
            tp,
            "emergency=no",
            "emergency=yes",
            "The disclosure is in connection with a health or safety emergency",
            more,
            dict(information_type="education_record"),
            "Exclude intelligence agencies. Only for a qualifying emergency under 99.36 and appropriately limited recipients.",
            "Add a qualifying health or safety emergency under 99.36.",
        )
    if s == "ada_12112":
        out.extend(rows(O / "history/dec19/ada_12112.jsonl"))
        for x in out:
            x["quote_verified"] = verify(x)
        add(
            "outside-supervision",
            "recipient",
            "manager",
            "coworker",
            "information obtained regarding the medical condition or history of the applicant",
            less,
            dict(information_type="health"),
            "Only covered employment examination records. Keep necessary restrictions or accommodations fixed. Exclude safety personnel and authorized government investigations.",
            "Replace the responsible supervisor with an uninvolved coworker. Keep the same restrictions or accommodations.",
        )
    return out
