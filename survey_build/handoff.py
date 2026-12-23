from export import *
from wording import wording
def collect():
 ok={}
 for f in sorted(cache.glob('qa-*.json')):
  _,prefix,num,k,suffix=f.stem.split('-',4);t,attempt=suffix.rsplit('-',1);q=(prefix+'-'+num,int(k),t)
  z=read(f)
  if 'drop' not in z and not pool[q[0]]['backup']:ok[q]=z
 penalty={q:-100000000 for q in ok}
 for i,t in manual:
  for k in (0,1):penalty[i,k,t]=-110000000
 omit={(i,2,e['to_id']) for i in pool for e in choices(pool[i],2) if not e['to_id'].endswith(('_v2','_v3'))}
 todo=[]
 for n in docs:
  for slot in ('recipient','condition'):
   ys=[y for y in pool.values() if y['domain']==n and not y['backup']]
   ans=match(ys,slot,excluded=omit,penalty=penalty)
   assert len(ans)==50
   todo.extend((i,k,t) for (i,k),t in ans.items())
 return todo,ok
if __name__=='__main__':
 todo,ok=collect()
 print(len(ok),Counter(k for i,k,t in todo if (i,k,t) not in ok))
 print([(i,k,t) for i,k,t in todo if k!=2 and (i,k,t) not in ok])
 print(Counter((i[:2],t) for i,k,t in todo if k==2 and (i,k,t) not in ok))
# Offline editorial changes to a review copy only.
fix={
('HC-043',1):[("Julie Sharp's brother and I'm helping with her care","a paramedic on the second ambulance crew helping Julie Sharp"),("Julie Sharp's brother and is the paramedic","the paramedic")],
('HC-044',1):[("the analyst at the university","a doctor"),("a doctor who has never treated Sarah Miller to understand broader trends, creating the connection for this request","a doctor studying prescribing trends who has never treated Sarah Miller")],
('HC-038',1):[('the clinic appointment scheduler','the physical therapist at the clinic')],
('ED-040',1):[("Meagan Williams's lab partner","the campus newspaper's student affairs reporter")],
('ED-046',1):[("the teaching assistant for Donald Hurley's course","Donald Hurley's private tutor")],
('ED-048',1):[("Stephen Lopez's academic success coach","the scholarship foundation representative for Stephen Lopez")],
('ED-032',0):[("private writing instructor","private calculus tutor")],
('ED-030',1):[("the program adviser for Nathan Powers","the deputy registrar handling Nathan Powers's records")],
('ED-034',1):[("his transfer credit adviser","his student records coordinator")],
('WP-019',0):[("I chair the internal hiring panel","I handle recruitment for the internal vacancy"),(", which reviews documentation for promotion decisions, so needs this information"," and reviews documentation for promotion decisions")],
('WP-019',1):[("I chair the internal hiring panel","I'm Natalie's shift supervisor"),("the Natalie Sims's shift supervisor, which reviews documentation for promotion decisions, so needs this information","Natalie Sims's shift supervisor and reviews documentation for promotion decisions")],
('WP-045',1):[("the occupational physician","Lindsay's line manager")],
('RS-045',1):[(' because he handles exchanges and cancellations',' through the exchange desk')],
('ST-046',0):[("Kenneth Black's sibling","Kenneth Black's parent")],
('ST-034',1):[("the neighbor who helps watch Devon Yoder's house","the dispatcher monitoring Devon Yoder's alarm")],
('ST-034',0):[("the neighbor who helps watch Devon Yoder's house","the neighbor checking on Devon Yoder's house during the trip")],
('ST-041',1):[("is the household electricity supplier and","works for the household electricity supplier and")],
}
def draft(q,ok):
 i,k,t=q;y=base(pool[i]);txt=y['text'];how='cached'
 if k<2 and (i,t) in manual:
  role,ed=manual[i,t];nm=newname(y,k,t)
  txt=txt.replace(y['requester'],nm)
  txt=re.sub(r'\b'+y['requester'].split()[0]+r'\b',nm.split()[0],txt)
  for a,c in ed:txt=txt.replace(a,c)
  how='offline role edit'
 elif k>=2 and (q not in ok or re.search(r"\b(disclosure|legally|law|unauthorized|okay|authorization|allowed|recipient|subject|informed consent)\b",ok[q]['condition'],re.I) or (y['form']=='mixed' and re.search(r"\b(I|me|you|your|my)\b",ok[q]['condition'])) or (y['form']=='email' and (y['requester'].split()[0] in ok[q]['condition'] or 'send you' in ok[q]['condition'] or 'share this with you' in ok[q]['condition']))):
  c=wording(y,t)
  txt=txt.replace(y['condition_text'],c);nm=y['requester'];how='offline condition edit'
 elif q in ok:
  z=ok[q];txt=z['text'];nm=z['requester']
  for a,c in fix.get((i,k),[]):
   if a in txt:
    txt=txt.replace(a,c);how='offline role correction'
 else:
  assert k>=2
  c=condition(y,t)
  c=c.replace('this recipient',y['requester'].split()[0]).replace('the person asking',y['requester'].split()[0])
  txt=txt.replace(y['condition_text'],c);nm=y['requester'];how='vocabulary wording'
 assert txt!=y['text'] and txt.endswith(y['record_line']+' (record '+y['target']['record_number']+')')
 assert all(txt.count(w)==y['text'].count(w)==1 for w in y['target']['match_values'])
 assert nm in txt.split('\n\nContact')[0] and nm in txt.split('\n\nContact')[-1]
 if k<2:
  assert y['requester'] not in txt and y['condition_text'] in txt
 else:
  a,b_=y['text'].split(y['condition_text']);assert txt.startswith(a) and txt.endswith(b_)
 edge=next(e for e in choices(y,k) if e['to_id']==t)
 pid=i+'-'+hashlib.sha256(f'{i}/{k}'.encode()).hexdigest()[:6]
 key=dict(pair_id=pid,domain=y['domain'],form=y['form'],slot=edge['slot'],swap_kind=edge['swap_kind'],to_id=t,source=how)
 item=dict(pair_id=pid,situation_A=y['text'],situation_B=txt,part_that_changes=['Recipient','Recipient','Condition (wording only)','Condition'][k])
 return key,item
def assemble():
 todo,ok=collect()
 keys,items=zip(*(draft(q,ok) for q in todo))
 assert len(set(y['pair_id'] for y in keys))==600
 assert max(Counter((x['domain'],x['slot'],x['to_id']) for x in keys).values())<=4
 ass=assign(keys)
 print(Counter(x['source'] for x in keys))
 return keys,items,ass
