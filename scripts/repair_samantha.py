"""Recover the returned operator sheet from the original CSV, without editing reviewer text."""

import csv
import json
from pathlib import Path
from ci_audit.human_review import PAIR, OP

folder = Path("review/v0.1")
returned = folder / "returned/B"
source = returned / "operator_review.csv"
k = json.loads(Path("internal/review_key.json").read_text())
raw = source.read_text(encoding="utf-8-sig").splitlines()
time, header, *data = list(csv.reader(raw))
assert header == OP
records = []
diff = [
    "|Row|Input cells|Answer|Quote from|Setting from|Fits from|Exception from|Notes from|Exact quote in passage|",
    "|---|---|---|---|---|---|---|---|---|",
]
for r in data:
    if not r[0].startswith("R"):
        continue
    ref = r[0]
    assert r[:4] == k["forms"]["B/operator_review.csv"][ref]
    mapping = ["G", "H", "F", "I", "J"]
    width = str(len(r))
    if ref == "R03":
        r = r[:7] + [",".join(r[7:9]), r[9], ",".join(r[10:])]
        mapping = ["G", "H+I", "F", "J", "K+L"]
    if ref == "R08":
        # A CSV reader consumes literal quotes around manager in the malformed continuation.
        continuation = next(
            line for line in raw if line.startswith("When comparing the recipient")
        )
        quote, setting, exception, notes = continuation.rsplit(",", 3)
        r = r[:6] + [r[6] + "\n" + quote, setting, exception, notes]
        mapping = ["G + line 2 A:D", "line 2 E", "F", "line 2 F", "line 2 G"]
        width = "7 + 7"
    if ref in ("R09", "R10"):
        r = r[:6] + [",".join(r[6:9])] + r[9:]
        mapping = ["G:I", "J", "F", "K", "L"]
    assert len(r) == 10 and r[5] == "yes"
    records.append(r[:5] + [r[6], r[7], r[5], r[8], r[9]])
    diff.append(
        "|"
        + "|".join([ref, width, r[4], *mapping, "yes" if r[6] in r[2] else "no"])
        + "|"
    )
assert len(records) == 16
out = returned / "operator_review.repaired.csv"
with out.open("w", encoding="utf-8-sig", newline="") as f:
    csv.writer(f).writerows([time, header, *records])
assert list(csv.reader(out.open(encoding="utf-8-sig", newline=""), strict=True)) == [
    time,
    header,
    *records,
]
forms = k["forms"]
leon = [
    v
    for file, g in forms.items()
    if file.startswith("A/pair_")
    for i, v in g.items()
    if k["pairs"][i]["assignment"] == ["A"] and k["pairs"][i]["split"] != "calibration"
]
assert len(leon) == len(set(v[0] for v in leon)) == 136
with (folder / "A_only_for_leon.csv").open("w", encoding="utf-8-sig", newline="") as f:
    csv.writer(f).writerows(
        [["Time log in minutes", ""], PAIR, *[v + [""] * 6 for v in leon]]
    )
report = "\n".join(diff)
Path("internal/operator_repair_diff.md").write_text(
    report
    + "\n\nColumns A through E are unchanged. R08 retains the literal Copy and line break.\n"
)
print(report)

# Compare actual text as well as the column map. Escape source text before rendering.
from html import escape

html = [
    """<!doctype html><meta charset="utf-8"><title>Operator return comparison</title>
<style>body{font:16px/1.45 system-ui;margin:3rem auto;max-width:1100px;padding:1rem;color:#163146}
th,td{border:1px solid #afc5d1;padding:.55rem;vertical-align:top;white-space:pre-wrap}th{background:#e9f4fa}
table{border-collapse:collapse;width:100%}td:first-child{width:20%}td:nth-child(2){width:37%}
.changed{background:#fff5ce}summary{cursor:pointer;padding:.7em 0}section{break-inside:avoid}</style>
<h1>Operator return comparison</h1><p>Source columns A through E are unchanged. Yellow cells moved or were rejoined.
The middle column shows what a CSV reader originally placed under each header. Expand a row to see its raw response, including any overflow.</p>"""
]
for row in records:
    ref = row[0]
    original = next(r for r in data if r[0] == ref)
    line = next(l for l in raw if l.startswith(ref + ","))
    tail = line.rsplit("," + row[4] + ",yes,", 1)[1]
    raw_answer = row[4] + ",yes," + tail
    if ref == "R08":
        raw_answer += "\n" + continuation
    html.append(
        f'<section><h2>{ref}</h2><details><summary>Original response</summary><p style="white-space:pre-wrap">{escape(raw_answer)}</p></details><table><tr><th>Field</th><th>Before</th><th>Repaired</th></tr>'
    )
    for j in range(4, 10):
        before = original[j] if j < len(original) else ""
        css = "changed" if before != row[j] else ""
        html.append(
            f'<tr><td>{header[j]}</td><td>{escape(before)}</td><td class="{css}">{escape(row[j])}</td></tr>'
        )
    html.append("</table></section>")
Path("internal/operator_repair_diff.html").write_text("\n".join(html))
