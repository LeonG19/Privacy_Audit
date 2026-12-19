"""Create isolated drafts from benchmark text only. Never import them into planning."""

from concurrent.futures import ThreadPoolExecutor
from threading import Event
from openpyxl import load_workbook
from openpyxl.styles import PatternFill, Font, Alignment
from dotenv import load_dotenv
from ci_audit.operators.pilot import ask
from ci_audit.operators.core import S, vocab, rows
from ci_audit.operators.seeds import blind_text


def main():
    load_dotenv(".env",override=True)
    path = S / "information_type_review.xlsx"
    w = load_workbook(path)
    s = w["Review"]
    assert s.max_column == 18 and s.max_row == 154
    seeds = {r["seed_id"]: blind_text(r["text"]) for r in rows(S / "normalized.jsonl")}
    fields = {
        **vocab()["facts"],
        "plausibility": str,
        "observability": str,
        "notes": str,
    }
    for k in ("sensitivity", "detail"):
        fields[k] = fields[k] + ["uncertain"]
    q = "Draft ratings using only the seed text. Does the recipient need this fact for the stated task? How sensitive is it? How much detail is disclosed? Is the comparison plausible? Is disclosure equally observable? Use pending for the last two when comparison evidence is unavailable. Briefly explain in notes."
    jobs = []
    for i in range(2, 155):
        assert all(s.cell(i, j).value is None for j in range(7, 19))
        jobs.append(
            (
                "draft/" + str(i),
                "gpt-4.1",
                q,
                fields,
                dict(text=seeds[s.cell(i, 1).value]),
            )
        )
    stop = Event()
    with ThreadPoolExecutor(max_workers=5) as pool:
        output = list(pool.map(lambda job: ask(job, stop), jobs))
    for j, key in enumerate(fields, 19):
        h = s.cell(1, j, "llm_draft | " + key)
        h.font = Font(bold=True, color="FFFFFF")
        h.fill = PatternFill("solid", fgColor="864F11")
        h.alignment = Alignment(wrap_text=True)
        s.column_dimensions[h.column_letter].width = 48 if j == 24 else 24
        for i, r in enumerate(output, 2):
            c = s.cell(i, j, r.get(key, "unavailable"))
            c.data_type = "s"
            c.alignment = Alignment(wrap_text=True, vertical="top")
            c.fill = PatternFill("solid", fgColor="FFF3DD")
    s.auto_filter.ref = s.dimensions
    w["Guide"].append(
        [
            "llm_draft",
            "GPT-4.1 suggestions in S through X. Hide these columns during independent human review.",
            "Draft only. Excluded from the pilot.",
        ]
    )
    w["Guide"][
        "C3"
    ] = "Read the source before rating. Record ambiguity or multiple facts in the notes."
    w["Guide"][
        "C2"
    ] = "Select a seed ID to read its benchmark text. Reviewer columns are blank."
    for c in w["Guide"][w["Guide"].max_row]:
        c.alignment = Alignment(wrap_text=True)
    w["Guide"].row_dimensions[w["Guide"].max_row].height = 70
    tmp = path.with_suffix(".draft.xlsx")
    w.save(tmp)
    check = load_workbook(tmp)["Review"]
    assert all(
        check.cell(i, j).value is None for i in range(2, 155) for j in range(7, 19)
    )
    tmp.replace(path)
    print("Drafts", sum(bool(r) for r in output))


if __name__ == "__main__":
    main()
