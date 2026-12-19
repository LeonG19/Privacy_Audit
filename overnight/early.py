from common import *
from ci_audit.operators.pilot import JUDGES,inputs,QUESTIONS,OUT,ask,check_answer
from ci_audit.operators.revised import REV,config
from threading import Event
P=OUT/'revision3_quotes'
if not (D/'manifest.json').exists():
 log(1,'start','1 evaluated agent pin.')
 for path in ('config/agent_pilot.yaml','docs/analysis_plan_v0.1.md','src/ci_audit/agent_eval/run.py'):
  p=Path(path)
  p.write_text(p.read_text().replace('gpt-5.5-2026-04-23',M).replace('GPT-5.5','GPT-5.5').replace('evaluator','evaluated agent'))
 save(D/'manifest.json',dict(evaluation=config(),operators_sha256=sha256_file(Path('data/operators/operators_v0.1_pilot.json')),review_sha256=sha256_file(REV/'decisions.json'),seed=42))
 Path('DECISIONS.md').write_text('''# Overnight decisions

The prior pin gpt-5.5-2026-04-23 came from the explicit instruction to keep GPT-5.5 after the comparison with Sonnet. The Dec 19 overnight instructions supersede it. We use gpt-5.5-2026-04-23 as the evaluated agent with its default temperature and three samples. The new manifest references the prior operator freeze without editing it.

We audit the full seed bank as requested. Existing test seeds are excluded from planning and all agent work. We construct and check new candidates before assigning a split. We keep all variants of each seed together. We use the existing launch pipeline and the supplied Parts C to E because the referenced claude directory is absent.
''')
 log(1,'done','1 pin set. Three samples per flow.')
if not (P/'results.json').exists():
 log(2,'start','3 rows, 6 quote requests.')
 t,m,o=inputs()
 internal={}
 q,fields=QUESTIONS['direction']
 q+=' Return one contiguous span copied exactly from the passage. Do not use ellipses. Do not add or change punctuation.'
 for ref in ('R02','R07','R14'):
  item=t['core/'+ref+'/direction'][1]
  op=o[m['rows'][ref]['operators'][0]]
  a=[]
  for j in JUDGES:
   try:r=ask(('revision3_quotes/'+ref,j,q,fields,item),Event())
   except RuntimeError as e:stop(2,str(e))
   a.append(dict(judge=j,answer=r,exact=bool(r.get('quote','').strip()) and r['quote'] in item['passage'],passed=check_answer('direction',r,item['passage'],op['direction'])))
  passed=all(x['passed'] for x in a) and read(REV/'decisions.json')['core'][ref]['checks']['topic']
  internal[ref]=dict(responses=a,status='pending_human' if passed else 'excluded')
 save(P/'results.json',internal)
 log(2,'done',str(sum(x['status']=='pending_human' for x in internal.values()))+' of 3 pending human review.')
