"""Verify a post-hoc disclosure witness using Python standard library only.
No optimizer, no finite_claims Engine. Integers throughout. Input validation is
shared with the proposer; endpoint and lower-bound arithmetic are independent.
"""
import argparse, csv, json, hashlib
from collections import Counter
from itertools import product, combinations
from functools import lru_cache
from pathlib import Path

MODES=('states','states_and_unresolved_endpoints')
def require(ok,msg):
    if not ok: raise ValueError(msg)
def read_csv(path):
    with open(path,newline='',encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def dump(x):return json.dumps(x,sort_keys=True,ensure_ascii=False,separators=(',',':'))
def fingerprint(spec,ref,init,cost,mode):
    return hashlib.sha256(dump([spec,ref,init,cost,mode]).encode()).hexdigest()
def validate(spec,ref,init,cost,mode):
    f=spec['fields']; c=spec['claims']; n=len(f)
    require(1<=n<=8 and len(set(f))==n and all(isinstance(x,str) and x.strip() for x in f),'unique 1–8 binary fields')
    require(not (set(f)&{'unit_id','source_locator'}),'reserved field names')
    require(all(isinstance(spec.get(k),str) and spec[k].strip() for k in ('cohort','unit','assumptions')),'scope metadata required')
    keys=set(map(''.join,product('01',repeat=n)))
    require(c and len({x['id'] for x in c})==len(c),'unique nonempty claims')
    for x in c:
        require(isinstance(x['id'],str) and x['id'].strip() and isinstance(x.get('claim'),str) and x['claim'].strip() and set(x['table'])==keys and all(type(v)==int for v in x['table'].values()) and type(x.get('offset',0))==int,'invalid truth table')
    require(mode in MODES,'unknown mode')
    require(set(cost)=={'fields','row'} and set(cost['fields'])==set(f) and all(type(x)==int and x>=0 for x in [*cost['fields'].values(),cost['row']]) and any([*cost['fields'].values(),cost['row']]),'nonnegative integer costs, not all zero')
    require(len(ref)==len(init)>0 and len({r['unit_id'] for r in ref})==len(ref),'unique row IDs and matching nonempty registers')
    for r,p in zip(ref,init):
        require(r['unit_id']==p['unit_id'] and r['source_locator']==p['source_locator'] and r['unit_id'].strip() and r['source_locator'].strip(),'row identities and source locators must match in order')
        require(all(r[k] in ('0','1','?') and p[k] in ('0','1','?') and (p[k]=='?' or p[k]==r[k]) for k in f),'initial cannot contradict or resolve reference unknown')
        for k in f:
            for x in (r,p):
                if k+'_examined' in x:require(x[k+'_examined'] in ('0','1') and (x[k+'_examined']=='1' or x[k]=='?'),'invalid examined flag')
            if k+'_examined' in r:require(r[k+'_examined']=='1','reference must be examined; ambiguous answers may remain')
    return f,c,[tuple(r[k] for k in f) for r in ref],[tuple(r[k] for k in f) for r in init]

def state(t,C):return ['TRUE' if t[j]>0 else 'FALSE' if t[C+j]<=0 else 'UNRESOLVED' for j in range(C)]
def rhs_for(t0,tstar,C,mode):
    req={}
    for j,s in enumerate(state(tstar,C)):
        if s=='TRUE':req[j]=max(0,1-t0[j])
        elif s=='FALSE':req[C+j]=max(0,t0[C+j])
        elif mode==MODES[1]:req[j]=tstar[j]-t0[j];req[C+j]=t0[C+j]-tstar[C+j]
    return {j:v for j,v in req.items() if v>0}

def verify(spec,ref,init,cert):
    mode,cost=cert['mode'],cert['cost']; f,c,raw,base=validate(spec,ref,init,cost,mode); C=len(c)
    require(cert['input_sha256']==fingerprint(spec,ref,init,cost,mode),'input digest mismatch')
    keys=tuple(map(''.join,product('01',repeat=len(f))))
    @lru_cache(None)
    def ends(p):
        compatible=[k for k in keys if all(a=='?' or a==b for a,b in zip(p,k))]
        vals=[[x['table'][k] for k in compatible] for x in c]
        return tuple(min(v) for v in vals)+tuple(max(v) for v in vals)
    def totals(patterns):
        t=[x.get('offset',0) for x in c]*2
        for p,n in Counter(patterns).items():
            for j,v in enumerate(ends(p)):t[j]+=n*v
        return t
    t0,tstar=totals(base),totals(raw); target=state(tstar,C); req=rhs_for(t0,tstar,C,mode)
    p=[list(x) for x in base]; seen=set(); rows=set(); weight=0
    for w in cert['witness']:
        i,j=w['row'],f.index(w['field']); require(type(i)==int and 0<=i<len(raw),'bad row index')
        require(w['unit_id']==ref[i]['unit_id'] and w['source_locator']==ref[i]['source_locator'],'locator mismatch')
        require((i,j) not in seen and base[i][j]=='?' and raw[i][j] in '01' and w['value']==raw[i][j],'duplicate or inadmissible witness value')
        seen.add((i,j));rows.add(i);p[i][j]=raw[i][j];weight+=cost['fields'][f[j]]
    val=weight+cost['row']*len(rows); t=totals(map(tuple,p));require(state(t,C)==target,'witness changes reference state')
    if mode==MODES[1]:require(all((t[j],t[C+j])==(tstar[j],tstar[C+j]) for j,s in enumerate(target) if s=='UNRESOLVED'),'unresolved endpoint mismatch')
    d=cert['dual'];den=d['denominator']; y={int(k):v for k,v in d['multipliers'].items()}
    require(type(den)==int and den>0 and len(y)==len(d['multipliers']) and all(k in req and type(v)==int and v>=0 for k,v in y.items()),'invalid rational multipliers')
    lb=sum(y[j]*req[j] for j in y)
    for (p0,pr),n in Counter(zip(base,raw)).items():
        eligible=[j for j in range(len(f)) if p0[j]=='?' and pr[j] in '01']; z=ends(p0); candidates=[]
        for k in range(len(eligible)+1):
            for js in combinations(eligible,k):
                q=tuple(pr[j] if j in js else p0[j] for j in range(len(f))); e=ends(q)
                gain={j:(e[j]-z[j] if j<C else z[j]-e[j]) for j in y}
                v=sum(cost['fields'][f[j]] for j in js)+cost['row']*bool(js)
                candidates.append(v*den-sum(y[j]*gain[j] for j in y))
        lb+=n*min(candidates)
    lower=max(0,-((-lb)//den));require(lower<=val,'invalid lower bound')
    report={'objective_upper':val,'objective_lower':lower,'exact_minimum':lower==val,'witness_values':len(seen),'witness_rows':len(rows),'lower_numerator':lb,'lower_denominator':den,'claim_states':[{'id':x['id'],'state':target[j],'lower':t[j],'upper':t[C+j],'reference_lower':tstar[j],'reference_upper':tstar[C+j]} for j,x in enumerate(c)]}
    require(cert['report']==report,'reported certificate quantities mismatch')
    return report

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('spec');p.add_argument('reference');p.add_argument('initial');p.add_argument('certificate');a=p.parse_args(); print(json.dumps(verify(json.loads(Path(a.spec).read_text()),read_csv(a.reference),read_csv(a.initial),json.loads(Path(a.certificate).read_text())),indent=2))
if __name__=='__main__':main()
