import sys, json, csv, random, hashlib, re, yaml
from pathlib import Path
from collections import Counter,defaultdict
import networkx as nx
root=Path(__file__).resolve().parents[1]
sys.path[:0]=[str(root/'src'),str(root/'data/vocab_v1.1')]
from stage3 import b
V=root/'data/vocab_v1.1'
O=root/'data/originals_v1'
D=root/'data/variations_v1'
I=D/'internal'
S=root/'survey_build'
def rows(f):return [json.loads(l) for l in f.read_text().splitlines()]
pool={y['original_id']:dict(y,backup=bool(i)) for i,name in enumerate(['originals','originals_backups']) for y in rows(O/(name+'.jsonl'))}
docs={n:yaml.safe_load((V/(b.slug(n)+'.yaml')).read_text()) for n in b.NAMES}
edges=defaultdict(list)
for n in docs:
 for e in csv.DictReader(open(V/(b.slug(n)+'_swaps.csv'))):
  edges[n,e['slot'],e['from_id'],e['swap_kind']].append(e)
def choices(y,k):
 slot=['recipient','condition'][k//2];r=y['slots'];n=y['domain']
 kind='different_attributes' if k%2 else ('same_attributes' if k==0 else 'wording_check')
 return [e for e in edges[n,slot,r[slot],kind] if b.valid(docs[n]['coherence_rules'],{**r,slot:e['to_id']})]
def match(ys,slot,excluded=set(),limit=4,penalty=None):
 g=nx.DiGraph(); rng=random.Random(42)
 for y in ys:
  i=y['original_id']
  for k in ([0,1] if slot=='recipient' else [2,3]):
   g.add_edge('s',(i,k),capacity=1,weight=0)
   for e in choices(y,k):
    t=e['to_id']
    if (i,k,t) in excluded:continue
    g.add_edge((i,k),t,capacity=1,weight=rng.randrange(1000000)+(penalty or {}).get((i,k,t),0))
    g.add_edge(t,'end',capacity=limit,weight=0)
 flow=nx.max_flow_min_cost(g,'s','end')
 return {q:t for q in g if type(q)==tuple for t,a in flow[q].items() if a}
if __name__=='__main__':
 for n in docs:
  for slot in ['recipient','condition']:
   print(n,slot,[len(match([y for y in pool.values() if y['domain']==n and (all_rows or not y['backup'])],slot)) for all_rows in (False,True)])
from datetime import datetime
def log(*msg):
 text=datetime.now().astimezone().isoformat(timespec='seconds')+' '+' '.join(map(str,msg))
 pass
 with (D/'progress.log').open('a') as f:print(text,file=f)
