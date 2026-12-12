"""Independent integer verifier: no scipy, no proposal or withdrawal engine."""
import csv,json,math,random
from pathlib import Path
from collections import defaultdict,Counter
from itertools import product,combinations
from functools import lru_cache
R=Path(__file__).resolve().parents[1]
def read(p):return list(csv.DictReader(p.open(newline='',encoding='utf-8-sig')))
def state(l,u):return 'TRUE' if l>0 else 'FALSE' if u<=0 else 'UNRESOLVED'
def balanced_top(cap,m,k):
 # sum of k largest x = min_t(k*t + sum(max(x_i-t,0))). Minimizing
 # over feasible x of total m commutes with min_t; minimum excess for a
 # fixed t is max(0,m-sum(min(cap_i,t))). Integer t suffices.
 return min(k*t+max(0,m-sum(min(c,t) for c in cap)) for t in range(max(cap)+1))
def main():
 stats=Counter()
 for n in ['PFAL','Jupyter']:
  spec=json.loads((R/f'results/{n}_spec.json').read_text());fields=spec['fields'];claims=spec['claims'];C=len(claims);ref=read(R/f'results/{n}_reference.csv');init=read(R/f'results/{n}_initial_all.csv');g=read(R/f'r14_results/{n}_blocks.csv');assert [x['unit_id'] for x in g]==[x['unit_id'] for x in ref];groups=[x['block_id'] for x in g];raw=[tuple(x[f] for f in fields) for x in ref];base=[tuple(x[f] for f in fields) for x in init];assert all(set(p)=={'?'} for p in base)
  keys=list(map(''.join,product('01',repeat=len(fields))))
  @lru_cache(None)
  def ends(p):
   xs=[x for x in keys if all(a=='?' or a==b for a,b in zip(p,x))];v=[[c['table'][x] for x in xs] for c in claims];return tuple(min(z) for z in v)+tuple(max(z) for z in v)
  def stats_for(p):
   t=[c.get('offset',0) for c in claims]*2;loss={h:[0]*(2*C) for h in set(groups)}
   for q,b,h in zip(p,base,groups):
    a,z=ends(q),ends(b)
    for j in range(2*C):t[j]+=a[j];loss[h][j]+=a[j]-z[j] if j<C else z[j]-a[j]
   radius=[];st=[state(t[j],t[C+j]) for j in range(C)]
   for j,s in enumerate(st):
    if s=='UNRESOLVED':radius.append(None);continue
    a=j if s=='TRUE' else C+j;need=t[j] if s=='TRUE' else 1-t[C+j];acc=0;r=None
    for k,v in enumerate(sorted((q[a] for q in loss.values()),reverse=True),1):
     acc+=v
     if acc>=need:r=k;break
    radius.append(r)
   return t,st,radius,loss
  t0,_,_,_=stats_for(base);tf,sf,rf,_=stats_for(raw)
  for k in [0,1,2,3,5,10]:
   c=json.loads((R/f'results/{n}_k{k}_certificate.json').read_text());p=[list(x) for x in base];seen=set();
   for w in c['witness']:
    i,j=w['row'],fields.index(w['field']);assert type(i)==int and 0<=i<len(p) and (i,j) not in seen and w['unit_id']==ref[i]['unit_id'] and w['source_locator']==ref[i]['source_locator'] and w['value']==raw[i][j] in '01';p[i][j]=w['value'];seen.add((i,j))
   p=list(map(tuple,p));t,s,r,loss=stats_for(p);assert sf==s and len(seen)==c['upper'];target={};req={}
   for j,v in enumerate(sf):
    if v=='UNRESOLVED':assert (t[j],t[C+j])==(tf[j],tf[C+j]);req[j]=tf[j]-t0[j];req[C+j]=t0[C+j]-tf[C+j];target[j]=target[C+j]=0
    else:
     a=j if v=='TRUE' else C+j;req[a]=1-t0[j] if v=='TRUE' else t0[C+j];target[a]=min(k,rf[j]-1 if rf[j] is not None else k);assert r[j] is None or r[j]>target[a]
     # Explicit withdrawal of the attaining subset, and every single block.
     hs=sorted(loss,key=lambda h:(-loss[h][a],h))[:target[a]]
     q=[b if h in hs else x for x,b,h in zip(p,base,groups)];v2,s2,_,_=stats_for(q);assert s2[j]==v;stats['worst_budget_checks']+=1
    z=c['claims'][j];assert (z['lower'],z['upper'],z['state'],z['first_loss'])==(t[j],t[C+j],s[j],r[j]);stats['claim_checks']+=1
   if n=='PFAL':
    # independently derive exact lower bound for each field, zero and one disjoint.
    lb=0
    for j,proof in enumerate(c['pfal_direct_proof']):
     cap=Counter(h for h,x in zip(groups,raw) if x[j]=='0');total=sum(cap.values());budget=target[C+2*j+1];one=target[2*j]+1;m=next(m for m in range(345,total+1) if m-balanced_top(list(cap.values()),m,budget)>=345);assert m==proof['min_zeros'] and one==proof['min_ones'];lb+=m+one
    assert lb==c['lower']
   elif k==0:
    # Reuse original, independently verified nominal R14 portable certificate.
    import sys;sys.path.insert(0,str(R/'toolkit'));from disclosure_verify import verify
    old=json.loads((R/'toolkit/withdrawal_examples/Jupyter_minimum.json').read_text());rep=verify(spec,ref,init,old);assert rep['objective_lower']==rep['objective_upper']==c['lower']==299
   else:
    den=c['dual_denominator'];terms=c['dual_terms'];num=0;assert type(den)==int and den>0; allg=set(groups)
    for z in terms:
     j=z['side'];w=z['multiplier'];ex=z['excluded'];assert j in req and req[j]>0 and type(w)==int and w>=0 and len(ex)==len(set(ex))<=target[j] and set(ex)<=allg;num+=w*req[j]
    for h,b,a in zip(groups,base,raw):
     elig=[j for j,v in enumerate(a) if v in '01' and b[j]=='?'];z0=ends(b);vals=[]
     for mask in product((0,1),repeat=len(elig)):
      js={j for j,v in zip(elig,mask) if v};q=tuple(a[j] if j in js else b[j] for j in range(len(fields)));zz=ends(q);v=len(js)*den
      for z in terms:
       j=z['side'];gain=zz[j]-z0[j] if j<C else z0[j]-zz[j];v-=z['multiplier']*gain if h not in z['excluded'] else 0
      vals.append(v);stats['dual_pattern_checks']+=1
     num+=min(vals)
    assert num==c['dual_numerator'] and max(0,-((-num)//den))==c['lower']
   assert c['lower']<=c['upper'] and c['optimal']==(c['lower']==c['upper']);stats['certificates']+=1;stats['witness_values']+=len(seen)
 # independently brute force the capped-balancing identity on small capacities
 rng=random.Random(20261204)
 for _ in range(100):
  cap=[rng.randint(0,4) for _ in range(rng.randint(1,5))];k=rng.randint(0,len(cap)); feasible=defaultdict(list)
  for x in product(*(range(c+1) for c in cap)):feasible[sum(x)].append(sum(sorted(x,reverse=True)[:k]))
  for m,z in feasible.items():assert min(z)==balanced_top(cap,m,k);stats['balance_tests']+=1
 print(json.dumps(dict(stats),indent=2));(R/'qa/verification.json').write_text(json.dumps(dict(stats),indent=2)+'\n')
if __name__=='__main__':main()
