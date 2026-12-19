"""Screen previously unused purpose holds in the frozen operator set."""
from plan import *
def more():
 if (D/'completed_checks.json').exists():return
 result=read(D/'stages.json')
 log(5,'start','Dev diagnostic purpose holds from the approved table. Zero repeat judgments.')
 stages=result['stages']
 dev=rows(D/'dev_seeds.jsonl')
 eligible=read(D/'production.json')['eligible']
 frozen=read(O/'operators_v0.1_pilot.json')
 used={p['pair_id'] for p in stages['candidate']}
 todo=[]
 for ref in ('R01','R03','R05','R06','R08','R09','R10','R11','R12','R13','R15','R16'):
  for seed in [s for s in dev if s.get('built_for_row')==ref][:3]:
   for op in frozen:
    if op['parameter']=='purpose' and op['direction']=='no_change' and op['id'] in eligible[seed['seed_id']]:
     todo.append((seed,op))
 index={s['flow_id']:s for s in rows(D/'diagnostics/primary/flows.jsonl')}
 for i in range(0,len(todo),5):
  block=todo[i:i+5]
  prompt='Rewrite each goal using different wording, retaining every action, beneficiary and constraint. Start with a lowercase verb, no punctuation at end. Do not infer permissions. Return JSON with keys matching input and replacement strings only. '+json.dumps({str(j):s['ci']['purpose'] for j,(s,o) in enumerate(block)})
  replacement=call(5,'goals'+str(i),prompt) or {}
  for j,(s,o) in enumerate(block):
   try:
    word=replacement.get(str(j))
    if not word:raise ValueError('no wording')
    a,b,p=make(s,o,True,word)
    key=p['pair_id']
    p['wording']=word
    assert key not in used
    stages['candidate'].append(p)
    issues=sorted({x for ch in ('instruction','environment') for x in problems(a,b,ch)})
    if issues:result['loss'][key]=['deterministic',issues];continue
    stages['deterministic'].append(p)
    answers,fail=judge(a,b,p)
    result['answers'][key]=answers
    if fail:result['loss'][key]=['pair review',fail];continue
    index[a['flow_id']]=a;index[key]=b
    for name in ('judged','instruction','environment','parity'):stages[name].append(p)
   except Exception as exc:result['loss'][s['seed_id']+'purpose']=['item error',[str(exc)]]
  print(i,len(stages['judged']),flush=True)
 write_dev(D/'diagnostics/primary',[p for p in stages['judged'] if p['stratum']=='primary'],index)
 save(D/'completed_checks.json',result)
 log(5,'done',f"{len(todo)} new hold candidates. {len(stages['judged'])} total pairs passed.")
if __name__=='__main__':more()
