"""Course experiment. Literal equality fragment. No paper's performance data are imported."""
from itertools import product
from collections import Counter
import csv
NAMES=('engineer','F2','read','wave','qualified','remote','managed')
RULES=(('PERMIT',dict(engineer=1,F2=1,read=1)),('DENY',dict(wave=1,qualified=0)),('DENY',dict(remote=1,managed=0)))
def one(x,rule):
    """Liu et al., section 5.2: presence first, then compare."""
    effect,want=rule
    if not want.keys()<=x.keys():return 'UNKNOWN'
    return effect if all(x[k]==v for k,v in want.items()) else 'UNSATISFY'
def paper(x):
    """Algorithm 2: choose deny priority in conflict_handle, UNKNOWN if no effect."""
    v=[one(x,r) for r in RULES]
    return 'DENY' if 'DENY' in v else ('PERMIT' if 'PERMIT' in v else 'UNKNOWN')
def selective(x):
    """Return enforcement decision and sufficient pending fields for this fragment."""
    if any(k not in NAMES or type(v)!=int or v not in (0,1) for k,v in x.items()):
        return 'DENY','schema'
    need=set()
    for effect,want in RULES:
        contradicted=any(x[k]!=v for k,v in want.items() if k in x)
        if contradicted:
            if effect=='PERMIT':return 'DENY','outside'
            continue
        absent=want.keys()-x.keys()
        if effect=='DENY' and not absent:return 'DENY','prohibited'
        need.update(absent)
    return ('WAIT','+'.join(sorted(need))) if need else ('PERMIT','')
def truth(t):
    # Independently stated business requirement. No reference to RULES or selective.
    e,f,r,w,q,n,m=t
    return bool(e and f and r and (not w or q) and (not n or m))
def completions(t):
    return product(*[([0,1] if i is None else [i]) for i in t])
def decide_all(t):
    vals=[truth(s) for s in completions(t)]
    return 'PERMIT' if all(vals) else ('WAIT' if any(vals) else 'DENY')
def export(path):
    rows=[]; counts=Counter(); examples=0
    for t in product([0,1,None],repeat=7):
        x={k:v for k,v in zip(NAMES,t) if v is not None}
        ref=decide_all(t); orig=paper(x)
        sel,missing=selective(x)
        strict=orig if len(x)==7 else 'STOP'
        if sel!=ref:raise ValueError(t)
        codes=[one(x,r) for r in RULES]
        rows.append([*('?' if i is None else i for i in t),*codes,orig,strict,sel,missing,ref])
        counts[(ref,orig)]+=1
        examples+=2**t.count(None)
    with open(path/'matrix.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow([*NAMES,'P','D1','D2','paper','all_fields','selective','need_or_reason','reference']);w.writerows(rows)
    with open(path/'metrics.csv','w',newline='') as f:
        w=csv.writer(f);w.writerow(['method','permit','unsafe_permit','safe_blocked','complete_disagreements'])
        for idx in [10,11,12]:
            data=[['paper','all_fields','selective'][idx-10],sum(a[idx]=='PERMIT' for a in rows),sum(a[idx]=='PERMIT' and a[-1]!='PERMIT' for a in rows),sum(a[idx]!='PERMIT' and a[-1]=='PERMIT' for a in rows),sum('?' not in a[:7] and (a[idx]=='PERMIT')!=(a[-1]=='PERMIT') for a in rows)]
            print(data);w.writerow(data)
    print('cases',len(rows),'completion visits',examples,'(ref,paper)',counts)
