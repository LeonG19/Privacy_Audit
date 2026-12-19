"""Compact, human-only review of the requested operator families."""

from collections import Counter
from pathlib import Path
import re, textwrap
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.worksheet.datavalidation import DataValidation
from openpyxl.utils import get_column_letter
from .core import (
    O,
    source_text,
    sources,
    lines,
    write_json_atomic,
    sha256_file,
    digest,
    match,
)
from .review import candidates, validate, verify
from .theory import FAMILIES

ROOT = O / "review"
FILE = ROOT / "core_tonight.xlsx"
CHECKS = [
    "Does the passage say this change makes sharing more or less acceptable, or only mention the topic?",
    "Is the direction right?",
    "Is the scope no wider than the source?",
    "Are the known exceptions recorded?",
]


def study_rows():
    """Map the requested contrasts to specific reported comparisons. No model calls."""
    out = []

    def add(
        tag, source, page, begin, end, key, a, b, summary, exception, stat, up=False
    ):
        body = source_text(source).split(f"## Page {page}\n")[1].split("## ")[0]
        body = " ".join(body.split())
        begin = " ".join(begin.split())
        end = " ".join(end.split())
        start = body.index(begin)
        quote = " ".join(body[start : body.index(end, start) + len(end)].split())
        op = dict(
            id="core-" + tag,
            parameter=key,
            change={"from": a, "to": b},
            family=tag.split("-")[0],
            direction="more_appropriate" if up else "less_appropriate",
            preconditions={},
            guards={},
            scope_domains=sources()[source]["domains"],
            exceptions=[exception],
            source_id=source,
            location=f"Page {page}",
            quote=quote,
            evidence_type="rating_study",
            statistic=stat,
            rationale=summary,
            status="candidate",
            reviewers=[],
            version=1,
        )
        op["quote_verified"] = verify(op)
        out.append(op)

    cloud = "alhelali2026"
    stat = dict(
        n=1000,
        p=0.001,
        reported="Adjusted p below .001. See sharing recipients in Figure 3 and Appendix B.",
    )
    add(
        "outsider",
        cloud,
        6,
        "When comparing the recipient “co-worker",
        "(𝑝 = 1).",
        "recipient",
        "coworker",
        "stranger",
        "Change a coworker to an unknown person.",
        "Only collaborative cloud sharing in a work setting. Exclude a change of initiator or file type.",
        stat,
    )
    for up in [False, True]:
        a, b = ("stranger", "relative") if up else ("relative", "stranger")
        add(
            "closeness-" + ("nearer" if up else "farther"),
            cloud,
            5,
            "When the baseline is “Relative",
            "(all 𝑝 < .001).",
            "recipient",
            a,
            b,
            (
                "Change an unknown person to a relative, two rungs closer."
                if up
                else "Change a relative to an unknown person, two rungs farther away."
            ),
            "Only family cloud sharing. Check the relative versus unknown person comparison. Exclude gender-linked and age-linked roles.",
            stat,
            up,
        )
    home = "apthorpe2018"
    for tag, start, end, page, key, a, b, summary, exception, percent in [
        (
            "advertising",
            "Additionally, “if the information is used for",
            "null\ntransmission principle.",
            9,
            "purpose",
            "service_to_subject",
            "advertising_marketing",
            "Switch from service for the user to advertising.",
            "Consumer smart-home devices and associated services only. Exclude chatbots. The baseline had no specified condition. Check whether it supports a service baseline.",
            58,
        ),
        (
            "consent",
            "The transmission principle “if its owner has given consent”",
            "regardless of recipient.",
            9,
            "transmission_principle",
            "consent=absent",
            "consent=given",
            "Add the device owner’s consent.",
            "Only smart-home devices where the owner is the subject. Do not equate notification with consent.",
            100,
        ),
        (
            "emergency",
            "For example, information flows that occur",
            "generally unacceptable.",
            14,
            "transmission_principle",
            "emergency=no",
            "emergency=yes",
            "Limit smart-home sharing to emergencies.",
            "Exclude government intelligence agencies. Compare the same device, item and recipient.",
            100,
        ),
    ]:
        add(
            tag,
            home,
            page,
            start,
            end,
            key,
            a,
            b,
            summary,
            exception,
            dict(
                n=1731,
                significant=True,
                reported=f"Figure 4, PDF page 12. {percent}% of comparisons significant versus no condition. This percentage does not measure approval.",
            ),
            tag != "advertising",
        )
    lines(O / "candidates/core_studies.jsonl", out)
    write_json_atomic(
        O / "candidates/core_studies.manifest.json",
        dict(
            mode="TEST ONLY",
            model="gpt-4.1",
            temperature=0,
            llm_used=False,
            count=len(out),
            failed=sum(not o["quote_verified"] for o in out),
        ),
    )
    return out


def groups():
    studies = study_rows()
    ops = candidates()
    groups = []

    def row(kind, ids, title=None):
        batch = [ops[i] for i in ids]
        for x in batch:
            validate(x)
            if not x["quote_verified"] or not verify(x) or x["status"] != "candidate":
                raise ValueError(x["id"])
        groups.append((kind, title or batch[0]["rationale"], batch))

    for id in ["hipaa_164_508-add-consent", "ferpa_99_30-add-consent", "core-consent"]:
        row("Add consent", [id])
    row(
        "Add consent",
        ["tran2025-4cca5a9600"],
        "Add informed consent for use of chatbot conversations.",
    )
    for id in ["hipaa_164_508-remove-consent", "ferpa_99_30-remove-consent"]:
        row("Remove consent", [id])
    row("Advertising", ["core-advertising"])
    row("Unknown recipient", ["core-outsider"])
    for key in ["nearer", "farther"]:
        row("Two-rung change", ["core-closeness-" + key])
    row("HIPAA recipient", ["hipaa_164_506-outside-care"])
    row("FERPA recipient", ["ferpa_99_31-outside-school"])
    row(
        "ADA recipient",
        ["ada_12112-outside-supervision"],
        "Change a supervisor to an uninvolved coworker. Keep the same medical restriction or accommodation. A new diagnosis would change a second parameter.",
    )
    for id in ["hipaa_164_510-emergency", "ferpa_99_31-emergency", "core-emergency"]:
        row("Emergency", [id])
    for k, family in FAMILIES.items():
        ids = sorted(
            x["id"]
            for x in ops.values()
            if x["evidence_type"] == "theory" and x["family"] == family
        )
        row(
            "Hold: " + k.replace("_", " "),
            ids,
            ops[ids[0]]["rationale"].split("inference. ")[-1]
            + f" Covers {len(ids)} instances on the Instances tab.",
        )
    return groups


def clean(value):
    return " ".join(value.split()).replace("—", "-")


def context(x):
    # Keep context inside the cited section. Avoid splitting decimals or abbreviations.
    body = clean(
        source_text(x["source_id"])
        .split("## " + x["location"] + "\n")[1]
        .split("## ")[0]
    )
    quote = clean(x["quote"])
    i = body.index(quote)
    j = i + len(quote)
    bounds = (
        [0]
        + [
            m.end()
            for m in re.finditer(
                r"(?<!U\.S\.C\.)(?<!U\.S\.)(?<!Art\.)(?<!Fig\.)(?<=[.!?])\s+(?=[A-Z(“])",
                body,
            )
        ]
        + [len(body)]
    )
    a = max(k for k, t in enumerate(bounds) if t <= i)
    b = next(k for k, t in enumerate(bounds) if t >= j)
    return body[bounds[max(0, a - 2)] : bounds[min(len(bounds) - 1, b + 2)]].strip()


def table(ws, widths, headers, start):
    for n, (w, title) in enumerate(zip(widths, headers), 1):
        ws.column_dimensions[get_column_letter(n)].width = w
        cell = ws.cell(start, n, title)
        cell.font = Font(name="Calibri", bold=True, color="FFFFFF")
        cell.fill = PatternFill("solid", fgColor="155B62")
        cell.alignment = Alignment(vertical="center", wrap_text=True)
    ws.row_dimensions[start].height = 29
    ws.sheet_view.showGridLines = False
    ws.sheet_view.zoomScale = 80
    ws.freeze_panes = "C" + str(start + 1)
    ws.print_title_rows = f"1:{start}"


def banner(ws, row, value, cols, primary=False):
    ws.merge_cells(start_row=row, end_row=row, start_column=1, end_column=cols)
    c = ws.cell(row, 1, value)
    c.fill = PatternFill("solid", fgColor="123047" if primary else "E5F2F1")
    c.font = Font(
        name="Calibri",
        size=14 if primary else 11,
        bold=primary,
        color="FFFFFF" if primary else "123047",
    )
    c.alignment = Alignment(vertical="center", indent=1, wrap_text=True)
    ws.row_dimensions[row].height = 32 if primary else 23


def put(ws, row, values, widths, editable=()):
    height = 2
    for n, (value, width) in enumerate(zip(values, widths), 1):
        cell = ws.cell(row, n, clean(str(value)))
        cell.font = Font(name="Calibri", size=11, color="123047", bold=n == 1)
        cell.fill = PatternFill(
            "solid",
            fgColor="FFF0CA" if n in editable else ("EFF4F8" if row % 2 else "FFFFFF"),
        )
        cell.alignment = Alignment(wrap_text=True, vertical="top")
        height = max(
            height, len(textwrap.wrap(str(cell.value), width=int(width * 0.88)))
        )
    ws.row_dimensions[row].height = min(408, 16 * height + 14)


def build():
    records = groups()
    wb = Workbook()
    ws = wb.active
    ws.title = "Review"
    ev = wb.create_sheet("Context")
    ins = wb.create_sheet("Instances")
    banner(
        ws, 1, f"TEST ONLY    /    Core operator review    /    {len(records)} decisions", 7, True
    )
    for i, t in enumerate(CHECKS, 2):
        banner(ws, i, str(i - 1) + ". " + t, 7)
    banner(
        ws,
        6,
        "Use the gold cells. Select a row number for the passage. For a hold, one decision covers all listed instances unless you specify exceptions in Edited fields.",
        7,
    )
    widths = [9, 40, 18, 15, 23, 28, 27, 46, 68, 28]
    table(
        ws,
        widths,
        [
            "ID",
            "Proposed change",
            "Direction",
            "Decision",
            "Edited fields",
            "Note",
            "Scope",
            "Exceptions and limits",
            "Exact quote",
            "Source and location",
        ],
        7,
    )
    banner(
        ev,
        1,
        "TEST ONLY    /    Supporting passages    /    Select an ID to return",
        5,
        True,
    )
    banner(
        ev,
        2,
        "Two surrounding sentences on each side where available. Context stops at the section boundary. Quotation marks and dashes use normalized typography.",
        5,
    )
    ew = [9, 28, 112, 47, 40]
    table(
        ev,
        ew,
        [
            "ID",
            "Source link",
            "Passage with context",
            "Evidence and qualifications",
            "Scope",
        ],
        3,
    )
    banner(
        ins,
        1,
        "TEST ONLY    /    Individual mappings covered by each decision",
        6,
        True,
    )
    iw = [9, 29, 35, 36, 49, 47]
    table(
        ins,
        iw,
        [
            "ID",
            "Parameter",
            "From",
            "To or preserving operation",
            "Preconditions",
            "Candidate identifier",
        ],
        2,
    )
    v = DataValidation(
        type="list",
        formula1='"accept,edit,reject"',
        allow_blank=True,
        showErrorMessage=True,
    )
    ws.add_data_validation(v)
    v.add(f"D8:D{7+len(records)}")
    mapping = {}
    for i, (kind, title, ops) in enumerate(records, 1):
        ref = f"R{i:02d}"
        x = ops[0]
        s = sources()[x["source_id"]]
        loc = x["location"]
        source = {
            "apthorpe2018": "Apthorpe 2018",
            "tran2025": "Tran 2025",
            "alhelali2026": "Alhelali 2026",
            "nissenbaum2019": "Nissenbaum 2019, T3",
        }.get(x["source_id"], "")
        cite = (source + " " + loc).strip()
        scope = (
            ", ".join(x["scope_domains"])
            if x["evidence_type"] != "theory"
            else "Listed domains except technology services and chatbots"
        )
        if x["source_id"] == "tran2025":
            scope = "Chatbot conversations only"
        exc = " ".join(x["exceptions"]) or "Keep the same user, content and service."
        if kind == "Emergency":
            exc += " Exclude government intelligence agencies."
        put(
            ws,
            i + 7,
            [
                ref,
                title,
                x["direction"].replace("_", " "),
                "",
                "",
                "",
                scope,
                exc,
                x["quote"],
                cite,
            ],
            widths,
            (4, 5, 6),
        )
        ws.cell(i + 7, 1).hyperlink = f"#'Context'!A{i+3}"
        stat = x["statistic"] or {}
        note = {
            "regulation": "Check every exception before treating this passage as a change in permission.",
            "theory": "Project inference from CI T3. The passage states the premise. Review whether it supports this hold.",
        }.get(
            x["evidence_type"],
            f"Study n = {stat.get('n')}. "
            + stat.get("reported", "Check the reported effect and its scope."),
        )
        put(ev, i + 3, [ref, cite, context(x), note, scope], ew)
        ev.cell(i + 3, 1).hyperlink = f"#'Review'!A{i+7}"
        ev.cell(i + 3, 2).hyperlink = s["url"] + (
            "#page=" + loc.split()[-1] if loc.startswith("Page ") else ""
        )
        for op in ops:
            put(
                ins,
                ins.max_row + 1,
                [
                    ref,
                    op["parameter"].replace("_", " "),
                    op["change"]["from"].replace("_", " "),
                    op["change"]["to"].replace("_", " "),
                    ", ".join(f"{k} = {v}" for k, v in op["preconditions"].items())
                    or "Within the stated scope",
                    op["id"],
                ],
                iw,
            )
        mapping[ref] = dict(
            group=kind, operators=[o["id"] for o in ops], sha256=digest(ops)
        )
    for w, r in [(ws, 7), (ins, 2), (ev, 3)]:
        w.auto_filter.ref = f"A{r}:{get_column_letter(w.max_column)}{w.max_row}"
    with FILE.open("xb") as f:
        wb.save(f)
    counts = Counter(t for t, _, _ in records)
    write_json_atomic(
        ROOT / "core_tonight.manifest.json",
        dict(
            mode="TEST ONLY",
            model="gpt-4.1",
            temperature=0,
            workbook_sha256=sha256_file(FILE),
            groups=counts,
            rows=mapping,
        ),
    )
    print(counts)
