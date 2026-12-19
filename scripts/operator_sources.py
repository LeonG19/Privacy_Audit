"""Rebuild the local evidence inventory from the requested publishers."""

import datetime, hashlib, json, subprocess, zipfile
from pathlib import Path
from bs4 import BeautifulSoup

D = Path("data/sources")
D.mkdir(parents=True, exist_ok=True)
rows = []
manifest = D / "manifest.json"
prior = (
    {x["id"]: x for x in json.loads(manifest.read_text())["sources"]}
    if manifest.exists()
    else {}
)


def sha(p):
    return hashlib.sha256(p.read_bytes()).hexdigest()


def add(id, title, url, name, domains, terms, kind="pdf"):
    if prior.get(id, {}).get("origin") == "local copy supplied by team":
        rows.append(prior[id])
        return
    p = D / name
    t = D / (id + ".txt")
    row = dict(
        id=id,
        title=title,
        url=url,
        domains=domains,
        terms=terms,
        retrieved=str(datetime.date.today()),
    )
    rows.append(row)
    try:
        if not p.exists():
            subprocess.run(
                ["curl", "-fsSL", "--max-time", "60", url, "-o", str(p)], check=True
            )
        if kind == "pdf":
            pages = (
                subprocess.check_output(["pdftotext", str(p), "-"]).decode().split("\f")
            )
            content = "\n".join(
                f"## Page {i}\n{x.strip()}\n"
                for i, x in enumerate(pages, 1)
                if x.strip()
            )
        elif kind == "zip":
            z = zipfile.ZipFile(p)
            content = "\n".join(
                f"## {f}\n" + z.read(f).decode()
                for f in sorted(z.namelist())
                if f.startswith("survey_")
            )
        elif kind == "csv":
            content = p.read_text()
        else:
            soup = BeautifulSoup(p.read_bytes(), "html.parser")
            if "Request Access" in soup.title.get_text():
                # Never delete a team-supplied document.
                raise ValueError("eCFR redirected to Federal Register Request Access")
            node = (
                soup.find("a", attrs={"name": "d"}).parent
                if id == "ada_12112"
                else soup.find(id=kind)
            )
            if not node:
                raise ValueError("section missing")
            content = f"## {title}\n" + node.get_text(" ", strip=True)
        if len(content) < 400:
            raise ValueError("incomplete text")
        t.write_text(content)
        row.update(
            status="available",
            local_file=str(p),
            text_file=str(t),
            sha256=sha(p),
            text_sha256=sha(t),
        )
    except Exception as e:
        row.update(status="missing", reason=str(e))


for num in ["164.506", "164.508", "164.510", "99.30", "99.31", "99.3"]:
    h = num.startswith("164")
    base = (
        "45/subtitle-A/subchapter-C/part-164/subpart-E"
        if h
        else "34/subtitle-A/part-99/subpart-" + ("A" if num == "99.3" else "D")
    )
    add(
        ("hipaa_" if h else "ferpa_") + num.replace(".", "_"),
        ("45" if h else "34") + " CFR " + num,
        "https://www.ecfr.gov/current/title-" + base + "/section-" + num,
        "section-" + num,
        ["Healthcare" if h else "Education"],
        "US federal regulation",
        "section-" + num,
    )
add(
    "ada_12112",
    "42 USC 12112(d)",
    "https://www.law.cornell.edu/uscode/text/42/12112",
    "12112",
    ["Workplace"],
    "US federal statute. Cornell LII site terms apply.",
    "html",
)
for id, title, name, domain in [
    (
        "apthorpe2018",
        "Discovering Smart Home Internet of Things Privacy Norms Using Contextual Integrity",
        "1805.06031",
        "Smart home",
    ),
    (
        "tran2025",
        "Understanding Privacy Norms Around LLM-Based Chatbots: A Contextual Integrity Perspective",
        "2508.06760",
        "Technology services",
    ),
    (
        "alhelali2026",
        "Contextual Acceptability of Actions for Multiuser Cloud Privacy and Security",
        "2612.06537",
        "Cloud sharing",
    ),
]:
    add(
        id,
        title,
        "https://arxiv.org/pdf/" + name,
        name,
        [domain],
        (
            "arXiv nonexclusive distribution license"
            if name.startswith("18")
            else "CC BY 4.0"
        ),
    )
add(
    "he2024",
    "Contextualizing Interpersonal Data Sharing in Smart Homes",
    "https://petsymposium.org/popets/2024/popets-2024-0051.pdf",
    "popets-2024-0051.pdf",
    ["Smart home"],
    "CC BY 4.0",
)
add(
    "shvartzshnaider2016",
    "Learning Privacy Expectations by Crowdsourcing Contextual Informational Norms",
    "https://ojs.aaai.org/index.php/HCOMP/article/download/13271/13119/16788",
    "hcomp.pdf",
    ["Education"],
    "AAAI copyright. See paper.",
)
for name in ["surveys.zip", "survey_questions.csv"]:
    add(
        name.split(".")[0],
        name,
        "https://yansh.github.io/resources/" + name,
        name,
        ["Education"],
        "No explicit data license found on release page. Keep internal.",
        name.split(".")[1],
    )
# Inventory only. These documents will be supplied by the team.
rows.extend(r for r in prior.values() if r.get("stage") == "v0.2")
if "nissenbaum2019" in prior:
    rows.append(prior["nissenbaum2019"])
for row in rows:
    old = prior.get(row["id"], {})
    if old.get("raw_text_file") and row.get("sha256") == old.get("sha256"):
        row.update(
            raw_text_file=old["raw_text_file"], raw_text_sha256=old["raw_text_sha256"]
        )
(D / "manifest.json").write_text(
    json.dumps(
        dict(
            sources=rows,
            excluded="ConfAIde #4 reports a possible mismatch with Tier 2a labels. Do not use these ratings as evidence.",
            survey="https://yansh.github.io/papers/HCOMP/ provides 16 respondent CSVs. X columns join 1411 question numbers to sender, recipient, attribute, subject and TP. Code contrasts are provisional. Code 1 as yes and 2 as no gives all 36 published ties but 314 and 649 majorities versus 315 and 645 in Table 1. No explicit key found. Confirm before acceptance.",
        ),
        indent=2,
    )
)
