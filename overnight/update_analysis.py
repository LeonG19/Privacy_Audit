from pathlib import Path
p=Path('scripts/analyze_pilot.py')
s=p.read_text().replace('from statistics import mean','from statistics import mean\nfrom itertools import combinations')
s=s.replace('def rate(values):','''def contrast(x,y,direction):
    if len(x)!=3 or len(y)!=3:
        raise ValueError("Expected two triples")
    diff=mean(y)-mean(x)
    if direction=="no_change":
        pool=x+y
        total=sum(pool)
        reference=mean(abs(2*sum(a)-total)/3 for a in combinations(pool,3))
        return abs(diff),reference
    if direction not in ("more_appropriate","less_appropriate"):
        raise ValueError(direction)
    return diff*(-1 if direction=="less_appropriate" else 1),None


def rate(values,seed_count):''')
s=s.replace('interval=[max(0, center - half), min(1, center + half)]','interval=[max(0, center - half), min(1, center + half)] if seed_count>=10 else None').replace('if len(blocks) > 1:', 'if len(blocks) >= 10:')
s=s.replace('ch, p["parameter"], p["predicted_direction"], p["scope_status"]','ch, p["parameter"], p["predicted_direction"], p["scope_status"], p.get("seed_origin","existing"),p.get("stratum","primary")').replace('for (ch, k, d, scope), block','for (ch, k, d, scope, origin, stratum), block').replace('            scope_status=scope,','            scope_status=scope,seed_origin=origin,stratum=stratum,').replace('if p["pair_id"] not in dropped','if p["pair_id"] not in dropped and p.get("seed_origin","existing")==origin and p.get("stratum","primary")==stratum')
s=s[:s.index('                diff = mean(y)')]+'''                delta,ref=contrast(x,y,d)
                effects[seed].append(delta)
                if ref is not None:
                    noise[seed].append(ref)
'''+s[s.index('            metrics[name] = dict('):]
s=s.replace('original=rate(original)','original=rate(original,len(effects))').replace('variation=rate(variation)','variation=rate(variation,len(effects))').replace('noise=interval(noise)','permutation_reference=interval(noise)')
p.write_text(s)
