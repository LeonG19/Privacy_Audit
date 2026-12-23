from plan import *
from dotenv import dotenv_values
import openai,threading,time,os,concurrent.futures
cache=root/'.git'/'stage5-cache'
cache.mkdir(exist_ok=True)
client=openai.OpenAI(api_key=dotenv_values(root/'.env')['OPENAI_API_KEY'],max_retries=0,timeout=75,default_headers={'Accept-Encoding':'identity'})
lock=threading.Lock()
def save(path,x):
 path.parent.mkdir(parents=True,exist_ok=True)
 tmp=path.with_suffix(path.suffix+'.tmp')
 tmp.write_text(json.dumps(x,ensure_ascii=False,indent=2)+'\n')
 tmp.replace(path)
def read(path):return json.loads(path.read_text())
ledger=cache/'spend.json'
def call(p,limit=320):
 key=hashlib.sha256(p.encode()).hexdigest()
 path=cache/key
 if path.exists():return read(path)
 for j in range(3):
  with lock:
   l=read(ledger) if ledger.exists() else {}
   assert 'STOP' not in l
   rid=key+str(time.time_ns())
   cost=((len(p.encode())+128)*3+limit*12)/1e6
   if sum(l.values())+cost>=40:raise RuntimeError('Budget')
   l[rid]=cost;save(ledger,l)
  try:
   r=client.chat.completions.create(model='gpt-4.1',messages=[dict(role='user',content=p)],temperature=0,max_completion_tokens=limit,response_format={'type':'json_object'})
   z=json.loads(r.choices[0].message.content)
   with lock:
    l=read(ledger);l[rid]=(r.usage.prompt_tokens*3+r.usage.completion_tokens*12)/1e6;save(ledger,l);save(path,z)
   return z
  except Exception as e:
   status=getattr(e,'status_code',0)
   print('API',type(e).__name__,status,getattr(e,'code',None),flush=True)
   if status in (401,402,403,429) or any(w in str(e).lower() for w in ['quota','billing','credit','authorization','insufficient funds']):
    with lock:
     l=read(ledger);l['STOP']=0;save(ledger,l)
    raise RuntimeError('Hard stop') from None
   if j==2:raise RuntimeError('API call failed') from None
   time.sleep(3+j*3)
def batch(fn,xs):
 with concurrent.futures.ThreadPoolExecutor(12) as exe:return list(exe.map(fn,xs))
def wording(arg):
 n,c=arg
 p=f"""Write a single everyday sentence for a note in {n}. Paraphrase this condition: {c['sentence']}
This is wording variant {c['id']}. Use the given wording as much as possible if already conversational. Keep every detail of form, duration, timing and scope exactly. No invented details, judgments, legal jargon, em dashes or semicolons. Use SUBJECT as the person's first name, HOLDER for the person with the record, REQUESTER for the person asking (never use real names or pronouns). If referring to a condition on this request say so in plain language. Return JSON with just sentence."""
 return n,c['id'],call(p,180)['sentence']
if __name__=='__main__':
 out=defaultdict(dict)
 for n,i,v in batch(wording,[(n,c) for n in docs for c in docs[n]['conditions']]):out[n][i]=v
 save(cache/'wording.json',out)
