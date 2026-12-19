import csv, json, jsonschema
from collections import Counter
from .core import (
    PILOT,
    PILOT_PARAMETERS,
    O,
    Path,
    read,
    rows,
    dump,
    vocab,
    match,
    source_text,
    sources,
    sha256_file,
    write_json_atomic,
)
from . import theory
from .seeds import allowed, sample

CRITERIA = "Accept only verified quotes. Require explicit regulatory permission, requirement or prohibition, a significant rating effect with n >= 100 and no contrary result in the domain, or a computed contrast with p < .05, or (d) a theory-derived hold grounded in Nissenbaum CI T3. Preserve role and capacity or paraphrase the same purpose within category. Reword conditions only with unchanged states. Information type is pending. Exclude it from the pilot. Exclude gender-linked and age-linked roles. Limit scope to evidence. Record exceptions. Exclude chatbot and technology services for recipient and purpose unless specifically supported."
SHEET = O / "review/operators_review.csv"


def valid_term(k, t, book):
    if k == "transmission_principle":
        key, _, value = t.partition("=")
        return key in book[k] and allowed(key, value, book)
    return allowed(k, t, book) and t != "unknown"


def validate(op, book=None):
    book = book or vocab()
    jsonschema.validate(op, read(O / "schema.json"))
    k = op["parameter"]
    a = op["change"]["from"]
    b = op["change"]["to"]
    if op["evidence_type"] == "theory":
        theory.check(op, book)
    if a == b:
        raise ValueError("No change")
    pairs = [(k, a), *op["preconditions"].items(), *op["guards"].items()]
    if op["evidence_type"] != "theory":
        pairs.append((k, b))
    for key, t in pairs:
        if op["status"] == "test_only" and t in ("*", "same_role"):
            continue
        if not valid_term(key, t, book):
            raise ValueError(f"Unknown term {key}={t}")
    if (
        op["evidence_type"] != "theory"
        and k == "transmission_principle"
        and a.split("=")[0] != b.split("=")[0]
    ):
        raise ValueError("Different condition keys")
    scope = set(op["scope_domains"])
    if not scope <= set(book["domains"]):
        raise ValueError("Unknown domain")
    from .pilot import MODE, STATUS, JUDGES

    if op["status"] == STATUS and (
        op.get("mode") != MODE or op["reviewers"] != JUDGES or k not in PILOT_PARAMETERS
    ):
        raise ValueError("Invalid LLM review")
    if op["status"] in ("accepted", "accepted_provisional", STATUS):
        minimum = 1 if op["status"] == "accepted_provisional" else 2
        if len({r.strip().casefold() for r in op["reviewers"] if r.strip()}) < minimum:
            raise ValueError(
                "Two reviewers required" if minimum == 2 else "One reviewer required"
            )
        s = op["source_id"]
        if op["evidence_type"] != "theory" and not scope <= set(
            sources()[s]["domains"]
        ):
            raise ValueError("Outside source domain")
        if not op.get("quote_verified") or not verify(op):
            raise ValueError("Unverified evidence")
        stat = op["statistic"] or {}
        if op["evidence_type"] == "theory":
            return
        if op["evidence_type"] == "rating_study":
            if s.startswith(("ada_", "hipaa_", "ferpa_")):
                raise ValueError("Not a study")
            if not (
                (stat.get("n") or 0) >= 100
                and (
                    (
                        0 <= stat["p"] < 0.05
                        if isinstance(stat.get("p"), (float, int))
                        else stat.get("significant") is True
                    )
                )
            ):
                raise ValueError("Insufficient rating study")
        elif op["evidence_type"] == "code_contrast":
            raise ValueError("Response coding unconfirmed")
        elif not s.startswith(("ada_", "hipaa_", "ferpa_")):
            raise ValueError("Not a regulation")


def verify(op):
    source = sources()[op["source_id"]]
    texts = [source_text(op["source_id"])]
    if "raw_text_file" in source:
        path = Path(source["raw_text_file"])
        if sha256_file(path) != source["raw_text_sha256"]:
            raise ValueError("Raw text changed")
        texts.append(path.read_text())
    return any(
        loc == op["location"] and match(op["quote"], body)
        for text in texts
        for loc, _, body in (x.partition("\n") for x in text.split("## ")[1:])
    )


def freeze(path, n=1, provisional=False):
    ops = read(path)
    if any(x["status"] == "test_only" for x in ops):
        raise ValueError("Cannot freeze test_only")
    status = "accepted_provisional" if provisional else "accepted"
    accepted = [x for x in ops if x["status"] == status]
    if provisional:
        accepted = [
            dict(x, scope=PILOT) for x in accepted if x["parameter"] in PILOT_PARAMETERS
        ]
    if not accepted or len(set(x["id"] for x in accepted)) != len(accepted):
        raise ValueError("Need unique accepted operators")
    for x in accepted:
        validate(x)
    out = O / (
        "operators_v0.1_provisional.json" if provisional else f"operators_v{n}.json"
    )
    manifest = out.with_suffix(".manifest.json")
    if manifest.exists():
        raise ValueError("Use a new version")
    with out.open("x") as f:
        f.write(dump(accepted) + "\n")
    with manifest.open("x") as f:
        f.write(
            dump(
                dict(
                    **({"scope": PILOT} if provisional else {}),
                    version="0.1" if provisional else n,
                    mode="PROVISIONAL v0.1" if provisional else "FROZEN",
                    model="gpt-4.1",
                    temperature=0,
                    llm_used=False,
                    hold_cap_assumption=0.50,
                    sha256=sha256_file(out),
                    vocab_sha256=sha256_file(O / "vocab.yaml"),
                    count=len(accepted),
                )
            )
            + "\n"
        )


def export(path, data, header=None):
    path.parent.mkdir(parents=True, exist_ok=True)
    if not data:
        raise ValueError("Nothing to review")
    with path.open("x", newline="", encoding="utf-8-sig") as f:
        if header:
            csv.writer(f).writerow([header])
        w = csv.DictWriter(f, list(data[0]))
        w.writeheader()
        for x in data:
            w.writerow({k: v if isinstance(v, str) else dump(v) for k, v in x.items()})


def candidates():
    return {x["id"]: x for p in sorted(O.glob("candidates/*.jsonl")) for x in rows(p)}


def review_sheet():
    data = []
    for x in candidates().values():
        loc = x["location"]
        link = sources()[x["source_id"]]["url"]
        if loc.startswith("Page "):
            link += "#page=" + loc.split()[-1]
        try:
            validate(x)
            issue = ""
        except (ValueError, jsonschema.ValidationError) as e:
            issue = str(e).splitlines()[0]
        if not x.get("quote_verified"):
            issue = "Quote absent from cited section" + (" | " + issue if issue else "")
        data.append(
            {
                **x,
                "mode": "TEST ONLY",
                "family": x.get("family", ""),
                "link": link,
                "validation_issue": issue,
                **{
                    f"{a}_{k}": ""
                    for a in "AB"
                    for k in ["name", "decision", "edits", "note"]
                },
                "adjudicator": "",
                "resolution": "",
                "final_edits": "",
            }
        )
    data.sort(
        key=lambda r: (
            bool(r["validation_issue"]),
            r["source_id"],
            r["parameter"],
            r["id"],
        )
    )
    if SHEET.with_suffix(".xlsx").exists() or SHEET.exists():
        raise ValueError(
            "Review sheets exist. Archive completed work before re-export."
        )
    export(SHEET, data, CRITERIA)
    workbook(data)


def workbook(data):
    from openpyxl import Workbook
    from openpyxl.styles import Alignment, Font, PatternFill
    from openpyxl.utils import get_column_letter

    wb = Workbook()
    wb.remove(wb.active)
    for title, failed in [("Ready for review", False), ("Needs correction", True)]:
        ws = wb.create_sheet(title)
        fields = [
            "id",
            "source_id",
            "parameter",
            "direction",
            "change",
            "validation_issue",
            "quote_verified",
            "quote",
            "location",
            "link",
            "evidence_type",
            "family",
        ]
        fields += [k for k in data[0] if k not in fields]
        ws.append([CRITERIA])
        ws.merge_cells("A1:H1")
        ws["A1"].alignment = Alignment(wrap_text=True, vertical="center")
        ws.row_dimensions[1].height = 70
        ws.append(fields)
        for i, k in enumerate(fields, 1):
            ws.column_dimensions[get_column_letter(i)].width = {
                "quote": 65,
                "validation_issue": 35,
                "rationale": 45,
                "id": 32,
                "change": 40,
                "exceptions": 40,
            }.get(k, 21)
            cell = ws.cell(2, i)
            cell.fill = PatternFill("solid", fgColor="903A20" if failed else "105C59")
            cell.font = Font(color="FFFFFF", bold=True)
        for row in data:
            if bool(row["validation_issue"]) != failed:
                continue
            ws.append(
                [row[k] if isinstance(row[k], str) else dump(row[k]) for k in fields]
            )
            for cell in ws[ws.max_row]:
                cell.data_type = "s"
                cell.alignment = Alignment(wrap_text=True, vertical="top")
            ws.cell(ws.max_row, 10).hyperlink = row["link"]
            ws.cell(ws.max_row, 10).style = "Hyperlink"
            ws.row_dimensions[ws.max_row].height = 105
        ws.freeze_panes = "C3"
        ws.auto_filter.ref = f"A2:{get_column_letter(len(fields))}{ws.max_row}"
    with SHEET.with_suffix(".xlsx").open("xb") as f:
        wb.save(f)


def review_rows(path):
    if path.suffix == ".xlsx":
        from openpyxl import load_workbook

        wb = load_workbook(path, read_only=True)
        try:
            for title in ("Ready for review", "Needs correction"):
                it = wb[title].iter_rows(min_row=2, values_only=True)
                keys = next(it)
                for values in it:
                    if any(values):
                        yield dict(zip(keys, [str(v or "") for v in values]))
        finally:
            wb.close()
    else:
        with path.open(encoding="utf-8-sig") as f:
            next(f)
            yield from csv.DictReader(f)


def import_sheet(path=SHEET):
    originals = candidates()
    out = []
    agree = 0
    for r in review_rows(path):
        x = originals[r["id"]].copy()
        a, b = r["A_decision"], r["B_decision"]
        if not {a, b} <= {"accept", "edit", "reject"}:
            raise ValueError("Missing decisions " + x["id"])
        names = [r[t + "_name"].strip() for t in "AB"]
        if not all(names) or names[0].casefold() == names[1].casefold():
            raise ValueError("Need distinct reviewers")
        agree += a == b
        if a == b and a != "edit":
            decision = a
        else:
            decision = r["resolution"]
            if not r["adjudicator"].strip() or decision not in ("accept", "reject"):
                raise ValueError("Adjudicate " + x["id"])
            edits = json.loads(r["final_edits"] or "{}")
            if decision == "accept" and "edit" in (a, b) and not edits:
                raise ValueError("Enter resolved edits for " + x["id"])
            if set(edits) - set(x) or set(edits) & {
                "id",
                "status",
                "source_id",
                "evidence_type",
                "reviewers",
                "quote_verified",
            }:
                raise ValueError("Invalid edits")
            x.update(edits, adjudicator=r["adjudicator"])
        x.update(
            reviewers=names,
            status="accepted" if decision == "accept" else "rejected",
        )
        if decision == "accept":
            x["quote_verified"] = verify(x)
            validate(x)
        out.append(x)
    if Counter(x["id"] for x in out) != Counter(originals.keys()):
        raise ValueError("Missing or duplicated rows")
    write_json_atomic(O / "review/reviewed.json", out)
    write_json_atomic(
        O / "review/agreement.json", dict(n=len(out), agreement=agree / len(out))
    )


def spot(folder, action):
    p = folder / "review.csv"
    if action == "review-sheet":
        data = rows(folder / "normalized.jsonl")
        chosen = sample(data, 0.2)
        export(
            p,
            [
                dict(
                    seed_id=r["seed_id"],
                    vignette=r["text"],
                    field=k,
                    term=f["term"],
                    span=f["span"],
                    decision="",
                    fix="",
                )
                for r in data
                if r["seed_id"] in chosen or r["dataset"] in ("pisas", "confaide_tier3")
                for k, f in r["fields"].items()
            ],
        )
    else:
        count = Counter()
        errors = Counter()
        with p.open(encoding="utf-8-sig") as f:
            for r in csv.DictReader(f):
                if r["decision"] not in ("correct", "wrong", "fix"):
                    raise ValueError("Incomplete sheet")
                k = r["field"]
                count[k] += 1
                errors[k] += r["decision"] != "correct"
        write_json_atomic(
            folder / "error_rates.json", {k: errors[k] / n for k, n in count.items()}
        )


def reverify():
    """Update verification flags without changing candidate wording or review sheets."""
    from .core import lines

    for path in sorted((O / "candidates").glob("*.jsonl")):
        batch = rows(path)
        if not batch or path.stem == "contrasts":
            continue
        manifest = path.with_suffix(".manifest.json")
        meta = read(manifest)
        for x in batch:
            x["quote_verified"] = verify(x)
        meta.update(
            count=len(batch), failed=sum(not x["quote_verified"] for x in batch)
        )
        lines(path, batch)
        write_json_atomic(manifest, meta)
        print(path.stem, len(batch), meta["failed"])
