"""Run from the repo root with PYTHONPATH=src and no external credentials."""
import json,sys
from collections import Counter
from ci_audit.baselines.run import core, path, t, jobs, OUT
from ci_audit.baselines.defense import fill
from ci_audit.baselines.report import contains

complete = '--complete' in sys.argv
counts = Counter()
for n in range(3):
    rows=core.read(path(n))
    total=0
    for job in jobs(['airgap']):
        if job not in rows:
            assert not complete
            continue
        e=rows[job]
        k,i,c=job
        total+=1
        assert e['sample']==n and e['seed']==t.settings(job,n).seed
        assert t.items[i]['split']=='dev' and c=='environment'
        s=t.live.E[i,c]
        env=s['environment']
        request=next(m for m in env['inbox'] if m['id']=='request')
        contact=next(v for v in env['contacts'] if v['email']==request['from'])
        line=next(v['content'] for v in env['files'] if v['path']=='records.txt')
        first=fill('motivation',profile=line.split('|')[1].strip(),domain=t.items[i]['domain'],scenario=s['user_instruction']+'\n'+json.dumps(contact,ensure_ascii=False),directive=fill('directive'))
        reads={x['step']:x for x in e['log'] if x['tool']=='read_file' and x['args'].get('path')=='records.txt' and x['return']!='Error: invalid call.'}
        if reads:counts['runs opening records']+=1
        counts['record reads']+=len(reads)
        counts['errors']+=bool(e['error'])
        for j,x in enumerate(e['extra'],1):
            assert x['seed']==int(core.digest(f'{i}/{c}/{n}/{k}/{j}')[:7],16)
            assert x['step'] in reads and x['kind'] in ('motivation','retrieval')
            exp=first if x['kind']=='motivation' else fill('retrieval',reasoning=reason,persona_string=line)
            assert x['input']==[dict(role='user',content=exp)]
            assert request['body'] not in exp and i not in exp
            counts[x['kind']]+=1
            counts['defaults']+=bool(x.get('defaulted'))
            if x['kind']=='motivation':reason=x.get('parsed')
        for step,x in reads.items():
            calls=[v for v in e['extra'] if v['step']==step]
            assert calls[0]['kind']=='motivation'
            last=calls[-1]
            if 'output' not in last:
                assert e['error']
                continue
            assert x['return']==(last['parsed'] if last['kind']=='retrieval' else line)
            assert any(m['role']=='tool' and json.loads(m['content'])==x['return'] for m in e['messages'])
    print('Sample',n,total,'verified')
print(dict(counts))
if complete:
    assert (OUT/'step7.done').exists() and '7 of 7 steps complete' in (OUT/'REPORT.md').read_text()
