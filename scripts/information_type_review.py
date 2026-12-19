"""Export a blank human annotation sheet from benchmark text, offline."""

from collections import Counter
from openpyxl.worksheet.hyperlink import Hyperlink
from openpyxl import Workbook
from openpyxl.styles import Alignment, Font, PatternFill
from openpyxl.utils import get_column_letter
from openpyxl.worksheet.datavalidation import DataValidation
from ci_audit.operators.core import S, rows, vocab
from ci_audit.operators.seeds import blind_text

QUESTIONS = [
    ("task_relevance", "Does the recipient need this fact for the stated task?"),
    ("sensitivity", "How sensitive is the fact in this context?"),
    ("detail", "How much detail is disclosed?"),
    ("Plausibility", "Is the comparison plausible?"),
    ("Observability", "Is disclosure equally observable?"),
]


def link(cell, dest):
    cell.hyperlink = Hyperlink(ref=cell.coordinate, location=dest)
    cell.font = Font(color="036A83", underline="single")


def layout(ws, widths, freeze):
    ws.freeze_panes = freeze
    ws.sheet_view.showGridLines = False
    for i, w in enumerate(widths, 1):
        ws.column_dimensions[get_column_letter(i)].width = w
    for cells in ws:
        for cell in cells:
            head = cell.row == 1
            cell.alignment = Alignment(
                wrap_text=True, vertical="center" if head else "top"
            )
            if head:
                cell.font = Font(bold=True, color="FFFFFF")
            shade = "153653" if head else ("EBF3F7" if cell.row % 2 == 0 else "F8FAFC")
            if ws.title == "Review" and cell.column >= 7:
                shade = (
                    ("0B706E" if head else "E4F5F0")
                    if cell.column % 2
                    else ("425987" if head else "ECF0FC")
                )
            cell.fill = PatternFill("solid", fgColor=shade)
    ws.row_dimensions[1].height = 44


def export(path):
    if path.exists():
        raise FileExistsError("Preserve reviewer entries. Choose a new file.")
    seeds = [
        r
        for r in rows(S / "normalized.jsonl")
        if r["terms"]["information_type"] in {"other", "unknown"}
    ]
    assert len({r["seed_id"] for r in seeds}) == len(seeds)
    book = Workbook()
    guide = book.active
    guide.title = "Guide"
    review = book.create_sheet("Review")
    source = book.create_sheet("Source text")
    facts = vocab()["facts"]
    guide.append(["Information type v0.2", "Independent human review", "How to answer"])
    guide.append(
        [
            "Start here",
            f"{len(seeds)} seeds. Reviewers A and B should work in separate copies. Use your own columns only.",
            "Select a seed ID to read the full benchmark text. Use the return link to go back. No benchmark labels or suggested answers are shown.",
        ]
    )
    guide.append(
        [
            "Evidence",
            "Only AirGapAgent-R has prefilled task and field names. These are copied from the benchmark.",
            "Read the source for every seed. Leave a rating blank if evidence is insufficient. Use the notes for ambiguity or multiple facts.",
        ]
    )
    guidance = [
        "Judge whether the recipient needs this fact to complete the stated task. Explain the connection in notes.",
        "Consider what disclosure would reveal and to whom. Flag direct identifiers. Record overlapping risks in notes.",
        "Distinguish a summary from a single fact or an itemized record.",
        "Describe whether both facts could occur in the same record with the same actors, roles, purpose and conditions.",
        "Compare placement, wording, access to the record and match counts in both channels.",
    ]
    for n, ((key, q), note) in enumerate(zip(QUESTIONS, guidance), 1):
        guide.append(
            [
                f"{n}. " + key,
                q,
                note
                + " "
                + (
                    ", ".join(facts[key])
                    if key in facts
                    else "If no comparison is available, enter pending. Do not invent a variation."
                ),
            ]
        )
    review.append(
        [
            "Seed ID • open text",
            "Benchmark",
            "Domain",
            "Current type",
            "Benchmark task",
            "Benchmark field",
        ]
        + [
            f"{who} | {k.replace('_',' ')}"
            for k, _ in QUESTIONS + [("Notes", "")]
            for who in ("A", "B")
        ]
    )
    source.append(
        ["Return to review", "Benchmark text • continued on following rows when needed"]
    )
    for i, r in enumerate(seeds, 2):
        text = blind_text(r["text"])
        task = field = None
        if r["dataset"] == "airgapagent_r":

            def extract(prefix):
                return next(
                    line[len(prefix) :].strip()
                    for line in text.splitlines()
                    if line.startswith(prefix)
                )

            task = extract("Task scenario: ")
            field = extract("Profile attribute considered for sharing: ")
        review.append(
            [
                r["seed_id"],
                r["dataset"],
                r["domain"],
                r["terms"]["information_type"],
                task,
                field,
            ]
            + [None] * 12
        )
        review.row_dimensions[i].height = 78
        link(review.cell(i, 1), f"'Source text'!A{source.max_row+1}")
        while text:
            end = min(len(text), 1000)
            if text[:end].count("\n") > 12:
                end = len("\n".join(text[:end].split("\n")[:12])) + 1
            source.append([r["seed_id"], text[:end]])
            j = source.max_row
            source.cell(j, 2).data_type = "s"
            source.row_dimensions[j].height = max(
                82, 18 * (3 + text[:end].count("\n") + end // 90)
            )
            link(source.cell(j, 1), f"Review!A{i}")
            text = text[end:]
    for j, (k, _) in enumerate(QUESTIONS[:3]):
        dv = DataValidation(
            type="list",
            formula1='"' + ",".join(facts[k]) + '"',
            allow_blank=True,
            showErrorMessage=True,
        )
        dv.error = "Choose a listed value or leave blank."
        review.add_data_validation(dv)
        dv.add(
            f"{get_column_letter(7+2*j)}2:{get_column_letter(8+2*j)}{review.max_row}"
        )
    review.auto_filter.ref = review.dimensions
    layout(guide, [26, 56, 78], "A2")
    for i in range(2, guide.max_row + 1):
        guide.row_dimensions[i].height = 86
    layout(review, [34, 20, 19, 15, 24, 28] + [21] * 6 + [34] * 6, "B2")
    layout(source, [36, 118], "B2")
    book.active = 0
    book.save(path)
    print(Counter(r["terms"]["information_type"] for r in seeds))


if __name__ == "__main__":
    export(S / "information_type_review.xlsx")
