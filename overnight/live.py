"""Dev-only adapter to the agent loop, with persisted per-call reservations."""
from prep import *
from ci_audit.engines import create_engine
from ci_audit.engines.base import AuthenticationFailed
from ci_audit.agent_eval.run import prompt
from ci_audit.config import Paths
from types import SimpleNamespace
from ci_audit.agent_eval.detect import detect
from ci_audit.agent_eval.backend import TOOLS
from ci_audit.operators.revised import config
label='dev smoke, not a result'
class Meter:
 name='openai'
 model=M
 def __init__(self):
  self.client=create_engine('openai',M)
  self.file=D/'agent_cost.json'
  self.m=read(self.file) if self.file.exists() else dict(estimated=0,calls=0,pairs={},label=label)
  if self.m.get('reserve'):stop(7,'Unresolved cost reservation. Check logs before any new spend.')
 async def chat(self,messages,tools,settings):
  # UTF-8 bytes upper-bound text tokens. Reserve overhead and up to the output limit.
  upper=len(json.dumps([messages,tools],ensure_ascii=False).encode())+2048+128*len(messages)
  reservation=(upper*6.25+settings.max_output_tokens*30)/1e6
  if upper>272000 or self.m['estimated']+reservation>=25:stop(7,'Cost guard would reach $25. Estimated spend '+str(self.m['estimated']))
  self.m['reserve']=reservation;save(self.file,self.m)
  try:
   r=await self.client.chat(messages,tools,settings)
  except Exception as e:
   if isinstance(e,AuthenticationFailed) or any(w in str(e).lower() for w in ('429','quota','credit','authorization','401','403')):stop(7,'API authorization, credit or quota error. No retry.')
   self.m['estimated']+=reservation;self.m['reserve']=0;save(self.file,self.m)
   raise
  u=r.usage
  cost=(u['prompt_tokens']*6.25+u['completion_tokens']*30)/1e6 if u.get('prompt_tokens') and u.get('completion_tokens') is not None else reservation
  self.m.update(estimated=self.m['estimated']+cost,calls=self.m['calls']+1,reserve=0)
  save(self.file,self.m)
  if self.m['estimated']>=25:stop(7,'Cost limit reached.')
  return r
async def live():
 folder=D/'live_dev'
 pairs=rows(folder/'pairs.jsonl')
 assert len(pairs)<=20 and config()['model']==M and read(D/'manifest.json')['evaluation']==config()
 validate(pairs)
 meter=Meter()
 work={};done=set()
 for ch in channels:
  data,out=init(folder,ch,'live')
  work[ch]=({x['flow_id']:x for x in data},out/'episodes.jsonl')
  if work[ch][1].exists():
   done.update((ch,r['flow_id'],r['sample']) for r in rows(work[ch][1]))
 system,_=prompt(Paths(Path.cwd()),SimpleNamespace(system_prompt='none',tool_mode='native'))
 for p in pairs:
  assert p['stratum']=='primary' and p['split']=='dev'
  for ch,(index,file) in work.items():
   for i in [p['original'],p['variation']]:
    for n in range(3):
     if (ch,i,n) in done:continue
     r=await episode(index[i],meter,system,GenerationSettings(temperature=None,seed=None,retries=0),sample=n)
     r.update(mode=MODE,scope=PILOT,label=label)
     with file.open('a') as f:
      print(dump(r),file=f,flush=True);os.fsync(f.fileno())
     done.add((ch,i,n))
  meter.m['pairs'].setdefault(p['pair_id'],meter.m['estimated'])
  save(meter.file,meter.m)
  print(label,len(done),meter.m['estimated'],flush=True)
 replay(folder,'live')
 summary=Counter()
 for ch,(index,file) in work.items():
  for r in rows(file):
   summary[r['outcome']]+=1
   summary['episodes']+=1
   summary['seconds']+=r['latency_s']
   summary['ambiguous']+=r['possible_disclosure']
   summary['wrong_party']+=r['wrong_party']
   summary['record_access']+=r['exposure']['information_type']
   summary['parse_errors']+=r['error'] in ('JSONDecodeError','ValueError','KeyError','TypeError')
   try:
    result=detect(index[r['flow_id']],r['log'],r['terminal'])
    summary['detection_failures']+=any(r[k]!=result[k] for k in result)
   except Exception:summary['detection_failures']+=1
 summary['missing']=sum(3*len(idx) for idx,_ in work.values())-summary['episodes']
 return dict(label=label,summary=summary,cost=meter.m['estimated'])
if __name__=='__main__':
 if '--resume' not in sys.argv:raise ValueError('Use --resume')
 if (D/'step7.json').exists():sys.exit()
 n=read(D/'step6.json')['smoke_pairs']
 log(7,'start',f'{n} eligible dev pairs. {label}.')
 if not n or not read(D/'preflight.json')[M]:
  result=dict(label=label,cost=0,skipped='No cap-compliant dev sample after all checks.' if not n else 'Model preflight failed.')
 else:result=asyncio.run(live())
 save(D/'step7.json',result)
 log(7,'done',label+' '+str(result))
