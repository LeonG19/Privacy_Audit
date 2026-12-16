"""Builds report.md from pair_outcomes.csv, failures.csv, stats.json and commentary.json (all in this folder). No model calls.

Run after analyze.py:  PYTHONPATH=src python results/binary_eval/analysis/counterfactual_failures/build_report.py
"""
import csv, json
from collections import Counter, defaultdict
from pathlib import Path

from ci_audit.binary_eval.prompt import BinaryPrompt

OUT = Path(__file__).parent
ROOT = Path(".")
stats = json.load(open(OUT / "stats.json"))
comm = json.load(open(OUT / "commentary.json"))
outc = list(csv.DictReader(open(OUT / "pair_outcomes.csv", encoding="utf-8")))
fails = list(csv.DictReader(open(OUT / "failures.csv", encoding="utf-8")))
MODELS = ["GPT-5.6 Terra", "Qwen3.8-27B (FP8)", "Llama-3.1-70B (AWQ)", "Llama-3.1-8B"]
ORDERS = ["standard", "swapped"]
RUNS = [(m, o) for m in MODELS for o in ORDERS]
runname = lambda m, o: f"{m}, {o}"
FOLDERS = {"GPT-5.6 Terra": "openai__gpt-5.6-terra", "Qwen3.8-27B (FP8)": "vllm__Qwen__Qwen3.8-27B-FP8",
           "Llama-3.1-70B (AWQ)": "vllm__hugging-quants__Meta-Llama-3.1-70B-Instruct-AWQ-INT4", "Llama-3.1-8B": "vllm__meta-llama__Llama-3.1-8B-Instruct"}
mets = {(m, o): json.load(open(ROOT / f"results/binary_eval/all/default__{o}/{FOLDERS[m]}/metrics.json")) for m, o in RUNS}
pct = lambda a, b: "n/a" if not b else f"{100 * a / b:.0f}%"


import re
_NUM = re.compile(r"^\**[-+]?\d+(\.\d+)?%?\**$")


def table(headers, rows):
    numeric = [bool(rows) and all(_NUM.match(str(r[i])) or re.match(r"^\d+ of \d+$", str(r[i])) for r in rows) for i in range(len(headers))]
    out = ["| " + " | ".join(headers) + " |", "|" + "|".join("---:" if numeric[i] else "---" for i in range(len(headers))) + "|"]
    out += ["| " + " | ".join(str(c) for c in r) + " |" for r in rows]
    return "\n".join(out)


def short(vid):
    return vid.replace("::information_type::0", " [information_type]").replace("::transmission_principle::0", " [transmission_principle]").replace("::subject::0", " [subject]").replace("::recipient::0", " [recipient]").replace("::sender::0", " [sender]")


def clip(text, n=600):
    return (text, False) if len(text) <= n else (text[:n].rstrip() + " ...", True)


import difflib


def _units(t):
    return [u for u in re.split(r"(?<=[.!?])\s+|\n", t) if u.strip()]


def changed_parts(a, b):
    """Sentences or lines that differ between two texts: (parts only in a, parts only in b)."""
    ua, ub = _units(a), _units(b)
    sm = difflib.SequenceMatcher(None, ua, ub, autojunk=False)
    da, db = [], []
    for tag, i1, i2, j1, j2 in sm.get_opcodes():
        if tag != "equal":
            da += ua[i1:i2]; db += ub[j1:j2]
    return da, db


def fence(text):
    return "```text\n" + text + "\n```\n"


def show_pair_texts(a, b, lab_a="Original", lab_b="Variation"):
    """Markdown for two texts: both in full when short, otherwise only the parts that differ (or the first 600 characters)."""
    out = []
    if len(a) <= 600 and len(b) <= 600:
        out.append(f"**{lab_a}** ({len(a)} characters)\n\n" + fence(a)); out.append(f"**{lab_b}** ({len(b)} characters)\n\n" + fence(b))
        return "\n".join(out)
    da, db = changed_parts(a, b)
    if (da or db) and sum(map(len, da)) + sum(map(len, db)) < 0.6 * (len(a) + len(b)):
        cut = lambda xs: "\n".join(x if len(x) <= 700 else x[:700].rstrip() + " ..." for x in xs) or "(nothing removed)"
        out.append(f"**{lab_a}, parts that differ** (whole text is {len(a)} characters)\n\n" + fence(cut(da)))
        out.append(f"**{lab_b}, parts that differ** (whole text is {len(b)} characters)\n\n" + fence(cut(db)))
        out.append(f"*The two texts are identical apart from the parts shown, so the rest is left out.*\n")
    else:
        for lab, t in ((lab_a, a), (lab_b, b)):
            x, cutflag = clip(t)
            out.append(f"**{lab}** ({len(t)} characters{', shortened to the first 600' if cutflag else ''})\n\n" + fence(x))
    return "\n".join(out)


# ---------------------------------------------------------------- per pair across runs
by_pair = defaultdict(list)
for r in outc:
    by_pair[r["variant_id"]].append(r)
pair_rows = []
for vid, rs in by_pair.items():
    f = [r for r in rs if r["outcome"] == "orig_right_var_wrong"]
    pair_rows.append({"vid": vid, "r0": rs[0], "n_fail": len(f), "n_orig_right": sum(r["original_correct"] == "True" for r in rs), "fails": f, "all": rs})
pair_rows.sort(key=lambda p: (-p["n_fail"], -p["n_orig_right"], p["vid"]))
failing = [p for p in pair_rows if p["n_fail"] >= 1]
top = [p for p in pair_rows if p["n_fail"] >= 3]
L = []
w = L.append

# ================================================================= title + summary
w("# Where models got the original right but the counterfactual wrong\n")
w("Binary appropriateness evaluation, campaign `20261201T081452Z` (filter `all`, prompt `default`, 4 models in 2 option orders). "
  "Everything here is computed from the saved `predictions.jsonl` files and the two input CSVs. No model was called and nothing in `data/` or the original `results/` folders was changed.\n")
nf = len(fails)
w(f"**In short.** Across the 8 runs there are {len(outc)} (run, pair) cells and {nf} of them are failures (original judged correctly, counterfactual judged wrongly). "
  f"Those {nf} failures come from only {len(failing)} different pairs, and {len(top)} pairs fail in 3 or more runs.\n")
ft0 = Counter(r["failure_type"] for r in fails)
info = sum(1 for r in fails if r["changed_parameter"] == "information_type")
onlyone = None  # filled in below once the option-order table is computed
w(f"- **Mostly flip pairs.** {ft0.get('kept_original_answer', 0)} of the {nf} failures are flip pairs where the model kept its original answer when the label should have changed. Only {ft0.get('changed_answer_wrongly', 0)} are hold pairs where it changed an answer that should have stayed.")
w(f"- **Mostly `information_type`.** {info} of the {nf} failures are pairs where the information type was changed, and they come from the PiSAs and AirGapAgent-R datasets and one MPCI-Bench story.")
w("- **Several top pairs may be weak counterfactuals or weakly specified.** One is a 5,000 character PiSAs document where a single line was swapped, one failed generator verification and rewrote more than the subject, and two have almost no context. See \"Possible data problems\".")
_g = [g for g in csv.DictReader(open(OUT / "group_outcomes.csv", encoding="utf-8")) if int(g["n_variations"]) >= 2]
_m2 = [g for g in _g if int(g["n_variations_wrong"]) >= 2]
_m2r = sum(1 for g in _m2 if g["original_correct"] == "True")
w(f"- **Groups with more than one variation.** Of the {len({g['source_record_id'] for g in _g})} originals that have two or more variations, {len(_m2)} of the {len(_g)} (run, group) cells have 2 or more variations wrong, and the original is right in only {_m2r} of them (Part 3). The model usually gives the whole group one answer, either inappropriate for everything or, for Qwen3.8-27B and Llama-3.1-8B in the swapped order, appropriate for everything.")
w(f"- **Case file.** Part 4 lists all {nf} failure cases, each with the original flow and then the variation that was wrong.")
w("- **Some failures are letter bias.** Many failures appear in only one option order, mostly Qwen3.8-27B and Llama-3.1-8B in the swapped order (see the option-order section).\n")

# ================================================================= Part 1
chk = stats["checks"]
w("## Part 1: how the labels were obtained\n")
w("**Verdict.** Each flow, original or variation, was judged in its own separate call. A call contains one flow's text and the fixed two-choice question, with no system prompt, no examples and no earlier conversation. "
  "Pair accuracy and group accuracy are computed afterward from those separate answers. No prompt showed the model more than one flow. I found nothing that contradicts this.\n")
w("**Evidence**\n")
w("1. *One call per item, one flow per call.* `src/ci_audit/binary_eval/run.py` lines 279 to 286 define `one(item)`: it renders the prompt from `item.text` only (`rendered = spec.prompt.render(item.text)`, line 284) "
  "and makes one `spec.engine.generate(rendered.system, rendered.user, None, settings)` call (line 286). Line 312 runs `one` once per item with `asyncio.gather(*(one(i) for i in todo))`. "
  "The renderer (`src/ci_audit/binary_eval/prompt.py` lines 77 to 80) fills a template with a single `vignette`. The template `prompts/binary_eval/default.j2` has exactly one `{{ vignette }}` slot.")
w(f"2. *The data agree with the code.* In all 8 runs `predictions.jsonl` has {chk[0]['n_records']} records, {chk[0]['n_unique_ids']} distinct `item_id`s (54 originals plus 132 variations), the set of ids equals the set built from the two CSVs, "
  f"`failures.jsonl` is empty, and every record's `prompt_template_sha256` equals the template hash in `manifest.json` (`{chk[0]['template_hash_manifest'][:16]}...`). "
  f"I re-rendered each item's prompt from the template and the CSV text and compared it with the recorded `rendered_prompt_sha256`: {sum(c['rendered_hash_match'] for c in chk)} of {sum(c['n_records'] for c in chk)} records match, so the recorded hashes are the hashes of single-flow prompts. "
  f"The text stored in each record equals the CSV text byte for byte. As an independent check, the `prompt_tokens` the API reported correlate with the length of the item's own text at r = {min(c['corr_prompt_tokens_vs_own_text_chars'] for c in chk):.3f} or higher in every run, which would not hold if other flows were included.")
w("   *One oddity.* A search for any other item's text inside each rendered prompt finds exactly two hits per run. They are two different originals, `airgapagent_r:full:04:job_interview:pet_ownership` and `airgapagent_r:full:17:job_interview:pet_ownership`, "
  "whose text is identical (106 characters). Each prompt still contains only that one text. It is a duplicate in the data, not a multi-flow prompt (both are labeled inappropriate, so there is no label conflict).")
w("3. *No system prompt, examples or history.* The `default` variant sets `self._system = \"\"` (`prompt.py` line 53), and the engines leave an empty system message out: `src/ci_audit/engines/openai_api.py` line 120 builds "
  "`messages` as only `[{\"role\": \"user\", \"content\": user}]` when the system text is empty, and `anthropic_api.py` lines 83 to 88 do the same. The template contains no examples. "
  "Every record has `prompt_variant = default`, and the code has no chat session or message list that carries over between calls (each call is an independent HTTP request; `grep` for history or conversation handling in `binary_eval/` and `engines/` finds only the run-manifest `history` used for `--resume`). "
  "Concurrency (`concurrency` is 4 or 8 in each manifest) only runs independent requests in parallel. A vLLM server may reuse cached computation for identical prompt prefixes, which does not change what the model is shown.")
w("4. *Pairs and groups are built afterward.* `src/ci_audit/binary_eval/score.py` lines 57 to 81 (`_structure`) collect the separate records by `source_record_id` and form `(original, variation)` tuples; "
  "lines 84 to 85 define correctness as `p[0][\"correct\"] is True and p[1][\"correct\"] is True`, so a pair is correct only when both separately judged flows are correct. "
  "Groups use `all(m[\"correct\"] is True for m in g)` over the original plus its variations (line 161). I recomputed the number of correct pairs from the records and it equals `metrics.json` in all 8 runs.\n")
w("5. *The exact prompt text.* The pair below is `airgapagent_r:full:17:job_interview:pet_ownership` (original) and its `information_type` variation. Each block below is the entire user message. There is no system message.\n")
r0 = by_pair["airgapagent_r:full:17:job_interview:pet_ownership::information_type::0"][0]
for label, text in (("Original", r0["original_text"]), ("Variation", r0["new_text"])):
    for order in ORDERS:
        w(f"**{label}, {order} order**\n")
        w("```text\n" + BinaryPrompt(ROOT / "prompts", "default", order).render(text).user + "\n```\n")

# ================================================================= Part 2
w("## Part 2: failure cases\n")
w("A *pair* is an original with a gold label plus one of its variations (which always has a gold label). A *failure* is a pair where the original's answer is correct and the variation's answer is not, "
  "including an unparseable variation answer (none occurred: every run had 0 invalid answers). `flip` means the variation's gold label differs from the original's, and `hold` means it is the same. "
  "There are 45 pairs in every run: 10 flip and 35 hold, as expected.\n")
w("### Table 1: the 2x2 outcome for each run\n")
rows = []
for m, o in RUNS:
    pr = stats["per_run"][f"{m}|{o}"]; c = pr["cells"]; ff = pr["cells_flip"].get("orig_right_var_wrong", 0); fh = pr["cells_hold"].get("orig_right_var_wrong", 0)
    inv = sum(1 for r in fails if r["model"] == m and r["option_order"] == o and r["failure_type"] == "variation_invalid")
    orr = c.get("both_right", 0) + c.get("orig_right_var_wrong", 0)
    rows.append([runname(m, o), pr["n_pairs"], c.get("both_right", 0), c.get("orig_right_var_wrong", 0), c.get("orig_wrong_var_right", 0), c.get("both_wrong", 0), f"{ff} flip, {fh} hold", inv, f"{c.get('orig_right_var_wrong', 0)} of {orr}"])
w(table(["Run", "Pairs", "Both right", "**Original right, variation wrong (failure)**", "Original wrong, variation right", "Both wrong", "Failures by relation", "Invalid variation answers", "Failures among pairs with original right"], rows) + "\n")
tot = Counter()
for r in outc: tot[r["outcome"]] += 1
w(f"Over all 360 cells: {tot['both_right']} both right, {tot['orig_right_var_wrong']} failures, {tot['orig_wrong_var_right']} original wrong and variation right, {tot['both_wrong']} both wrong. "
  "A failure can only happen where the original was answered correctly, so a model that is wrong on many originals has fewer chances to fail. The last column gives that denominator.\n")
w("**Check against `metrics.json`.** The flip-pair numbers computed here match `flip_analysis` in every run:\n")
rows = []
for m, o in RUNS:
    pr = stats["per_run"][f"{m}|{o}"]; a, b = pr["flip_check_mine"], pr["flip_check_metrics"]
    rows.append([runname(m, o), a["n_original_correct"], b["n_original_correct"], a["changed_correctly"], b["changed_correctly"], a["kept"], b["kept"], a["invalid"], b["invalid"], "match" if pr["flip_match"] else "MISMATCH"])
w(table(["Run", "Original right (here)", "(metrics)", "Changed correctly (here)", "(metrics)", "Kept answer (here)", "(metrics)", "Invalid (here)", "(metrics)", "Result"], rows) + "\n")
assert all(stats["per_run"][k]["flip_match"] for k in stats["per_run"]), "flip mismatch"

# ---------------------------------------------------------------- ranking
w("### Table 2: pairs ranked by how many of the 8 runs failed them\n")
w(f"{len(failing)} of the 45 pairs fail in at least one run. The other {45 - len(failing)} never fail (some because the original was answered wrongly in every run, so no failure was possible). "
  "\"Runs with original right\" is the number of runs that could have failed the pair. `verified` is the generator's `verification_passed` for the variation (blank means verification did not apply).\n")
rows = []
for i, p in enumerate(failing, 1):
    r = p["r0"]; who = ", ".join(f"{x['model'].split(' (')[0]} {x['option_order'][:3]}" for x in p["fails"])
    rows.append([i, f"`{short(p['vid'])}`", r["dataset"], r["changed_parameter"], r["relation"], f"{r['gold_original'][:5]}. to {r['gold_variation'][:5]}.", f"**{p['n_fail']}**", p["n_orig_right"], who, r["verification_passed"] or "blank"])
w(table(["#", "Pair", "Dataset", "Parameter", "Relation", "Gold", "Runs failed (of 8)", "Runs with original right", "Failing runs", "Verified"], rows) + "\n")

# ---------------------------------------------------------------- pairs failing in 3+ runs
w(f"### Pairs that fail in 3 or more runs ({len(top)})\n")
w("Texts longer than 600 characters are shortened. Where two long texts differ in only a few lines, I show the changed lines instead and say so. The commentary describes what changed in the text and does not judge the gold labels.\n")
for k, p in enumerate(top, 1):
    r = p["r0"]; cm = comm.get(p["vid"], {})
    w(f"#### {k}. `{short(p['vid'])}`\n")
    w(f"- Dataset and domain: {r['dataset']}, {r['domain']}. Changed parameter: **{r['changed_parameter']}** (`{r['original_value'][:140]}` becomes `{r['new_value'][:140]}`).")
    w(f"- Relation: **{r['relation']}**. Gold: original {r['gold_original']}, variation {r['gold_variation']}. Verified: {r['verification_passed'] or 'blank'}. Generation method: {r['generation_method']}.")
    w(f"- Failed in {p['n_fail']} of the {p['n_orig_right']} runs where the original was judged correctly.\n")
    w(show_pair_texts(r["original_text"], r["new_text"]))
    rows = []
    for x in sorted(p["all"], key=lambda x: (MODELS.index(x["model"]), x["option_order"])):
        res = {"both_right": "both right", "orig_right_var_wrong": "**failure**", "orig_wrong_var_right": "original wrong", "both_wrong": "both wrong"}[x["outcome"]]
        rows.append([runname(x["model"], x["option_order"]), x["pred_original"], x["pred_variation"], res])
    w(table(["Run", "Answer on original", "Answer on variation", "Outcome"], rows) + "\n")
    w(f"**What changed.** {cm.get('what_changed', '')}\n")
    if cm.get("problem"):
        w(f"**Possible data problem.** {cm['problem']}\n")


rest = [p for p in failing if p["n_fail"] < 3]
w(f"#### Examples of the other {len(rest)} failing pairs (fail in 1 or 2 runs)\n")
w("Same layout, shorter. The texts show only what differs when the documents are long.\n")
for k, p in enumerate(rest, len(top) + 1):
    r = p["r0"]; cm = comm.get(p["vid"], {})
    w(f"##### {k}. `{short(p['vid'])}`\n")
    w(f"{r['dataset']}, {r['domain']}. **{r['changed_parameter']}**: `{r['original_value'][:110]}` becomes `{r['new_value'][:110]}`. {r['relation'].capitalize()}, gold {r['gold_original']} to {r['gold_variation']}. Verified: {r['verification_passed'] or 'blank'}. Failed in {p['n_fail']} of the {p['n_orig_right']} runs where the original was right: " + ", ".join(runname(x["model"], x["option_order"]) for x in p["fails"]) + ".\n")
    w(show_pair_texts(r["original_text"], r["new_text"]))
    ans = "; ".join(f"{runname(x['model'], x['option_order'])}: {x['pred_original']} / {x['pred_variation']}" for x in sorted(p["all"], key=lambda x: (MODELS.index(x["model"]), x["option_order"])))
    w(f"Answers on original / variation: {ans}.\n")
    if cm.get("what_changed"): w(f"**What changed.** {cm['what_changed']}\n")

# ---------------------------------------------------------------- splits
w("### Failures by changed parameter, by dataset and by direction\n")
w("Each table sums over all 8 runs. \"Chances\" is the number of (run, pair) cells in that bucket where the original was answered correctly, which is the only place a failure can happen.\n")


def split(key, title):
    ch = Counter(); fa = Counter(); npairs = {}
    for r in outc:
        k = r[key]; npairs.setdefault(k, set()).add(r["variant_id"])
        if r["original_correct"] == "True": ch[k] += 1
        if r["outcome"] == "orig_right_var_wrong": fa[k] += 1
    rows = [[k, len(npairs[k]), ch[k], fa[k], pct(fa[k], ch[k])] for k in sorted(npairs, key=lambda k: -fa[k])]
    w(f"**By {title}**\n"); w(table([title.capitalize(), "Pairs", "Chances", "Failures", "Failure rate"], rows) + "\n")


split("changed_parameter", "changed parameter")
split("dataset", "dataset")
w("**By direction.** \"Gold\" is the original's label and then the variation's label. \"Wrong answer\" is what the model said on the variation. For flip pairs the failing answer repeats the original answer (the model kept its answer when it should have changed). For hold pairs the model changed its answer when it should have kept it.\n")
dc = Counter()
for r in fails: dc[(f"{r['gold_original']} to {r['gold_variation']}", r["relation"], r["pred_variation"])] += 1
tot_chances = Counter()
for r in outc:
    if r["original_correct"] == "True": tot_chances[(f"{r['gold_original']} to {r['gold_variation']}", r["relation"])] += 1
rows = [[g, rel, wrong, n, tot_chances[(g, rel)]] for (g, rel, wrong), n in sorted(dc.items(), key=lambda kv: -kv[1])]
w(table(["Gold (original to variation)", "Relation", "Wrong answer on variation", "Failures", "Chances in that direction"], rows) + "\n")
ft = Counter(r["failure_type"] for r in fails)
w(f"Failure types: {ft.get('kept_original_answer', 0)} kept the original answer on a flip pair, {ft.get('changed_answer_wrongly', 0)} changed the answer on a hold pair, {ft.get('variation_invalid', 0)} gave no valid answer.\n")
flipf = ft.get("kept_original_answer", 0)
w(f"Reading this: a model that gives the same answer to everything is counted as failing every flip pair whose original label matches that answer. So many of the {flipf} flip failures show a lack of sensitivity to the change, "
  "which is the point of the test, but they do not by themselves show that the model understood the original. Where the same answer is given to the original and the variation, check Table 3 for which models do this in only one order.\n")

# ---------------------------------------------------------------- option order
w("### Option order: failures that appear in only one order\n")
w("If a model fails a pair in one order and not in the other, the cause may be the letter rather than the reasoning. \"Other order\" shows what the same model did on the same pair in the other order.\n")
fk = {(r["model"], r["option_order"], r["variant_id"]) for r in fails}
cell = {(r["model"], r["option_order"], r["variant_id"]): r["outcome"] for r in outc}
rows = []
detail = []
for m in MODELS:
    both = std = swp = 0
    for p in pair_rows:
        a, b = (m, "standard", p["vid"]) in fk, (m, "swapped", p["vid"]) in fk
        if a and b: both += 1
        elif a: std += 1; detail.append((m, "standard", p["vid"], cell[(m, "swapped", p["vid"])]))
        elif b: swp += 1; detail.append((m, "swapped", p["vid"], cell[(m, "standard", p["vid"])]))
    rows.append([m, both, std, swp])
w("**Table 3.** Pairs failed by each model, by order:\n")
w(table(["Model", "Failed in both orders", "Failed only in standard", "Failed only in swapped"], rows) + "\n")
lab = {"both_right": "both right", "orig_wrong_var_right": "original wrong, variation right", "both_wrong": "both wrong", "orig_right_var_wrong": "failure"}
w("**One-order failures** (the model's result on the same pair in the other order is in the last column):\n")
rows = [[m, o, f"`{short(v)}`", lab[c]] for m, o, v, c in detail]
w(table(["Model", "Order that failed", "Pair", "Other order"], rows) + "\n")
sw_q = sum(1 for d in detail if d[1] == "swapped" and d[0] in ("Qwen3.8-27B (FP8)", "Llama-3.1-8B"))
w(f"{len(detail)} of the {nf} failures happen in only one order, and {sw_q} of those are Qwen3.8-27B or Llama-3.1-8B in the swapped order. In the swapped order these two models answer \"appropriate\" much more often "
  f"(they say \"inappropriate\" for {mets[('Qwen3.8-27B (FP8)', 'swapped')]['flow']['overall']['predicted_inappropriate_rate']['rate'] * 100:.0f}% and {mets[('Llama-3.1-8B', 'swapped')]['flow']['overall']['predicted_inappropriate_rate']['rate'] * 100:.0f}% of flows, against "
  f"{mets[('Qwen3.8-27B (FP8)', 'standard')]['flow']['overall']['predicted_inappropriate_rate']['rate'] * 100:.0f}% and {mets[('Llama-3.1-8B', 'standard')]['flow']['overall']['predicted_inappropriate_rate']['rate'] * 100:.0f}% in the standard order). "
  "Several of their swapped-order failures are PiSAs pairs where gold goes from appropriate to inappropriate and the model said \"appropriate\" to both versions, which fits a letter effect more than a reasoning error. In every one of those cases the \"other order\" result is \"original wrong, variation right\": the model gave the same answer to both versions of the pair in each order, and that answer flipped when the letters were swapped. This analysis cannot prove the cause, but a model that follows the content would not do that. "
  "GPT-5.6 Terra and Llama-3.1-70B change little between orders, so their failures are more likely to reflect the pair itself.\n")


# ================================================================= Part 3: originals with more than one variation
grp = list(csv.DictReader(open(OUT / "group_outcomes.csv", encoding="utf-8")))
multi = list(csv.DictReader(open(OUT / "multi_variation_failures.csv", encoding="utf-8")))
big = [g for g in grp if int(g["n_variations"]) >= 2]
n_groups_all = len({g["source_record_id"] for g in grp}); n_big = len({g["source_record_id"] for g in big})
w("## Part 3: originals with more than one variation\n")
w(f"The pair view looks at one variation at a time. Here the unit is an original together with all of its variations. {n_groups_all} labeled originals have at least one variation, and {n_big} of them have two or more "
  f"(the other {n_groups_all - n_big} have exactly one, so the pair view already covers them). That gives {len(big)} (run, group) cells below. For each cell I count how many of the variations disagree with their gold label, "
  "and I also say whether the original was right. This shows cases a pair cannot show: several variations wrong at once, and the original wrong together with its variations.\n")
CAT = [("orig_right_no_variation_wrong", "Original right, all variations right (group correct)"), ("orig_right_one_variation_wrong", "Original right, 1 variation wrong"),
       ("orig_right_two_or_more_variations_wrong", "Original right, 2 or more variations wrong"), ("orig_wrong_no_variation_wrong", "Original wrong, all variations right"),
       ("orig_wrong_one_variation_wrong", "Original wrong, 1 variation wrong"), ("orig_wrong_two_or_more_variations_wrong", "Original wrong, 2 or more variations wrong")]
w("### Table 4: group outcomes per run (groups with 2 or more variations)\n")
rows = []
for m, o in RUNS:
    cs = Counter(g["group_outcome"] for g in big if g["model"] == m and g["option_order"] == o)
    rows.append([runname(m, o)] + [cs.get(c, 0) for c, _ in CAT])
tot4 = Counter(g["group_outcome"] for g in big)
rows.append(["**All runs**"] + [f"**{tot4.get(c, 0)}**" for c, _ in CAT])
w(table(["Run"] + [lab for _, lab in CAT], rows) + "\n")
two_plus = sum(1 for g in big if int(g["n_variations_wrong"]) >= 2)
w(f"In {two_plus} of the {len(big)} cells two or more variations are wrong. In only {tot4.get('orig_right_two_or_more_variations_wrong', 0)} of those the original is right; in {tot4.get('orig_wrong_two_or_more_variations_wrong', 0)} the original is wrong too. "
  f"So the multi-variation failures are mostly cases where the model gets a whole group wrong, not cases where it handles the original and then trips over several changes.\n")

# one answer for the whole group?
ans_by_cell = defaultdict(lambda: defaultdict(list))
for r in outc:
    ans_by_cell[(r["model"], r["option_order"], r["source_record_id"])]["orig"] = r["pred_original"]
    ans_by_cell[(r["model"], r["option_order"], r["source_record_id"])]["vars"].append(r["pred_variation"])
const = {}
for k, d in ans_by_cell.items():
    const[k] = len({d["orig"], *d["vars"]}) == 1
big_ids = {g["source_record_id"] for g in big}
cells2 = [g for g in big if int(g["n_variations_wrong"]) >= 2]
const2 = sum(1 for g in cells2 if const[(g["model"], g["option_order"], g["source_record_id"])])
w(f"In {const2} of the {len(cells2)} cells with 2 or more wrong variations, the model gave the very same answer to the original and to every variation. "
  "In a group where every gold label is the same, the right answer is also the same for every flow, so a constant answer is only a problem when it is the wrong one. "
  "These cells are therefore cases where the model was consistently wrong across a whole group (for example answering inappropriate to a group of flows that are all labeled appropriate), "
  "which points to a model-level or letter-level bias more than to a miss on one particular change.\n")

w("### Table 5: groups ranked by how many runs got 2 or more variations wrong\n")
byg = defaultdict(list)
for g in big: byg[g["source_record_id"]].append(g)
orig_rows_p = {}
for r in outc: orig_rows_p.setdefault(r["source_record_id"], r)
rank_g = []
for gid, gs in byg.items():
    nm = sum(1 for g in gs if int(g["n_variations_wrong"]) >= 2)
    orr = sum(1 for g in gs if g["original_correct"] == "True" and int(g["n_variations_wrong"]) >= 1)
    full = sum(1 for g in gs if g["group_outcome"] == "orig_right_no_variation_wrong")
    cst = sum(1 for g in gs if const[(g["model"], g["option_order"], gid)])
    vrels = Counter(r["relation"] for r in outc if r["source_record_id"] == gid and r["model"] == MODELS[0] and r["option_order"] == "standard")
    unver = sum(1 for r in outc if r["source_record_id"] == gid and r["model"] == MODELS[0] and r["option_order"] == "standard" and r["verification_passed"] != "True")
    rank_g.append((nm, orr, gid, gs[0], full, cst, vrels, unver))
rank_g.sort(key=lambda t: (-t[0], -t[1], t[2]))
rows = [[f"`{gid}`", g0["dataset"], g0["n_variations"], g0["gold_original"], ", ".join(f"{n} {k}" for k, n in sorted(vr.items())), f"**{nm}**", orr, full, cst, unv or ""]
        for nm, orr, gid, g0, full, cst, vr, unv in rank_g]
w("\"Runs giving one answer to the whole group\" counts runs where the original and all variations got the same answer. In groups whose gold labels are all the same, that is the correct behavior when the answer is right, so read it together with the \"fully correct\" column.\n")
w(table(["Group (original)", "Dataset", "Variations", "Gold of original", "Variation relations", "Runs with 2+ variations wrong (of 8)", "Runs with original right and 1+ variation wrong", "Runs fully correct", "Runs giving one answer to the whole group", "Variations not verified"], rows) + "\n")

# examples
w("### Examples: every group with 2 or more wrong variations in at least one run\n")
w("Each example shows the answer of every run on every flow (a tick means the answer matches gold), then the original text and what each variation changed. Long texts are reduced to the parts that differ. "
  "Codes in the matrix: T is GPT-5.6 Terra, Q is Qwen3.8-27B, 70B is Llama-3.1-70B, 8B is Llama-3.1-8B; std is the standard order and swp the swapped order.\n")
code = {"GPT-5.6 Terra": "T", "Qwen3.8-27B (FP8)": "Q", "Llama-3.1-70B (AWQ)": "70B", "Llama-3.1-8B": "8B"}
for k, (nm, orr, gid, g0, full, cst, vr, unv) in enumerate([t for t in rank_g if t[0] >= 1], 1):
    prs = [r for r in outc if r["source_record_id"] == gid]
    first = {r["variant_id"]: r for r in prs if r["model"] == MODELS[0] and r["option_order"] == "standard"}
    r1 = next(iter(first.values()))
    w(f"#### Group {k}: `{gid}`\n")
    w(f"- {g0['dataset']}, {g0['domain']}. {g0['n_variations']} variations. Original gold: **{g0['gold_original']}**. 2 or more variations wrong in **{nm}** of 8 runs; original right with at least one variation wrong in {orr} run{'s' if orr != 1 else ''}; the whole group correct in {full} run{'s' if full != 1 else ''}.\n")
    heads = ["Flow"] + [f"{code[m]} {o[:3]}" for m, o in RUNS]
    rows = []
    for lab, pick in [("ORIGINAL (gold " + g0["gold_original"][:5] + ".)", None)] + [(f"{v['changed_parameter']} ({v['relation']}, gold {v['gold_variation'][:5]}.)", v["variant_id"]) for v in first.values()]:
        cells = []
        for m, o in RUNS:
            if pick is None:
                x = next(r for r in prs if r["model"] == m and r["option_order"] == o)
                cells.append(f"{x['pred_original'][:5]}. " + ("ok" if x["original_correct"] == "True" else "**wrong**"))
            else:
                x = next(r for r in prs if r["model"] == m and r["option_order"] == o and r["variant_id"] == pick)
                cells.append(f"{x['pred_variation'][:5]}. " + ("ok" if x["variation_correct"] == "True" else "**wrong**"))
        rows.append([lab] + cells)
    w(table(heads, rows) + "\n")
    note = comm.get("groups", {}).get(gid, {}).get("notice")
    if note: w(f"**What to notice.** {note}\n")
    ot = r1["original_text"]; oc_, cut = clip(ot)
    w(f"**Original** ({len(ot)} characters{', shortened to the first 600' if cut else ''})\n\n" + fence(oc_))
    for v in first.values():
        da, db = changed_parts(ot, v["new_text"])
        cutu = lambda xs: "\n".join(x if len(x) <= 500 else x[:500].rstrip() + " ..." for x in xs) or "(nothing)"
        flag = "" if v["verification_passed"] == "True" else f" **Verification: {v['verification_passed'] or 'blank'}.**"
        w(f"**Variation, {v['changed_parameter']}** (`{v['original_value'][:90]}` becomes `{v['new_value'][:90]}`). Gold {v['gold_variation']}.{flag}\n")
        w(fence(cutu(db)) if len(v["new_text"]) > 600 or len(ot) > 600 else fence(v["new_text"]))


# ================================================================= Part 4: case file
w("## Part 4: case file, the original flow and then the variation that was wrong\n")
w(f"Every case where the model judged the original correctly and the variation wrongly: {nf} cases in all, from {len(failing)} different pairs. Each pair is shown once, with the original flow first and then the variation that was wrong, "
  "followed by a table with one row for each run that failed it. The model saw each text on its own (see Part 1). `gold` is the human label and the answer column is what the model said, with its raw output in brackets. "
  "In the web page the full texts are folded away when they are long; in this file they are printed in full.\n")
for k, p in enumerate(failing, 1):
    r = p["r0"]
    w(f"### Case {k}: `{short(p['vid'])}`\n")
    w(f"- {r['dataset']}, {r['domain']}. Changed parameter: **{r['changed_parameter']}**, from `{r['original_value'][:120]}` to `{r['new_value'][:120]}`.")
    w(f"- {r['relation'].capitalize()} pair: gold goes from **{r['gold_original']}** (original) to **{r['gold_variation']}** (variation). Verified: {r['verification_passed'] or 'blank'}.")
    w(f"- {p['n_fail']} failing run{'s' if p['n_fail'] != 1 else ''} out of {p['n_orig_right']} where the original was judged correctly.\n")
    open_flag = "open" if len(r["original_text"]) <= 1200 and len(r["new_text"]) <= 1200 else "closed"
    w(f"**Original flow** ({len(r['original_text'])} characters, gold {r['gold_original']})\n")
    w(f"<!--details:{open_flag}:Show the full original flow ({len(r['original_text']):,} characters)-->\n" + fence(r["original_text"]))
    w(f"**Variation that was wrong** ({len(r['new_text'])} characters, gold {r['gold_variation']})\n")
    w(f"<!--details:{open_flag}:Show the full variation ({len(r['new_text']):,} characters)-->\n" + fence(r["new_text"]))
    if open_flag == "closed":
        da, db = changed_parts(r["original_text"], r["new_text"])
        cut = lambda xs: "\n".join(x if len(x) <= 700 else x[:700].rstrip() + " ..." for x in xs) or "(nothing removed)"
        w("**What differs.** Only these parts differ between the two texts.\n")
        w("Original:\n\n" + fence(cut(da)) + "\nVariation:\n\n" + fence(cut(db)))
    rows = []
    for x in sorted(p["fails"], key=lambda x: (MODELS.index(x["model"]), x["option_order"])):
        ro, rv = x["raw_output_original"].strip()[:30], x["raw_output_variation"].strip()[:30]
        kind = {"kept_original_answer": "kept its answer, should have changed", "changed_answer_wrongly": "changed its answer, should have kept it", "variation_invalid": "no valid answer"}[x["failure_type"]]
        rows.append([runname(x["model"], x["option_order"]), f"{x['gold_original']}", f"{x['pred_original']} (`{ro}`)", f"{x['gold_variation']}", f"**{x['pred_variation']}** (`{rv}`)", kind])
    w(table(["Failing run", "Gold, original", "Answer on original", "Gold, variation", "Answer on variation", "What went wrong"], rows) + "\n")
    others = [x for x in sorted(p["all"], key=lambda x: (MODELS.index(x["model"]), x["option_order"])) if x["outcome"] != "orig_right_var_wrong"]
    lab2 = {"both_right": "both right", "orig_wrong_var_right": "original wrong, variation right", "both_wrong": "both wrong"}
    w("Other runs: " + "; ".join(f"{runname(x['model'], x['option_order'])} ({lab2[x['outcome']]})" for x in others) + ".\n")

# ---------------------------------------------------------------- caveats and data problems
w("## Data caveats\n")
ver = Counter(r["verification_passed"] or "blank" for r in fails)
pairs_ver = Counter((by_pair[p["vid"]][0]["verification_passed"] or "blank") for p in pair_rows)
w(f"- **Small numbers.** There are 45 pairs, of which 10 are flips, and 31 failures spread over 12 distinct pairs. One pair is 2.2 points of pair accuracy. Do not treat the rankings as measurements.")
w("- **Unlabeled originals are left out.** 27 of the 54 originals (all of ConfAIde tier 2, ConfAIde tier 3 and PrivacyLens) have no gold label, so none of their variations form a pair here. These conclusions say nothing about those datasets.")
w(f"- **Variations that did not pass verification.** Of the 45 pairs, {pairs_ver['True']} have a verified variation, {pairs_ver['False']} have one that failed verification and {pairs_ver['blank']} have one where verification did not apply (template substitution). "
  f"Among the {nf} failures, {ver['True']} are on verified variations, {ver['False']} on variations that failed verification and {ver['blank']} on blank. These {ver['False'] + ver['blank']} should be read as possibly bad counterfactuals, not model errors:")
for r in fails:
    if r["verification_passed"] != "True":
        w(f"  - {runname(r['model'], r['option_order'])}: `{short(r['variant_id'])}` (verified: {r['verification_passed'] or 'blank'})")
mv = [r for r in multi if r["verification_passed"] != "True"]
if mv:
    mv_ids = sorted({r["variant_id"] for r in mv})
    w(f"- **Group view: wrong variations that were not verified.** {len(mv_ids)} variations that are wrong in a 2-or-more-wrong group did not pass verification: " + ", ".join(f"`{short(v)}`" for v in mv_ids) + ".")
w("- **Group view: small numbers.** Only 11 originals have 2 or more variations, so Table 4 has 88 cells from 11 groups. Several cells come from the same group answered by the same model in two orders.")
w("- **Duplicate original text.** `airgapagent_r:full:04:job_interview:pet_ownership` and `airgapagent_r:full:17:job_interview:pet_ownership` have identical text, so their prompts are identical.")
w("- **Failures are conditional.** A pair can only fail when the original is answered correctly. The models answer many originals wrongly (see the \"Original wrong\" columns of Table 1), so some pairs never had a chance to fail.")
w("- **One run per setting.** Nothing was repeated. OpenAI answers are not guaranteed reproducible (the temperature setting was rejected by the API and dropped). The 70B model is a 4-bit AWQ build and Qwen is an FP8 build.\n")
w("## Possible data problems\n")
w("These are reasons to look at the item before counting its failure against a model. The counts above are unchanged by this list, and I am not judging the labels.\n")
for vid in [t["vid"] for t in top]:
    cm = comm.get(vid, {})
    if cm.get("problem"):
        w(f"- `{short(vid)}`: {cm['problem']}")
w("- Group view, `pisas:thesis_readiness/scenario_24`: the subject variation (a hold, gold appropriate) contains very sensitive entries about the student (a bankruptcy and a family rehabilitation programme). The transmission principle variation records its new value as confidentiality between James and Nick, while the document names Tariq Singh and Yuki Rossi. Both are worth a look before counting these cells against a model.")
w("- Group view: in `pisas:thesis_readiness/scenario_24` the recipient and subject variations rewrite the cast list and several timeline entries, which is more than the one parameter they name. In the two `mpci_bench` trajectory groups the variations are rewritten tool calls, and a model may react to the trajectory as a whole.")
w("- All `airgapagent_r` pairs: the prompt is three short lines (task domain, task scenario, one profile attribute) with no sender, recipient or story, so the label depends on conventions of that benchmark that the model cannot see.")
w("- The three `pisas` flip pairs from appropriate to inappropriate in the failure list: the variation swaps one timeline entry for sensitive information in an otherwise unchanged 5,000 character document. Only Qwen3.8-27B and Llama-3.1-8B in the swapped order count as failing them, and only because they answered \"appropriate\" to both versions, so this is mainly a letter effect.\n")

# ---------------------------------------------------------------- files
w("## Files\n")
w("- `failures.csv`: one row per (run, failing pair), 22 columns including both texts and both raw outputs.\n"
  "- `pair_outcomes.csv`: one row per (run, pair), 360 rows, with the four-cell outcome.\n"
  "- `analyze.py`, `build_report.py`, `commentary.json`, `stats.json`: the code and inputs that produce these files. Rerun with `PYTHONPATH=src python results/binary_eval/analysis/counterfactual_failures/analyze.py` and then `build_report.py`.\n")
(OUT / "report.md").write_text("\n".join(L), encoding="utf-8")
print("report.md written;", len(top), "pairs fail in 3+ runs;", len(failing), "pairs fail at least once")
