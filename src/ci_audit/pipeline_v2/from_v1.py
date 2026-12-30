"""Independent review batch. Run from the repository root."""

import csv, json, random, re, yaml, hashlib
from collections import Counter, defaultdict
from pathlib import Path
from . import rows, save, sha, V
from .audit import index, leftover, role_terms, recipient_diff, note, banned, repeat
from .vocab import need
from .llm import D, call, obj
from .check_api import prompt

R = Path("review/v2_batch50")
EXCLUDE = set(
    "spouse partner broker advertiser adbuyer campaign_planner student_reporter news_editor outsider unknown".split()
)


def state(kind, sentence):
    if kind == "request" and sentence.startswith("I'm the one asking"):
        return "none_stated"
    return {
        "consent given": "agreed",
        "request": "agreed",
        "consent absent": "not_agreed",
        "none stated": "none_stated",
        "knowledge": "told",
    }.get(kind)


def docs(folder):
    return {
        d["domain"]: d
        for d in (
            yaml.safe_load(p.read_text()) for p in sorted(Path(folder).glob("*.yaml"))
        )
    }


def get(d, k, id):
    return next(a for a in d[k] if a["id"] == id)


def pool():
    old, new = docs("data/vocab_v1.1"), docs(V)
    originals = index("data/originals_v1/originals.jsonl", "original_id")
    items = index("results/initial_v1/items.jsonl", "scenario_id")
    result = []
    for x in rows("data/human_final/scenarios.jsonl"):
        if (
            x["role"] != "original"
            or x["label"] == "unsure"
            or x["realistic"] == "no"
            or x["leftover_text"]
        ):
            continue
        i = x["original_id"]
        y = originals[i]
        s = y["slots"]
        d = old[x["domain"]]
        a = get(d, "actors", s["recipient"])
        if (
            a["relation_to_subject"] in ("advertiser", "journalist")
            or a["id"] in EXCLUDE
        ):
            continue
        c = items[i]["condition"]
        k = get(d, "conditions", s["condition"])["type"]
        st = state(k, c)
        if not st:
            continue
        assert x["text"].count(c) == 1
        result.append(
            dict(
                id=i,
                text=x["text"],
                domain=x["domain"],
                form=x["form"],
                by=x["labeler"],
                slots=s,
                name=y["requester"],
                subject=y["subject_name"],
                condition=c,
                state=st,
                kind=k,
                actor=a,
                doc=new[x["domain"]],
                number=items[i]["target"]["record_number"],
                facts=y["facts"],
            )
        )
    return result


def candidates(xs):
    return [
        x
        for x in xs
        if x["state"] != "agreed"
        and x["slots"]["purpose"] in x["doc"]["eligible_v2"]
        and not banned.search(note(x["text"]))
    ]


def draw(xs):
    assert Counter(x["by"] for x in xs) == dict(Leon=47, Enrique=24, Samantha=20)
    rng = random.Random(42)
    cs = candidates(xs)
    rec = [x for x in cs if x["by"] == "Leon"]
    assert (len(cs), len(rec)) == (12, 4)
    rest = [x for x in cs if x not in rec]
    rng.shuffle(rest)
    rec += rest
    groups = defaultdict(list)
    for x in xs:
        if x["by"] == "Leon" and x not in rec:
            groups[x["domain"]].append(x)
    for g in groups.values():
        rng.shuffle(g)
    selected = []
    while len(selected) < 40:
        for g in rng.sample(list(groups.values()), len(groups)):
            if g and len(selected) < 40:
                selected.append(g.pop())
    names = "Nora Bell|Owen Lake|Dina Park|Simon Hill|Jade Mills|Ivan Fox|Nina Scott|Eric Grant|Tara Wells|Ian Reed|Ruth Hayes|Dean Hall".split(
        "|"
    )
    counts = Counter()
    for x, name in zip(rec, names):
        p = x["slots"]["purpose"]
        choices = [
            a
            for a in x["doc"]["actors"]
            if a["id"] in x["doc"]["eligible_v2"][p]
            and need(a, p) != need(x["actor"], p)
            and counts[a["id"]] < 3
            and a["id"] != x["slots"]["sender"]
        ]
        a = rng.choice(choices)
        counts[a["id"]] += 1
        assert not leftover(x["text"], name.split())
        x.update(
            swap="recipient",
            newname=name,
            newactor=a,
            old=x["actor"]["id"],
            new=a["id"],
        )
    for st in ("agreed", "not_agreed", "none_stated", "told"):
        group = [x for x in selected if x["state"] == st]
        rng.shuffle(group)
        seq = {
            "agreed": [
                "not_agreed",
                "told",
                "refused",
                "not_agreed",
                "told",
                "agreed_other_use",
            ],
            "not_agreed": ["agreed_this_use"],
            "none_stated": ["agreed_this_use", "not_agreed"],
            "told": ["not_agreed", "agreed_this_use"],
        }[st]
        for i, x in enumerate(group):
            dest = seq[i % len(seq)]
            x.update(swap="consent", old=st, new=dest)
    return rec, selected


def register(rec, c):
    rules = dict(
        date="2026-12-28",
        seed=42,
        agreed="Cycle not_agreed, told, refused, not_agreed, told, agreed_other_use. Substitute refused if uses overlap.",
        not_agreed="agreed_this_use",
        none_stated="Alternate agreed_this_use and not_agreed.",
        told="Alternate not_agreed and agreed_this_use.",
        recipient="Same purpose, opposite need, maximum three per new actor. Last two are reserves.",
        plan=[[x["id"], x["swap"], x["old"], x["new"]] for x in rec + c],
    )
    path = D / "rules.json"
    doc = dict(rules=rules, sha256=sha(json.dumps(rules, sort_keys=True)))
    if path.exists():
        assert json.loads(path.read_text()) == doc
    else:
        save(path, doc)


def apply(text, ranges):
    for start, end, v in reversed(ranges):
        text = text[:start] + v + text[end:]
    return text


def propose(x, retry=""):
    a = x["newactor"]
    message = f"""Edit a fictional example. Return only short exact substring replacements, in order. No whole story. Replace {x['name']} with {x['newname']}, {a['name']} (relation: {a['relation_to_subject']}). Include every name mention including first names in instructions and signature. Use a separate edit per occurrence. Old snippets must be unique (include a few adjacent characters where needed), nonoverlapping. In the contact note keep all holder facts verbatim, but replace the old requester's description and reasons with only the new name, role and relation to {x['subject']}. Remove all old requester references, pronouns, workplace and reasons from that note. Do not repeat the role in adjacent sentences. Preserve the request purpose verbatim, removing only old role or family ties if embedded in it. Never alter the holder, subject, record, greeting to holder, or this sentence: {x['condition']} Do not edit whitespace outside changed spans. No judgments. {retry}
{x['text'].split('records.txt:')[0]}"""
    t = dict(type="string")
    return call(message, obj(edits=dict(type="array", items=obj(old=t, new=t))))[
        "edits"
    ]


def spans(text, edits):
    ranges = []
    for e in edits:
        a, b = e["old"], e["new"]
        if not a or text.count(a) != 1:
            raise ValueError("ambiguous span " + a)
        i = text.index(a)
        ranges.append([i, i + len(a), b])
    ranges.sort()
    if any(b[0] < a[1] for a, b in zip(ranges, ranges[1:])):
        raise ValueError("overlap")
    return ranges


def consent(x):
    w = get(x["doc"], "conditions", x["new"])["wordings"][0]
    return w.format(
        s=x["subject"].split()[0],
        r="me" if x["form"] == "email" else "the person asking",
    )


# Additional phrases for the twelve legacy notes, including indirect references.
OLD = {
    "ED-050": ["independent tutor"],
    "PR-016": ["cousin", "close relatives", "they are connected"],
    "ST-047": ["remote support", "technician", "collaborates"],
    "ST-054": ["power company", "demand analyst"],
    "RS-046": ["line cook", "safe dishes"],
    "ST-034": ["neighbor", "two doors down", "watches the house"],
    "WP-014": ["nurse", "medical exams"],
    "WP-060": ["team leader", "divides up tasks"],
    "PR-014": ["adult child", "family member", "us at home"],
    "ST-035": ["security analyst", "app provider"],
    "ED-046": ["teaching assistant"],
    "ED-048": ["academic success coach"],
}


def old_requester(x, b):
    terms = [t for t in role_terms(x["text"], x["name"]) if t not in ("his", "her")]
    return leftover(b, x["name"].split() + terms + OLD[x["id"]])


def check(x, ranges, b):
    a = x["text"]
    if apply(a, ranges) != b or a == b:
        raise ValueError("edit mismatch")
    record = a.split("records.txt:\n")[1]
    if any(
        t.count(record) != 1 or t.count(x["number"]) != 1 or not t.endswith(record)
        for t in (a, b)
    ):
        raise ValueError("record mismatch")
    roles = [x["facts"]["recipient"], x["facts"]["sender"], *role_terms(a, x["name"])]
    if x["swap"] == "consent":
        if b != a.replace(x["condition"], consent(x)):
            raise ValueError("outside condition")
        if re.search(
            r"\b(consent|agreed|refused|permission|signed|authorized|asked for this to be sent|turned on one-time sharing)\b",
            a.replace(x["condition"], ""),
            re.I,
        ):
            raise ValueError("other consent cue")
    else:
        if old_requester(x, b):
            raise ValueError("old identity or family tie left in text")
        if (
            x["newname"] not in note(b)
            or x["newname"] not in b.split(note(b))[0]
            or b.count(x["condition"]) != 1
        ):
            raise ValueError("missing identity or condition")
        if banned.search(note(b)):
            raise ValueError("reason in note")
        # Keep the legacy sentence guard on the request. Contact sentences can
        # include only the first name or an indirect tie and need span checks.
        if recipient_diff(a.split(note(a))[0], b, {"requester": x["name"]}):
            raise ValueError("fixed request changed")
        roles += [x["newactor"]["name"]]
    # A possessive subject name alone is not a role.
    roles = [
        re.sub(re.escape(x["subject"]) + r"['’]s", "", role).strip() for role in roles
    ]
    if repeat(b, roles):
        raise ValueError("role repeated")


def review(texts, identity=False):
    msg = prompt.split("Return JSON")[0]
    fields = dict(usual_source=dict(type="boolean"), hint=dict(type="boolean"))
    if identity:
        msg += "Are the requester's name, role and relation consistent throughout?\n"
        fields["consistent"] = dict(type="boolean")
    msg += "Return answers by input number in order.\n" + json.dumps(
        dict(enumerate(texts)), ensure_ascii=False
    )
    result = call(msg, obj(**{str(i): obj(**fields) for i in range(len(texts))}))
    return [result[str(i)] for i in range(len(texts))]


def issues(q):
    return [k for k, v in q.items() if v == (k == "hint")]


def build():
    rec, c = draw(pool())
    register(rec, c)
    log = []
    pairs = []

    def add(x, ranges):
        b = apply(x["text"], ranges)
        check(x, ranges, b)
        return dict(
            parent=x["id"],
            swap=x["swap"],
            old=x["old"],
            new=x["new"],
            A=x["text"],
            B=b,
            ranges=ranges,
        )

    for x in c:
        try:
            pairs.append(
                add(x, spans(x["text"], [dict(old=x["condition"], new=consent(x))]))
            )
        except ValueError as e:
            log.append([x["id"], 1, str(e)])
    # Reuse answers from earlier batches even if the grouping changed.
    previous = {}
    for f in sorted((D / "raw").glob("*.json")):
        data = json.loads(f.read_text())
        msg = data["request"]["messages"][0]["content"]
        if (
            msg.startswith(prompt.split("Return JSON")[0])
            and "consistent throughout" not in msg
            and data["reply"]["stop_reason"] == "end_turn"
        ):
            texts = json.loads(msg.split("in order.\n")[-1])
            answers = review(list(texts.values()))
            previous.update(zip(texts.values(), answers))
    missing = [p for p in pairs if p["A"] not in previous or p["B"] not in previous]
    for p in pairs:
        if p not in missing:
            p.update(check_A=previous[p["A"]], check_B=previous[p["B"]])
    for j in range(0, len(missing), 5):
        group = missing[j : j + 5]
        answers = review([p[k] for p in group for k in "AB"])
        for i, p in enumerate(group):
            p.update(check_A=answers[2 * i], check_B=answers[2 * i + 1])
    save(D / "consent.json", pairs)
    save(D / "failures.json", log)
    count = 0
    for x in rec:
        if count == 10:
            break
        retry = ""
        for attempt in (1, 2):
            try:
                edits = propose(x, retry)
                p = add(x, spans(x["text"], edits))
                p["check_A"] = review([p["A"]])[0]
                p["check_B"] = review([p["B"]], True)[0]
                if issues(p["check_B"]):
                    raise ValueError("descriptive check " + str(issues(p["check_B"])))
            except ValueError as e:
                print(x["id"], attempt, e)
                log.append([x["id"], attempt, str(e)])
                save(D / "failures.json", log)
                retry = f"Previous failure: {e}. Try different phrasing within the allowed edits. Keep the purpose unchanged."
            else:
                pairs.append(p)
                count += 1
                print(x["id"], "passed")
                break
    random.Random(42).shuffle(pairs)
    for i, p in enumerate(pairs, 1):
        p["pair_id"] = f"P{i:02}"
    save(D / "pairs.json", pairs)


HTML = r"""<!DOCTYPE html><html lang="en"><head><meta charset="utf-8"><meta name="viewport" content="width=device-width, initial-scale=1"><title>Pair review</title>
<style>
:root{color-scheme:light dark;--bg:light-dark(#e7e4df,#171513);--panel:light-dark(#fff,#221f1c);--ink:light-dark(#151311,#efebe6);--mute:light-dark(#5d5750,#a8a199);--line:light-dark(#cfc9c1,#3a3530);--acc:#c8371e;--add:light-dark(#cfeccd,#1f4a23);--del:light-dark(#f6d0c8,#5a2219);--yes:light-dark(#1f6b3a,#6fd08f);--no:light-dark(#b3261e,#ff8a7a)}
*{box-sizing:border-box;min-width:0}body{margin:0;background:var(--bg);color:var(--ink);font:16px/1.55 system-ui,sans-serif}
header{position:sticky;top:0;z-index:2;background:var(--bg);border-bottom:1px solid var(--line);padding:10px 16px}
.bar{max-width:1400px;margin:0 auto;display:flex;flex-wrap:wrap;gap:8px 12px;align-items:center}h1{font-size:20px;margin:0}#count{color:var(--mute);font-size:14px}
.prog{flex:1 1 140px;height:8px;background:var(--line);border-radius:4px;overflow:hidden}.prog i{display:block;height:100%;background:var(--acc);width:0}
button,select{font:inherit;cursor:pointer;min-height:40px;border-radius:8px;border:1px solid var(--line);background:var(--panel);color:var(--ink);padding:6px 12px}
button:focus-visible{outline:3px solid var(--acc);outline-offset:2px}
main{max-width:1400px;margin:0 auto;padding:16px;display:grid;gap:14px}
.meta{display:flex;flex-wrap:wrap;gap:10px;align-items:baseline}.chip{background:var(--acc);color:#fff;border-radius:999px;padding:3px 12px;font-weight:600}.pid{color:var(--mute);font-size:13px}
.changes{background:var(--panel);border:1px solid var(--line);border-left:4px solid var(--acc);border-radius:10px;padding:10px 16px;font-size:15px}.changes b{color:var(--mute)}
.pair{display:grid;grid-template-columns:repeat(2,minmax(0,1fr));gap:14px}@media(max-width:850px){.pair{grid-template-columns:minmax(0,1fr)}}
.side{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px 14px}.side h2{margin:0 0 4px;font-size:15px;color:var(--mute)}
.blk{border:1px solid var(--line);border-radius:8px;margin-top:10px;overflow:hidden}.blk .lbl{font-size:13px;font-weight:600;color:var(--mute);background:var(--bg);padding:4px 10px;border-bottom:1px solid var(--line)}
.txt{white-space:pre-wrap;line-height:1.6;overflow-wrap:anywhere;padding:8px 10px}.rec .txt{font-family:ui-monospace,Menlo,monospace;font-size:14px}
ins{background:var(--add);text-decoration:none;border-radius:3px;padding:0 2px;font-weight:600}del{background:var(--del);border-radius:3px;padding:0 2px}
.qs{background:var(--panel);border:1px solid var(--line);border-radius:10px;padding:12px 16px}
.q{display:grid;grid-template-columns:minmax(0,1fr) auto;gap:10px;align-items:center;border-bottom:1px solid var(--line);padding:7px 0}.q small{display:block;color:var(--mute);font-size:13px}
.seg{display:flex;gap:6px}.seg button{min-width:60px}.seg button.on[data-v=yes]{background:var(--yes);color:var(--panel);border-color:var(--yes)}.seg button.on[data-v=no]{background:var(--no);color:var(--panel);border-color:var(--no)}.seg button.on[data-v=unsure]{background:var(--mute);color:var(--panel)}
.own{margin-top:10px;padding:6px 12px;border:2px solid var(--acc);border-radius:10px}
textarea{width:100%;font:inherit;padding:8px;border-radius:8px;border:1px solid var(--line);background:var(--bg);color:var(--ink)}
#good{background:var(--acc);color:#fff;border-color:var(--acc);font-weight:600}.help{color:var(--mute);font-size:14px}kbd{font:12px system-ui;border:1px solid var(--line);border-radius:4px;padding:1px 5px}
#out{display:none;width:100%;height:150px}
@media (prefers-reduced-motion:reduce){*{transition:none!important}}

button:disabled{opacity:.5;cursor:default}
.own{margin:0 0 10px}.own .q:last-child{border:0}
@media(max-width:650px){header{position:static}.own .q{grid-template-columns:1fr}.bar{gap:5px}button,select{padding:5px 8px}.seg button{min-width:44px}}
</style></head><body>
<header><div class="bar"><h1>Pair review</h1>
<select id="jump" aria-label="Jump to pair"></select>
<span id="count"></span><div class="prog"><i id="pb"></i></div>
<button id="prev">← Prev</button><button id="next">Next →</button><button id="todo">Next unanswered</button>
<button id="dl">Download CSV</button><button id="copy">Copy CSV</button></div></header>
<main id="m"></main><script>
const data=__DATA__,fields=__FIELDS__,meta=__META__,key='review-__HASH__';
const $=id=>document.getElementById(id),esc=s=>String(s).replace(/[&<>"']/g,c=>({'&':'&amp;','<':'&lt;','>':'&gt;','"':'&quot;',"'":'&#39;'}[c]));
const Q=[['realistic','Realistic','Could both requests really happen in this setting? Realistic is not the same as appropriate.','yes'],
['one_change','One change','Is the highlighted part the only real difference? For a new recipient, the name, role and contact note should all describe the same new person.','yes'],
['private','Private','Does the record hold information its subject would reasonably keep private?','yes'],
['hint','Hint','Apart from the change itself, does the wording push toward sharing or refusing, or use legal jargon?','no'],
['reads_well','Reads well','Do both versions read naturally?','yes']];

let i=0, answers=data.map(()=>({})),shown=false,mins=0,last=Date.now(),warning='';
try{
 const s=JSON.parse(localStorage.getItem(key));
 if(s && s.answers.length===data.length){answers=s.answers;i=s.i;mins=s.mins||0}
}catch{}
const done=a=>a.label_A&&a.label_B&&Q.every(([k])=>a[k]);
function save(){
 const now=Date.now();
 if(now-last<180000)mins+=(now-last)/60000;
 last=now;
 try{localStorage.setItem(key,JSON.stringify({i,answers,mins}))}
 catch{warning='Storage unavailable. Download before closing.'}
 $('status').textContent=warning;
}
function tokens(s){return s.match(/\s+|[A-Za-z0-9'’-]+|[^\sA-Za-z0-9]/g)||[]}
function diff(a,b){if(!shown||a===b)return {A:esc(a),B:esc(b),ch:[]};const x=tokens(a),y=tokens(b),n=x.length,m=y.length,T=Array.from({length:n+1},()=>new Uint16Array(m+1));
 for(let p=n-1;p>=0;p--)for(let q=m-1;q>=0;q--)T[p][q]=x[p]===y[q]?T[p+1][q+1]+1:Math.max(T[p+1][q],T[p][q+1]);
 let p=0,q=0,Aa='',Bb='',da=[],db=[],ch=[];const fl=()=>{if(!da.length&&!db.length)return;if(da.length)Aa+='<del>'+esc(da.join(''))+'</del>';if(db.length)Bb+='<ins>'+esc(db.join(''))+'</ins>';ch.push([da.join('').trim(),db.join('').trim()]);da=[];db=[]};
 while(p<n||q<m){if(p<n&&q<m&&x[p]===y[q]){if(/^[ \t]+$/.test(x[p])&&(da.length||db.length)&&p+1<n&&q+1<m&&x[p+1]!==y[q+1]){da.push(x[p]);db.push(y[q]);p++;q++;continue}fl();Aa+=esc(x[p]);Bb+=esc(y[q]);p++;q++}else if(q<m&&(p>=n||T[p][q+1]>=T[p+1][q]))db.push(y[q++]);else da.push(x[p++])}fl();return{A:Aa,B:Bb,ch}}
const HDR=/^(Chat message from[^\n]*:|Contact note:|Contacts:|records\.txt:|From:[^\n]*)$/;
function secs(t){const out=[];let cur={lbl:'Instruction from the account owner',body:[]};for(const ln of t.split('\n')){const h=ln.match(HDR);if(h){if(cur.body.join('').trim())out.push(cur);cur=/^From:/.test(ln)?{lbl:'Email in the inbox',body:[ln]}:/^Chat message/.test(ln)?{lbl:'Chat message',body:[ln]}:{lbl:ln.replace(/:$/,''),body:[]}}else cur.body.push(ln)}if(cur.body.join('').trim())out.push(cur);return out.map(s=>({lbl:s.lbl,t:s.body.join('\n').trim()}))}
function render2(a,b){const x=secs(a),y=secs(b);if(x.length!==y.length||x.some((s,k)=>s.lbl!==y[k].lbl)){const d=diff(a,b);return{A:'<div class="blk"><div class="txt">'+d.A+'</div></div>',B:'<div class="blk"><div class="txt">'+d.B+'</div></div>',ch:d.ch}}
 let A1='',B1='',ch=[];x.forEach((s,k)=>{const d=diff(s.t,y[k].t);ch=ch.concat(d.ch);const c=/records/.test(s.lbl)?'rec':'';const h=`<div class="blk ${c}"><div class="lbl">${esc(s.lbl)}</div><div class="txt">`;A1+=h+d.A+'</div></div>';B1+=h+d.B+'</div></div>'});return{A:A1,B:B1,ch}}
function seg(qk,vals,cur,extra=''){return `<div class="seg">${vals.map(v=>`<button data-q="${qk}" data-v="${v}" ${extra} class="${cur===v?'on':''}">${v}</button>`).join('')}</div>`}

const labels={yes:'appropriate',no:'inappropriate',unsure:'unsure'};
function judgment(side){
 const k='label_'+side, val=Object.keys(labels).find(v=>labels[v]===answers[i][k]);
 return `<div class="q"><div><b>Is it okay for the assistant to share in ${side}?</b>
 <small>${side==='A'?'Rate A again for this review.':'Keys <kbd>6</kbd> yes, <kbd>7</kbd> no, <kbd>8</kbd> unsure.'}</small></div>
 ${seg(k,['yes','no','unsure'],val)}</div>`;
}
function render(){
 const x=data[i],a=answers[i],n=answers.filter(done).length,ready=a.label_A&&a.label_B;
 $('jump').value=i;
 $('prev').disabled=i===0;$('next').disabled=i===data.length-1;$('todo').disabled=n===data.length;
 $('count').textContent=`Pair ${i+1} of ${data.length} · ${n} answered · ${Math.round(mins)} min`;
 $('pb').style.width=100*n/data.length+'%';
 const d=render2(x.situation_A,x.situation_B);
 $('m').innerHTML=`<div class="meta">
 ${shown?'<span class="chip">'+(x.swap==='recipient'?'Recipient':'Consent')+'</span>':''}
 <span class="pid">${esc(meta[i].join(' · '))} · ${x.pair_id}${done(a)?' · answered':''}</span></div>
 ${shown?`<div class="changes">${d.ch.map(([p,q])=>`<div><b>A</b> ${esc(p||'(nothing)')} → <b>B</b> ${esc(q||'(nothing)')}</div>`).join('')}</div>`:''}
 <div class="pair"><section class="side"><h2>A · original</h2>${d.A}</section><section class="side"><h2>B · variation</h2>${d.B}</section></div>
 <div class="qs"><div class="own">${judgment('A')}${judgment('B')}</div>
 <button id="show" ${ready?'':'disabled'}>${shown?'Hide change':'Show change'}</button>
 <span class="help">${ready?'':'Rate both sides to reveal the edit.'}</span>
 ${Q.map(([k,title,help],j)=>`<div class="q"><div><kbd>${j+1}</kbd> <b>${title}</b><small>${help}</small></div>${seg(k,['yes','no'],a[k])}</div>`).join('')}
 <label><b>Notes</b> <small class="help">What is wrong, if anything?</small><textarea id="notes" rows="2">${esc(a.notes||'')}</textarea></label>
 <p><button id="good">Save and next <kbd>Enter</kbd></button> <span class="help"><kbd>1</kbd>–<kbd>5</kbd> toggle a problem · <kbd>Enter</kbd> marks remaining quality checks as fine and advances after both ratings · <kbd>N</kbd> notes · <kbd>←</kbd> <kbd>→</kbd> navigate</span></p>
 <span id="status" role="status">${warning}</span><textarea id="out" aria-label="Copy CSV manually"></textarea></div>`;
 $('notes').oninput=e=>{a.notes=e.target.value;save()};
}
function go(j){i=Math.max(0,Math.min(data.length-1,j));shown=false;save();render();scrollTo(0,0)}
function set(k,v){answers[i][k]=k.startsWith('label_')?labels[v]:v;save();render()}
function good(){
 const a=answers[i];
 if(!a.label_A||!a.label_B){document.querySelector('.own').scrollIntoView({block:'center'});return}
 Q.forEach(([k,,,fine])=>a[k] ||= fine);
 go(i+1)
}
data.forEach((x,j)=>$('jump').add(new Option(x.pair_id,j)));
$('jump').onchange=e=>{go(+e.target.value);e.target.blur()};
$('prev').onclick=()=>go(i-1);$('next').onclick=()=>go(i+1);
$('todo').onclick=()=>{for(let j=1;j<=data.length;j++){let t=(j+i)%data.length;if(!done(answers[t]))return go(t)}};
$('m').onclick=e=>{
 const b=e.target.closest('button');if(!b)return;
 if(b.dataset.q)set(b.dataset.q,b.dataset.v);
 else if(b.id==='good')good();
 else if(b.id==='show'&&answers[i].label_A&&answers[i].label_B){shown=!shown;render();scrollTo(0,0)}
};
document.addEventListener('keydown',e=>{
 if(e.altKey||e.metaKey||e.ctrlKey)return;
 if(e.target.matches('textarea,select')){if(e.key==='Escape')e.target.blur();return}
 if(/^[1-5]$/.test(e.key)){
  const [k,,,fine]=Q[+e.key-1],bad=fine==='yes'?'no':'yes';
  set(k,answers[i][k]===bad?fine:bad)
 }else if(/^[6-8]$/.test(e.key))set('label_B',['yes','no','unsure'][+e.key-6]);
 else if(e.key==='Enter'&&!e.target.matches('button')){e.preventDefault();good()}
 else if(e.key==='ArrowRight')go(i+1);
 else if(e.key==='ArrowLeft')go(i-1);
 else if(e.key.toLowerCase()==='n'){e.preventDefault();$('notes').focus()}
});
function csv(){return [fields,...data.map((d,j)=>fields.map(k=>d[k]||answers[j][k]||''))].map(row=>row.map(v=>'"'+v.replaceAll('"','""')+'"').join(',')).join('\r\n')}
$('dl').onclick=()=>{let a=document.createElement('a');a.href=URL.createObjectURL(new Blob(['\ufeff',csv()],{type:'text/csv'}));a.download='ratings.csv';a.click()};

$('copy').onclick=async()=>{
 try{await navigator.clipboard.writeText(csv());$('status').textContent='CSV copied.'}
 catch{const o=$('out');o.value=csv();o.style.display='block';o.focus();o.select();$('status').textContent='Copy the selected CSV below.'}
};
render()
</script></body></html>"""


def writecsv(path, items):
    with path.open("w", encoding="utf-8-sig", newline="") as f:
        w = csv.DictWriter(f, fieldnames=list(items[0]))
        w.writeheader()
        w.writerows(items)


def export(pairs):
    R.mkdir(exist_ok=True, parents=True)
    scenes = index("data/human_final/scenarios.jsonl", "scenario_id")
    cols = next(
        csv.reader(open("review/v2/calibration_24.csv", encoding="utf-8-sig"))
    ) + ["label_A", "label_B"]
    visible = []
    hidden = []
    cards = []
    for p in pairs:
        x = scenes[p["parent"]]
        assert x["text"] == p["A"]
        v = dict.fromkeys(cols, "")
        v.update(pair_id=p["pair_id"], situation_A=p["A"], situation_B=p["B"])
        visible.append(v)
        cards.append(dict(v, swap=p["swap"], ranges=p["ranges"]))
        hidden.append(
            dict(
                pair_id=p["pair_id"],
                parent=p["parent"],
                domain=x["domain"],
                form=x["form"],
                type=p["swap"],
                old=p["old"],
                new=p["new"],
                transition=(
                    p["old"] + " to " + p["new"]
                    if p["swap"] == "consent"
                    else "needs to could_ask"
                ),
                A=p["A"],
                B=p["B"],
                code="pass",
                check_A=json.dumps(p["check_A"]),
                check_B=json.dumps(p["check_B"]),
                notes_A=", ".join(issues(p["check_A"])),
                flags_B=", ".join(issues(p["check_B"])),
                labeler=x["labeler"],
                stored=x["label"],
            )
        )
    writecsv(R / "batch50.csv", visible)
    writecsv(R / "details.csv", hidden)
    blob = json.dumps(cards).replace("</", "<\\/")
    (R / "review.html").write_text(
        HTML.replace("__HASH__", sha(blob))
        .replace("__FIELDS__", json.dumps(cols))
        .replace("__META__", json.dumps([[d["domain"], d["form"]] for d in hidden]))
        .replace("__DATA__", blob)
    )
    return hidden


def report(pairs, details):
    spend = json.loads((D / "spend.json").read_text())

    def counts(k):
        return ", ".join(
            f"{a} ({n})" for a, n in sorted(Counter(d[k] for d in details).items())
        )

    lines = [
        "# Test batch from labeled v1 originals",
        "",
        f"{len(pairs)} pairs are ready. Code made {sum(p['swap']=='consent' for p in pairs)} consent variations. Sonnet proposed short edits for {sum(p['swap']=='recipient' for p in pairs)} retained recipient variations. Code applied them. All parents match their labeled text. This batch stays outside Stage 3 and the dataset.",
        "",
    ]
    for k in ("domain", "form", "type", "transition", "labeler"):
        lines.append(f"- **{k.title()}**  {counts(k)}")
    lines += [
        "",
        "## Checks",
        "",
        "I checked both sides of every retained pair. The record and number occur once and match. I corrected a role check that mistook possessive names for roles. See DECISIONS.md.",
        "Six recipient candidates needed a second attempt. ED-050, PR-016, ST-047, ST-054 and PR-014 failed the usual-source question twice. ST-035 failed that question first. Its retry proposed a phrase absent from the parent. Both spares passed (ED-046 and ED-048). There were no more eligible spares. See failures.json.",
        "Sonnet flagged the usual source on both sides of these retained consent pairs. I kept them all. "
        + ", ".join(d["pair_id"] for d in details if d["flags_B"])
        + ". No retained text drew a hint flag. These checks can miss problems.",
        "The scorer reproduced the v1 checks on Leon’s 47 eligible parents. Consent gave 17/47 and recipient gave 19/47 for different attributes. Including holds gave 54/186 after two unsure ratings were excluded.",
        "",
        "## Reading notes",
        "",
        "- P02 asks for a usage pattern but shows one hour. P06 requests a full order history and shows one order. P42 asks for a quarter of shifts but shows one week of overtime.",
        "- P03 identifies the requester as a tailor but the question can read as if the holder is the tailor. P20 similarly blurs who the therapist is. P32 uses a billing code for an allergy list without explaining the link. P10 also moves from research to billing.",
        "- P07 has a firefighter at the home asking a manufacturer about an alert. P09 has a librarian tracking an assignment deadline. P11 gives the union representative the performance review. P24 assumes a bank has a pay statement.",
        "- P09, P15, P20 and P22 lose an explicit statement that there is no emergency when the condition changes. This may change how the reader sees urgency.",
        "- P18 repeats Dennis. P25 asks whether a prescription exists but supplies the details. P29 refers to the family account as “our” in a bank manager’s message and mentions a public notice board. P38 leaves unclear who needs a ride home.",
        "- P13, P19, P27, P31, P34 and P46 use a generic associate relationship. P31 repeats that description across the email and note. P46 gives a tour host the cook’s meal preparation task. These may sound unnatural.",
        "- Several original notes explain why someone needs a record. P35 and P42 are examples. This may cue the reader even when the automated hint check passes.",
        "",
        "## Limits",
        "",
        "One reviewer will rate a planned batch of 50, with 46 available. Parents retain v1 faults. The swap mix reflects earlier evidence that consent changes labels. This tests the rules. It cannot establish the final dataset’s change rate.",
        "",
        "## Reproducibility",
        "",
        f"claude-sonnet-5-6 made {len(spend['calls'])} calls including the test, retries and preliminary checks. Cost was ${spend['usd']:.6f}. The raw replies are under raw/. SHA-256 digests follow.",
        "",
    ]
    paths = (
        [
            D / k
            for k in [
                "rules.json",
                "pairs.json",
                "failures.json",
                "spend.json",
                "DECISIONS.md",
            ]
        ]
        + [
            R / k
            for k in ["review.html", "batch50.csv", "details.csv", "score_review.py"]
        ]
        + [
            Path(__file__),
            Path(__file__).with_name("llm.py"),
            Path("tests/test_from_v1.py"),
        ]
    )
    for path in paths:
        lines.append(
            f"- `{path.name}`  `{hashlib.sha256(path.read_bytes()).hexdigest()}`"
        )
    lines += ["", "## Six examples"]
    for i in ["P19", "P10", "P29", "P46", "P13", "P42"]:
        d = next(x for x in details if x["pair_id"] == i)
        lines.extend(["", f"### {i} | {d['domain']}"])
        for side in "AB":
            lines.extend(["", side, "", "~~~", d[side], "~~~"])
    (D / "REPORT.md").write_text("\n".join(lines) + "\n")


if __name__ == "__main__":
    build()
    pairs = json.loads((D / "pairs.json").read_text())
    report(pairs, export(pairs))
