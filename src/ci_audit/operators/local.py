"""Import local copies of regulatory sources without replacing their original bytes."""

import datetime, re, subprocess
from copy import copy
from pathlib import Path
from bs4 import BeautifulSoup
from .core import O, read, sha256_file, write_json_atomic
from .propose import propose


def extract(path):
    if path.suffix.lower() == ".pdf" or path.read_bytes()[:4] == b"%PDF":
        text = subprocess.check_output(["pdftotext", str(path), "-"]).decode()
    else:
        text = path.read_text(encoding="utf-8-sig")
        if re.search(r"<(?:html|body|section|div|p|cfrdoc)\b", text, re.I):
            text = BeautifulSoup(text, "html.parser").get_text(" ", strip=True)
    if "Federal Register :: Request Access" in text or len(text.strip()) < 100:
        raise ValueError(f"Blocked or empty regulatory file {path}")
    return text


def register_local(root=Path("data/sources")):
    path = root / "manifest.json"
    manifest = read(path)
    imported = []
    for f in sorted(root.iterdir()):
        if (
            not f.is_file()
            or f.name.startswith(".")
            or f.suffix.lower()
            not in ("", ".html", ".htm", ".txt", ".md", ".xml", ".pdf")
        ):
            continue
        if not re.search(
            r"hipaa|ferpa|(?<!\d)(164[._ -](506|508|510)|99[._ -](30|31|3))(?!\d)",
            f.stem,
            re.I,
        ):
            continue
        text = extract(f)
        matches = [
            s
            for s in manifest["sources"]
            if s["id"].startswith(("hipaa_", "ferpa_"))
            and re.search(
                r"(?<!\d)" + s["title"].split()[-1].replace(".", "[._ -]") + r"(?!\d)",
                f.stem,
            )
        ]
        if not matches:
            matches = [
                s
                for s in manifest["sources"]
                if s["id"].startswith(("hipaa_", "ferpa_"))
                and re.search(
                    r"(?:§|CFR)\s*" + re.escape(s["title"].split()[-1]) + r"(?!\d)",
                    text,
                    re.I,
                )
            ]
        if len(matches) != 1:
            raise ValueError(f"Identify one section in the filename of {f}")
        row = matches[0]
        if row["id"] in imported:
            raise ValueError(f"Duplicate section {f}")
        sha = sha256_file(f)
        if (
            row.get("sha256") == sha
            and (O / "candidates" / (row["id"] + ".jsonl")).exists()
        ):
            continue
        dest = root / "extracted" / (row["id"] + "-" + sha[:12] + ".txt")
        dest.parent.mkdir(exist_ok=True)
        dest.write_text(
            "".join(
                f"## {row['title']} page {i}\n{x.strip()}\n"
                for i, x in enumerate(text.split("\f"), 1)
                if x.strip()
            )
        )
        row.pop("reason", None)
        row.update(
            status="available",
            local_file=str(f),
            text_file=str(dest),
            sha256=sha,
            text_sha256=sha256_file(dest),
            retrieved=str(datetime.date.today()),
            origin="local copy supplied by team",
        )
        imported.append(row["id"])
    if imported:
        write_json_atomic(path, manifest)
    return imported


async def ingest(args):
    found = register_local()
    if not found:
        print("No new local HIPAA or FERPA files.")
    for source in found:
        request = copy(args)
        request.source = source
        await propose(request)
