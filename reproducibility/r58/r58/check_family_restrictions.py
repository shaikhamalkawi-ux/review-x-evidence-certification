#!/usr/bin/env python3
"""Independent counting/exclusion audit for the pinned R57 optimum families.
Uses coefficient counting and explicit local completion tables; no family verifier import.
No source rows or identifiers are written. Source projection is separately replayed.
"""
import argparse, csv, hashlib, io, itertools, json, zipfile
from collections import Counter, defaultdict
from functools import lru_cache
from pathlib import Path
from math import prod

def check(b,msg):
    if not b: raise ValueError(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
@lru_cache(None)
def coeff(n,q):
    if not 0<=q<=n:return 0
    a=[1]+[0]*q
    for i in range(n):
        for j in range(min(i+1,q),0,-1):a[j]+=a[j-1]
    return a[q]
def audit_family(base,classes,available,forbidden):
    # classes consist of mutually disjoint options (a single cell or a coupled pair).
    check(base<=available and forbidden<=available,'invalid coordinates')
    check(all(u<=available and u and not u&base for opts,q in classes for u in opts),'invalid option')
    cells=[x for opts,q in classes for u in opts for x in u]
    check(len(cells)==len(set(cells)),'overlapping options')
    if base & forbidden:return 0,None
    chosen=set(base);count=1
    for opts,q in classes:
        eligible=[u for u in opts if not u&forbidden]
        count*=coeff(len(eligible),q)
        if not count:return 0,None
        for u in eligible[:q]:chosen.update(u)
    return count,chosen

def small_oracle():
    cases=0
    for n in range(1,5):
        opts=[frozenset((i,f) for f in range(1+i%2)) for i in range(n)]
        base={(n,0)}; av=base|set().union(*opts);coords=sorted(av)
        for q in range(n+1):
            family=[base|set().union(*s) for s in itertools.combinations(opts,q)]
            for mask in range(1<<len(coords)):
                F={v for i,v in enumerate(coords) if mask>>i&1};ref=[s for s in family if not s&F]
                num,w=audit_family(base,[(opts,q)],av,F)
                check(num==len(ref) and ((w is None) if not ref else w in ref),'small exact restriction')
                cases+=1
    return cases

def data(z,name):
    read=lambda n:list(csv.DictReader(io.StringIO(z.read(f'inputs/{name}/{n}.csv').decode('utf-8-sig'))))
    r,a,g=map(read,('reference','initial','blocks'));spec=json.loads(z.read(f'inputs/{name}/spec.json'));fs=spec['fields'];N=len(r);d=len(fs)
    check([x['unit_id'] for x in r]==[x['unit_id'] for x in a]==[x['unit_id'] for x in g],'IDs');check(len({x['unit_id'] for x in r})==N,'unique IDs')
    raw=[''.join(x[f] for f in fs) for x in r];blocks=[x['block_id'] for x in g];check(all(x[f]=='?' for x in a for f in fs),'initial all unknown')
    tables=[x['table'] for x in spec['claims']];check(all(x['offset']==0 for x in spec['claims']),'zero offset')
    @lru_cache(None)
    def local(p):
        comp=[''.join(q) for q in itertools.product(*[('0','1') if f=='?' else (f,) for f in p])]
        return [(min(t[q] for q in comp),max(t[q] for q in comp)) for t in tables]
    def bound(patterns):return [(sum(local(p)[j][0] for p in patterns),sum(local(p)[j][1] for p in patterns)) for j in range(len(tables))]
    full=bound(raw);state=lambda b:tuple('T' if l>0 else 'F' if u<=0 else 'U' for l,u in b);states=state(full)
    @lru_cache(None)
    def signed(p,j):return local(p)[j][0] if states[j]=='T' else -local(p)[j][1]
    def margins(patterns,j):
        vals=[signed(p,j) for p in patterns];gains=defaultdict(int)
        for g,v in zip(blocks,vals):gains[g]+=v-signed('?'*d,j)
        check(min(gains.values())>=0,'nonnegative gains')
        s=sum(vals);out=[s]
        for x in sorted(gains.values(),reverse=True):s-=x;out.append(s)
        return out
    G=len(set(blocks));radii={j:next((i for i,v in enumerate(margins(raw,j)) if v<int(states[j]=='T')),G+1) for j in range(len(states)) if states[j]!='U'}
    av={(i,f) for i,p in enumerate(raw) for f,x in enumerate(p) if x!='?'}
    def verify(S,k,cost):
        check(S<=av and len(S)==cost,'valid source/cost');pp=[''.join(x if (i,f) in S else '?' for f,x in enumerate(p)) for i,p in enumerate(raw)];bounds=bound(pp)
        check(state(bounds)==states and all(bounds[j]==full[j] for j,s in enumerate(states) if s=='U'),'nominal/full endpoints')
        check(all(margins(pp,j)[min(k,r-1)]>=int(states[j]=='T') for j,r in radii.items()),'capped survival')
    return raw,blocks,tables,local,radii,av,verify

def stats(base,classes,av):
    mandatory=set(base);optional=set();num=1;cost=len(base)
    for opts,q in classes:
        check(0<=q<=len(opts),'capacity');num*=coeff(len(opts),q);cost+=sum(len(x) for x in opts[:q]);union=set().union(*opts)
        if q==len(opts):mandatory|=union
        elif q:optional|=union
    return num,cost,len(mandatory),len(optional),len(av-mandatory-optional)

def scenarios(base,classes,av):
    # Test all quota classes at exact capacity boundary and one beyond, both cells
    # of a coupled option (no double counting), and simultaneous exclusions.
    result=[('none',set(),True),('baseline',{min(base)},False)]
    joint=set()
    for idx,(opts,q) in enumerate(classes):
        if not opts:continue
        slack=len(opts)-q
        F={min(u) for u in opts[:slack]};joint|=F
        result.append((f'boundary_{idx}',F,True))
        if slack<len(opts):result.append((f'over_capacity_{idx}',F|{min(opts[slack])},False))
        result.append((f'coupled_option_{idx}',set(opts[0]),slack>0))
    result.append(('all_class_boundaries',joint,True))
    return result

def main():
    ap=argparse.ArgumentParser();ap.add_argument('--replay',type=Path,required=True);ap.add_argument('--candidate',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args()
    rb=a.replay.read_bytes();cb=a.candidate.read_bytes();check(sha(rb)=='a81099cbde18748d72c42b7ce0560c3ef60d5b3f88d0a748fdb3691716bc89c8','replay pin');check(sha(cb)=='2298b7dfa3a78f861ed203445686a51ea30951dd5c44d666c657e815fae61583','family pin')
    with zipfile.ZipFile(io.BytesIO(cb)) as c:ref=json.loads(c.read('OPTIMAL_WITNESS_FAMILY.json'));check(c.testzip() is None,'CRC')
    out={'status':'PASS','scope':'same pinned R57 objective and registers; exact cardinality and pre-selection exclusions, not post-selection withdrawal or semantic validity','small_exhaustive_cases':small_oracle(),'cases':[]}
    totals=Counter()
    with zipfile.ZipFile(io.BytesIO(rb)) as r,zipfile.ZipFile(io.BytesIO(r.read('baseline/R55_Reviewer_Replay_PRIVATE.zip'))) as z:
      for name in ('PFAL','Jupyter'):
        raw,blocks,tables,local,radii,av,verify=data(z,name);n=len(raw);hist=Counter(raw)
        if name=='PFAL':
            check(hist=={'00':648,'01':5,'10':35,'11':1} and len(set(blocks))==125,'PFAL histogram');i=raw.index('11');base={(i,0),(i,1)};classes=[([frozenset({(i,f)}) for i,p in enumerate(raw) if p[f]=='0'],345) for f in (0,1)];budgets=[0]
        else:
            check(n==146==len(set(blocks)) and len(av)==422,'singleton register');base={(i,f) for i,p in enumerate(raw) for f in ((0,) if p[0]=='0' else (1,2))};budgets=range(n+1)
            check(len(base)==196,'mandatory menu baseline');pids=(5,11,14);mids=(6,9,12,15)
            # Independent local weighted slack test at every observed pattern.
            menus=0;adjusted=0
            for p,h in hist.items():
                scores={}
                for s in itertools.product(*[('?',x) if x!='?' else ('?',) for x in p]):
                    s=''.join(s);x=local(s);b=local('???');scores[s]=sum(t!='?' for t in s)-sum(x[j][0]-b[j][0] for j in pids)-2*sum(b[j][1]-x[j][1] for j in mids);menus+=1
                m=min(scores.values());adjusted+=m*h;expected={p,'0??'} if p[0]=='0' else {p,'?'+p[1:]} if p[0]=='1' else {p}
                check({s for s,v in scores.items() if v==m}==expected,'dual equality menu')
            check(adjusted==-872 and menus==72,'local minima');out['Jupyter_local_options']=menus
        for k in budgets:
            if name=='Jupyter':
                classes=[]
                for g,bits in enumerate(('00','01','10','11')):
                    neg=[frozenset({(i,1),(i,2)}) for i,p in enumerate(raw) if p=='0'+bits];pos=[frozenset({(i,0)}) for i,p in enumerate(raw) if p=='1'+bits]
                    classes.append((neg,len(pos)+hist['?'+bits]+2*min(k,radii[6+3*g]-1)))
                    if pos:classes.append((pos,1+min(k,radii[5+3*g]-1)))
            num,cost,m,o,never=stats(base,classes,av);rr=ref['PFAL'] if name=='PFAL' else ref['Jupyter'][k]
            check((str(num),cost,m,o,never)==(rr['optimal_witness_count'],rr.get('nominal_cost',rr.get('exact_cost')),rr['mandatory'],rr['optional'],rr['never_in_optimum']),'independent counts')
            totals['family_count_matches']+=1
            sc=[]
            for tag,F,expect in scenarios(base,classes,av):
                count,w=audit_family(base,classes,av,F);check((count>0)==expect,'restriction classification '+tag);totals['restriction_cases']+=1
                if count:
                    check(not w&F,'excluded coordinate leaked');verify(w,k,cost);totals['feasible_witnesses']+=1
                else:totals['no_optimum_at_fixed_cost']+=1
                if name=='Jupyter' and k==0 or name=='PFAL':sc.append({'case':tag,'excluded_cells':len(F),'minimum_witness_exists':bool(count)})
            if sc:out['cases'].append({'register':name,'budget':k,'cost':cost,'cases':sc})
    out.update(totals);a.out.write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({k:v for k,v in out.items() if k!='cases'},indent=2))
if __name__=='__main__':main()
