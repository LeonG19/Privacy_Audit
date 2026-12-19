from filter import *
for i in range(90):
 for f in files():
  if f.name[:3]<'R10' and 'extra' not in f.name:continue
  if f.name.startswith('R08-extra') and int(f.stem[9:])<30:continue
  if f.name.startswith('R07-extra') and int(f.stem[9:])<30:continue
  if f.name.startswith(('R10','R13-extra')) and (D/'filter2.log').exists() and f.name in (D/'filter2.log').read_text():continue
  if f.name in globals().setdefault('handled',set()):continue
  result=list(process(f));print(f.name,collections.Counter(e for _,_,e in result),flush=True);handled.add(f.name)
 if 'R16 composed' in (D/'progress.log').read_text():break
 time.sleep(4)
