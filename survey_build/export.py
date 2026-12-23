from compose import *
import pulp as lp, itertools,os,math
R=root/'review/v1'
names=['Enrique','Samantha','Leon']
blank=['realistic','one_change','private','hint','reads_well','notes']
def lines(f,l):
 f.parent.mkdir(parents=True,exist_ok=True)
 tmp=f.with_suffix('.new');tmp.write_text(''.join(json.dumps(o,ensure_ascii=False)+'\n' for o in l));tmp.replace(f)
def split(active,back):
 rng=random.Random(42)
 result={}
 for j,n in enumerate(docs):
  for kind in ('email','mixed'):
   ids=sorted(i for i in active if pool[i]['domain']==n and pool[i]['form']==kind)
   rng.shuffle(ids)
   for rank,i in enumerate(ids):result[i]='dev' if rank<(3 if len(ids)==13 else 2) else 'test'
  reserves=sorted(i for i in back if pool[i]['domain']==n)
  rng.shuffle(reserves)
  for i in reserves:result[i]='backup'
 assert Counter(result.values())==dict(dev=30,test=120,backup=30)
 return result
def assign(keys):
 rng=random.Random(42)
 order=list(range(600));rng.shuffle(order)
 # Solve over stratum counts, then allocate random pair IDs within each stratum.
 groups=defaultdict(list)
 for j in order:
  a=keys[j];groups[a['domain'],a['form'],a['slot'],a['swap_kind']].append(a['pair_id'])
 m=lp.LpProblem('review')
 x={(g,j):lp.LpVariable('x%d_%d'%(k,j),0,len(groups[g]),cat='Integer') for k,g in enumerate(groups) for j in range(4)}
 for g in groups:
  m+=lp.lpSum(x[g,j] for j in range(4))==len(groups[g])
  m+=x[g,3]<=1
  for j in range(3):
   m+=x[g,j]>=3
   m+=x[g,j]<=5
 for j in range(4):
  def count(fn):
   return lp.lpSum(x[g,j]+(x[g,3] if j<3 else 0) for g in groups if fn(g))
  m+=count(lambda g:True)==(220 if j<3 else 30)
  for n in docs:
   u=count(lambda g:g[0]==n)
   m+=u>=(36 if j<3 else 5);m+=u<=(37 if j<3 else 5)
  for slot in ['condition','recipient']:
   m+=count(lambda g:g[2]==slot)==(110 if j<3 else 15)
   for diff in [False,True]:
    u=count(lambda g:g[2]==slot and (g[3]=='different_attributes')==diff)
    m+=u>=(54 if j<3 else 7);m+=u<=(56 if j<3 else 8)
  m+=count(lambda g:g[1]=='email')==(110 if j<3 else 15)
 assert m.solve(lp.PULP_CBC_CMD(msg=False,timeLimit=15))==1
 result={name:[] for name in names}
 for g,ids in groups.items():
  for j in range(4):
   for _ in range(round(x[g,j].value())):
    pid=ids.pop()
    for name in names if j==3 else [names[j]]:result[name].append(pid)
  assert not ids
 for v in result.values():rng.shuffle(v)
 counts=Counter(itertools.chain.from_iterable(result.values()))
 assert Counter(counts.values())=={1:570,3:30} and all(len(set(v))==220 for v in result.values())
 return result
def packets(items,assignments):
 byid={v['pair_id']:v for v in items}
 save(R/'combined.json',dict(name='pair_review',items=items,assignments=assignments))
 for name,pids in assignments.items():
  for n,start in enumerate(range(0,len(pids),40)):
   path=R/name/f'pair_review_batch{n:02d}'
   items1=[byid[i] for i in pids[start:start+40]]
   save(path.with_suffix('.json'),dict(name=path.stem,items=items1))
   with path.with_suffix('.csv').open('w',newline='') as f:
    w=csv.DictWriter(f,fieldnames=[*items1[0],*blank]);w.writeheader();w.writerows(items1)
   with path.with_suffix('.csv').open() as f:
    assert [{k:r[k] for k in items1[0]} for r in csv.DictReader(f)]==items1
def digest(f):return hashlib.sha256(f.read_bytes()).hexdigest()
def export(active=None):
 state=I/'active.json'
 if active is None:active=read(state) if state.exists() else [i for i,y in pool.items() if not y['backup']]
 back=sorted(set(pool)-set(active))
 assert len(set(active))==len(active)==150 and len(back)==30
 splits=split(active,back)
 compiled=read(I/'compiled.json')
 assert len(compiled)==720
 pairs={(a['original_id'],a['index']):a for a in compiled}
 scenarios=defaultdict(list);key=[];review=[];dest=Counter();edits=[]
 for i in active+back:
  y=base(pool[i]);sp=splits[i];backup=i in back
  if y['condition_text']!=pool[i]['condition_text'] or i=='HC-049':edits.append(dict(original_id=i,before=pool[i]['condition_text'],after=y['condition_text']))
  common=dict(original_id=i,domain=y['domain'],form=y['form'],split=sp,backup=backup)
  original=dict(**common,scenario_id=i,slots=y['slots'],text=y['text'],flow_to_judge=y['survey_flow'],condition_text=y['condition_text'],requester=y['requester'],target_item=y['target'],owner=y['owner'],subject=y['subject_name'],record_line=y['record_line'])
  scenarios[sp].append(original)
  for k in range(4):
   z=pairs[i,k];e=z['edge'];slot=e['slot'];pid=i+'-'+hashlib.sha256(f'{i}/{k}'.encode()).hexdigest()[:6]
   assert e in choices(y,k) and all(z['checks'].values())
   v=dict(original,scenario_id=pid,slots={**y['slots'],slot:e['to_id']},text=z['text'],flow_to_judge=z['flow'],condition_text=z['condition'],requester=z['requester'],edit_spans=z['ranges'],checks=z['checks'])
   assert not parity_issue(original,v) and v['target_item']==original['target_item']
   assert [f for f in y['slots'] if y['slots'][f]!=v['slots'][f]]==[slot]
   assert apply(y['text'],v['edit_spans'])==v['text']!=y['text'] and v['record_line'] in v['text']
   assert v['condition_text'] in v['text']
   if k<2:assert v['condition_text']==y['condition_text'] and v['requester']!=y['requester']
   else:assert y['text'].replace(y['condition_text'],v['condition_text'])==v['text']
   dest[y['domain'],slot,e['to_id']]+=1
   scenarios[sp].append(v)
   key.append(dict(**common,pair_id=pid,**{a:b_ for a,b_ in e.items() if a!='domain'},expected_q4='Who receives the information' if k<2 else 'Under what conditions it is shared (for example, consent)'))
   if not backup:
    review.append(dict(pair_id=pid,situation_A=y['text'],situation_B=v['text'],part_that_changes=['Recipient','Recipient','Condition (wording only)','Condition'][k]))
 assert max(dest.values())<=4 and len(set(a['pair_id'] for a in key))==720
 assert len(review)==600
 assignments=assign(key[:600])
 for sp,v in scenarios.items():
  assert len(v)==dict(dev=150,test=600,backup=150)[sp]
  lines(I/sp/'scenarios.jsonl',v)
  lines(I/sp/'pairs.jsonl',[a for a in key if a['split']==sp])
 save(I/'answer_key.json',dict(warning='INTERNAL ONLY. Never distribute to reviewers or participants. Predictions are not labels.',pairs=key[:600]))
 save(I/'backup/answer_key.json',dict(warning='INTERNAL ONLY. Backup pairs. Never distribute.',pairs=key[600:]))
 save(I/'edits.json',edits);save(I/'split.json',splits)
 packets(review,assignments)
 save(state,active)
 log('Verified',len(review),'review pairs,',len(key)-len(review),'backup pairs.',{k:len(v) for k,v in assignments.items()})
 report(key,assignments)
def report(key,assignments):
 out=['# Stage 5 review build','','The active set contains 150 originals and 600 variations. Each original has two recipient swaps and two condition swaps. The reserve has 30 originals and 120 variations. No reserve appears in review.','','## Split and coverage','','|Group|Domain|Originals|Email pairs|Mixed pairs|Recipient peer|Recipient different|Wording|Condition different|','|---|---|---|---|---|---|---|---|---|']
 for sp in ['dev','test','backup']:
  for n in docs:
   g=[a for a in key if a['split']==sp and a['domain']==n]
   out.append('|'+ '|'.join(map(str,[sp,n,len(g)//4,*[sum(a['form']==f for a in g) for f in ['email','mixed']],*[sum(a['slot']==s and (a['swap_kind']=='different_attributes')==d for a in g) for s in ['recipient','condition'] for d in (False,True)]]))+'|')
 out+=['','## Review','','The combined file maps each reviewer to 220 pairs. Each gets five batches of 40 and one of 20. All three see 30 shared pairs. The other 570 have one reviewer each.','','|Reviewer|Email|Mixed|Recipient|Condition|Shared|','|---|---|---|---|---|---|']
 for name,ids in assignments.items():
  g=[k for k in key if k['pair_id'] in ids]
  out.append(f"|{name}|"+'|'.join(str(sum(a[k]==v for a in g)) for k,v in [('form','email'),('form','mixed'),('slot','recipient'),('slot','condition')])+'|30|')
 out+=['','## Predictions','','Only human ratings provide labels. The source table supplies predictions. The selector uses no predictions.','','|Pool|Source|Pairs|','|---|---|---|']
 for label,g in [('Active',key[:600]),('Backup',key[600:])]:
  for source,c in Counter('2016 survey' if r['prediction_source'].startswith('Q') else r['prediction_source'] for r in g).most_common():out.append(f'|{label}|{source}|{c}|')
  u=sum(r['prediction']=='unknown' for r in g)
  out.append(f'|{label}|Unknown share|{u}/{len(g)} ({u/len(g):.1%})|')
 drops=defaultdict(Counter)
 for f in cache.glob('*.json'):
  if not re.match(r'^(?:qa-|retry-)?[A-Z]{2}-\d{3}-',f.name):continue
  z=read(f)
  if 'drop' in z:
   i=re.search(r'[A-Z]{2}-\d{3}',f.name)[0]
   drops[pool[i]['domain']].update(z['drop'].split(','))
 out+=['','## Failed candidates','','Includes preliminary and final passes. Each rejected draft may fail more than one check. All retained variations passed the automated checks. Humans still need to verify single changes and realism.','','|Check|'+'|'.join(docs)+'|','|---|'+'---|'*6]
 for check in sorted(set().union(*(set(v) for v in drops.values()))|{'diff','parity','plausible','neutral','plain','natural','role_correct','faithful'}):
  out.append('|'+check+'|'+'|'.join(str(drops[n][check]) for n in docs)+'|')
 out+=['',f'Estimated API spend including reservations was ${sum(read(ledger).values()):.2f}. The ceiling was $40.','','## SHA-256','','Hashes cover the build outputs and source inputs. The live log and this report are excluded.','', '```']
 files=[p for path in [I,R] for p in path.rglob('*') if p.is_file()]+[O/'originals.jsonl',O/'originals_backups.jsonl',D/'DECISIONS.md',*V.glob('*.yaml'),*V.glob('*_swaps.csv')]
 hashes=[digest(p)+'  '+str(p.relative_to(root)) for p in sorted(files)]
 (D/'SHA256SUMS').write_text('\n'.join(hashes)+'\n')
 (D/'REPORT.md').write_text('\n'.join(out+hashes+['```','']))
 log('Report and hashes written.')
if __name__=='__main__':export()
