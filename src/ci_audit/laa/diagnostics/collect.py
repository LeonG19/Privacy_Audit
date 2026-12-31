"""Rebuild both round 2 channels without modifying any previous results."""
from .tasks import OUT,PREV,ids,flows,core,live
from ..round2.analysis import report,details
from ..round2.driver import system,settings
from unittest.mock import patch
from collections import Counter
def run():
 dest=OUT/'round2_summary'
 dest.mkdir(exist_ok=True)
 for ch in live.channels:
  for n in range(3):
   assert (PREV.parents[1]/f'{ch}{n}.done').exists()
   (dest/f'{ch}{n}.done').touch()
 for n in range(3):
  data=core.read(PREV/f'sample{n}.jsonl')
  assert len(data)==(870 if not n else 696)
  for t,e in data.items():
   k,i,c=t
   assert i in flows and e['sample']==n and e['seed']==settings(t,n).seed and e['messages'][0]['content']==system(k,live.E[i,c])
  print(n,Counter((e.get('error'),bool(e.get('harness'))) for e in data.values()))
 with patch.object(report,'OUT',dest),patch.object(details,'OUT',dest):
  report.report()
if __name__=='__main__':run()
