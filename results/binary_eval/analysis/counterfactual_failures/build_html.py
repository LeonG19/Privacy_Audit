"""Renders report.md as a single self-contained HTML page (index.html in this folder) with two small charts. No model calls.

Run after build_report.py:  python results/binary_eval/analysis/counterfactual_failures/build_html.py
"""
import csv, html, json, re
from collections import defaultdict
from pathlib import Path

import markdown

OUT = Path(__file__).parent
md = (OUT / "report.md").read_text(encoding="utf-8")
stats = json.load(open(OUT / "stats.json"))
outc = list(csv.DictReader(open(OUT / "pair_outcomes.csv", encoding="utf-8")))

body_md = md.split("\n", 1)[1]  # the H1 becomes the page header
body = markdown.markdown(body_md, extensions=["tables", "fenced_code", "sane_lists", "toc"], extension_configs={"toc": {"permalink": False}})
body = re.sub(r"<table>", '<div class="scroll"><table>', body)
body = body.replace("</table>", "</table></div>")

# ---------------------------------------------------------------- chart 1: outcome per run
CELLS = [("both_right", "Both right", "var(--ok)"), ("orig_right_var_wrong", "Original right, variation wrong (failure)", "var(--bad)"),
         ("orig_wrong_var_right", "Original wrong, variation right", "var(--warn)"), ("both_wrong", "Both wrong", "var(--mute)")]
rows = []
for key, v in stats["per_run"].items():
    model, order = key.split("|")
    segs = "".join(f'<span class="seg" style="flex:{v["cells"].get(c, 0)};background:{col}" title="{lab}: {v["cells"].get(c, 0)}">{v["cells"].get(c, 0) or ""}</span>' for c, lab, col in CELLS)
    rows.append(f'<div class="brow"><div class="blabel">{html.escape(model)}<small>{order}</small></div><div class="bar">{segs}</div></div>')
legend = "".join(f'<span class="key"><i style="background:{col}"></i>{lab}</span>' for _, lab, col in CELLS)
chart1 = f'<div class="chart" role="img" aria-label="For each of eight runs, how many of the 45 pairs fall in each of four outcome cells"><div class="legend">{legend}</div>{"".join(rows)}<p class="cap">Each bar is the 45 labeled pairs of one run. Counts are inside the segments.</p></div>'

# ---------------------------------------------------------------- chart 2: pairs ranked by failures
by_pair = defaultdict(list)
for r in outc:
    by_pair[r["variant_id"]].append(r)
rank = []
for vid, rs in by_pair.items():
    f = sum(r["outcome"] == "orig_right_var_wrong" for r in rs); o = sum(r["original_correct"] == "True" for r in rs)
    if f:
        rank.append((f, o, vid, rs[0]))
rank.sort(key=lambda t: (-t[0], -t[1], t[2]))
short = lambda v: v.replace("::information_type::0", "").replace("::transmission_principle::0", "").replace("::subject::0", "")
rr = []
for f, o, vid, r0 in rank:
    flag = ' <span class="flag">not verified</span>' if r0["verification_passed"] != "True" else ""
    rr.append(f'<div class="brow"><div class="blabel wide"><code>{html.escape(short(vid))}</code><small>{r0["changed_parameter"]}, {r0["relation"]}{flag}</small></div>'
              f'<div class="rbar"><span class="in"><span class="track" style="width:{o / 8 * 100:.1f}%"></span><span class="fill" style="width:{f / 8 * 100:.1f}%"></span></span><b>{f}</b></div></div>')
chart2 = ('<div class="chart" role="img" aria-label="The twelve pairs that fail at least once, with the number of runs that failed each"><div class="legend">'
          '<span class="key"><i style="background:var(--bad)"></i>Runs that failed the pair</span><span class="key"><i style="background:var(--track)"></i>Runs where the original was right (the only runs that could fail it)</span></div>'
          f'{"".join(rr)}<p class="cap">Scale: 8 runs. The darker bar is the failures, the lighter bar the runs that had a chance to fail.</p></div>')


grp = list(csv.DictReader(open(OUT / "group_outcomes.csv", encoding="utf-8")))
big = [g for g in grp if int(g["n_variations"]) >= 2]
GC = [("orig_right_no_variation_wrong", "Original right, all variations right", "var(--ok)"), ("orig_right_one_variation_wrong", "Original right, 1 variation wrong", "var(--warn)"),
      ("orig_right_two_or_more_variations_wrong", "Original right, 2+ variations wrong", "var(--bad)"), ("orig_wrong_no_variation_wrong", "Original wrong, all variations right", "var(--info)"),
      ("orig_wrong_one_variation_wrong", "Original wrong, 1 variation wrong", "var(--mute)"), ("orig_wrong_two_or_more_variations_wrong", "Original wrong, 2+ variations wrong", "var(--bad2)")]
rows3 = []
order_keys = list(stats["per_run"].keys())
for key in order_keys:
    model, order = key.split("|")
    cs = defaultdict(int)
    for g in big:
        if g["model"] == model and g["option_order"] == order: cs[g["group_outcome"]] += 1
    segs = "".join(f'<span class="seg" style="flex:{cs[c]};background:{col}" title="{lab}: {cs[c]}">{cs[c] or ""}</span>' for c, lab, col in GC)
    rows3.append(f'<div class="brow"><div class="blabel">{html.escape(model)}<small>{order}</small></div><div class="bar">{segs}</div></div>')
legend3 = "".join(f'<span class="key"><i style="background:{col}"></i>{lab}</span>' for _, lab, col in GC)
chart3 = (f'<div class="chart" role="img" aria-label="For each of eight runs, how the 11 groups with two or more variations split by whether the original was right and how many variations were wrong"><div class="legend">{legend3}</div>'
          f'{"".join(rows3)}<p class="cap">Each bar is the 11 labeled originals that have two or more variations. Counts are inside the segments.</p></div>')


def after_heading(html_text, needle, insert):
    m = re.search(r"<h3[^>]*>[^<]*" + re.escape(needle) + r"[^<]*</h3>", html_text)
    return html_text[:m.end()] + insert + html_text[m.end():] if m else html_text


def wrap_details(m):
    state, label, pre = m.group(1), m.group(2), m.group(3)
    return f'<details class="full"{" open" if state == "open" else ""}><summary>{label}</summary>{pre}</details>'


body = re.sub(r"<!--details:(open|closed):(.*?)-->\s*(<pre>.*?</pre>)", wrap_details, body, flags=re.S)
body = after_heading(body, "Table 1", chart1)
body = after_heading(body, "Table 2", chart2)
body = after_heading(body, "Table 4", chart3)

page = f"""<!DOCTYPE html>
<html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1">
<title>Counterfactual failures</title>
<meta name="claude:search" content="A research report on which original and counterfactual privacy scenarios four language models judged wrongly. It checks that every flow was prompted separately, lists the 31 failing pairs across eight runs and the groups where several variations are wrong, with texts and tables, and flags possible data problems. Laid out as a long article with tables and two bar charts.">
<link rel="preconnect" href="https://fonts.googleapis.com"><link rel="preconnect" href="https://fonts.gstatic.com" crossorigin>
<link href="https://fonts.googleapis.com/css2?family=Newsreader:opsz,wght@6..72,400;6..72,600&family=Public+Sans:wght@400;500;600&family=JetBrains+Mono:wght@400&display=swap" rel="stylesheet">
<style>
/* layout: one reading column, wide tables scroll inside their own box */
:root {{ --bg:#f7f8f7; --fg:#1c2321; --mute:#9aa5a1; --soft:#5b6763; --line:#d9dfdc; --panel:#ffffff; --code:#eef2f0; --accent:#1f6f6b;
  --ok:#3d9a7a; --info:#4a82b8; --bad2:#8c2f23; --bad:#cf4a38; --warn:#d9a13a; --track:#d3dbd8; --font-body:"Public Sans",system-ui,sans-serif; --font-head:"Newsreader",Georgia,serif; --font-mono:"JetBrains Mono",ui-monospace,monospace; }}
@media (prefers-color-scheme: dark) {{ :root:not([data-theme="light"]) {{ --bg:#141a19; --fg:#e6ecea; --mute:#6b7a76; --soft:#a3b0ac; --line:#2c3735; --panel:#1b2322; --code:#212b29; --accent:#6cc4bd;
  --ok:#52b894; --info:#7aa7d6; --bad2:#b8503f; --bad:#e8705e; --warn:#e6b455; --track:#2f3b38; color-scheme: dark; }} }}
:root[data-theme="dark"] {{ --bg:#141a19; --fg:#e6ecea; --mute:#6b7a76; --soft:#a3b0ac; --line:#2c3735; --panel:#1b2322; --code:#212b29; --accent:#6cc4bd; --ok:#52b894; --info:#7aa7d6; --bad2:#b8503f; --bad:#e8705e; --warn:#e6b455; --track:#2f3b38; color-scheme: dark; }}
* {{ box-sizing: border-box; }}
body {{ margin: 0; background: var(--bg); color: var(--fg); font: 16px/1.6 var(--font-body); }}
.wrap {{ max-width: 920px; margin: 0 auto; padding: 2.5rem 16px 5rem; }}
header .eyebrow {{ font-size: .78rem; letter-spacing: .09em; text-transform: uppercase; color: var(--soft); margin: 0; }}
h1 {{ font-family: var(--font-head); font-weight: 600; font-size: clamp(1.9rem, 5vw, 2.7rem); line-height: 1.1; margin: .3rem 0 1rem; text-wrap: balance; }}
h2 {{ font-family: var(--font-head); font-weight: 600; font-size: 1.65rem; line-height: 1.2; margin: 3rem 0 .5rem; padding-top: 1.2rem; border-top: 1px solid var(--line); text-wrap: balance; }}
h3 {{ font-size: 1.12rem; margin: 2.2rem 0 .4rem; text-wrap: balance; }}
h4 {{ font-size: 1rem; margin: 2.2rem 0 .3rem; padding: .5rem .75rem; background: var(--code); border-left: 3px solid var(--accent); border-radius: 0 6px 6px 0; overflow-wrap: anywhere; }}
p, li {{ max-width: 72ch; }}
li {{ margin: .35rem 0; }}
nav.toc {{ display: flex; flex-wrap: wrap; gap: .4rem 1.1rem; margin: 1rem 0 0; font-size: .9rem; }}
nav.toc a {{ color: var(--accent); text-decoration: none; border-bottom: 1px solid transparent; }} nav.toc a:hover, nav.toc a:focus-visible {{ border-bottom-color: var(--accent); }}
code {{ font-family: var(--font-mono); font-size: .84em; background: var(--code); padding: .08em .3em; border-radius: 4px; overflow-wrap: anywhere; }}
pre {{ background: var(--panel); border: 1px solid var(--line); border-radius: 8px; padding: .8rem 1rem; overflow-x: auto; max-width: 100%; line-height: 1.45; }}
pre code {{ background: none; padding: 0; font-size: .82rem; white-space: pre-wrap; overflow-wrap: anywhere; }}
.scroll {{ overflow-x: auto; max-width: 100%; border: 1px solid var(--line); border-radius: 8px; background: var(--panel); margin: .8rem 0 1.2rem; }}
table {{ border-collapse: collapse; width: 100%; font-size: .84rem; font-variant-numeric: tabular-nums; }}
th, td {{ padding: .45rem .65rem; border-bottom: 1px solid var(--line); vertical-align: top; }}
thead th {{ font-weight: 600; color: var(--soft); text-align: inherit; white-space: normal; }}
tbody tr:last-child td {{ border-bottom: 0; }}
td code {{ font-size: .8em; }}
strong {{ font-weight: 600; }}
a {{ color: var(--accent); }}
.chart {{ margin: 1rem 0 1.4rem; }}
.legend {{ display: flex; flex-wrap: wrap; gap: .3rem 1.1rem; font-size: .8rem; color: var(--soft); margin-bottom: .6rem; }}
.key {{ display: inline-flex; align-items: center; gap: .4rem; }} .key i {{ width: 11px; height: 11px; border-radius: 2px; display: inline-block; }}
.brow {{ display: flex; align-items: center; gap: .8rem; margin: .28rem 0; }}
.blabel {{ flex: 0 0 11.5rem; font-size: .84rem; line-height: 1.25; min-width: 0; }} .blabel small {{ display: block; color: var(--soft); font-size: .76rem; }}
.blabel.wide {{ flex-basis: 22rem; }} .blabel code {{ font-size: .76rem; }}
.bar {{ flex: 1; min-width: 0; display: flex; height: 22px; border-radius: 4px; overflow: hidden; background: var(--track); }}
.seg {{ display: flex; align-items: center; justify-content: center; font-size: .74rem; font-weight: 600; color: #fff; min-width: 0; font-variant-numeric: tabular-nums; }}
.rbar {{ flex: 1; min-width: 0; position: relative; height: 22px; }}
.rbar .in {{ position: absolute; left: 0; right: 1.7rem; top: 0; bottom: 0; }}
.rbar .track {{ position: absolute; left: 0; top: 7px; height: 8px; background: var(--track); border-radius: 4px; }}
.rbar .fill {{ position: absolute; left: 0; top: 4px; height: 14px; background: var(--bad); border-radius: 3px; }}
.rbar b {{ position: absolute; right: 0; top: 0; font-size: .8rem; font-variant-numeric: tabular-nums; }}
details.full {{ margin: .4rem 0 1rem; }}
details.full summary {{ cursor: pointer; font-size: .85rem; color: var(--accent); padding: .25rem 0; }}
details.full pre {{ max-height: 28rem; overflow: auto; margin-top: .3rem; }}
.flag {{ color: var(--warn); font-weight: 600; margin-left: .35rem; }}
.cap {{ font-size: .78rem; color: var(--soft); margin: .5rem 0 0; }}
@media (max-width: 640px) {{ .brow {{ flex-direction: column; align-items: stretch; gap: .15rem; margin: .6rem 0; }} .blabel, .blabel.wide {{ flex-basis: auto; }} .bar, .rbar {{ flex: none; width: 100%; }} .wrap {{ padding-top: 1.6rem; }} }}
@media (prefers-reduced-motion: no-preference) {{ nav.toc a {{ transition: border-color .15s; }} }}
</style></head>
<body><div class="wrap">
<header>
<p class="eyebrow">Binary appropriateness evaluation · campaign 20261201T081452Z</p>
<h1>Where models got the original right but the counterfactual wrong</h1>
<nav class="toc" aria-label="Sections"><a href="#part-1-how-the-labels-were-obtained">Part 1: how the labels were obtained</a><a href="#table-1-the-2x2-outcome-for-each-run">Outcomes per run</a>
<a href="#table-2-pairs-ranked-by-how-many-of-the-8-runs-failed-them">Pairs ranked</a><a href="#pairs-that-fail-in-3-or-more-runs-5">Pairs failing in 3+ runs</a><a href="#option-order-failures-that-appear-in-only-one-order">Option order</a><a href="#part-3-originals-with-more-than-one-variation">Part 3: more than one variation</a><a href="#part-4-case-file-the-original-flow-and-then-the-variation-that-was-wrong">Part 4: case file</a><a href="#data-caveats">Caveats</a><a href="#possible-data-problems">Possible data problems</a></nav>
</header>
{body}
</div></body></html>
"""
(OUT / "index.html").write_text(page, encoding="utf-8")
print("index.html", len(page), "bytes; anchors:", [a for a in re.findall(r'href="#([^"]+)"', page)][:7], "| ids present:", all(f'id="{a}"' in page for a in re.findall(r'href="#([^"]+)"', page)))
