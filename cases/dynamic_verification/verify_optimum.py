"""Time-indexed MILP vs independent exact worker-calendar enumeration.
Retrospective oracle uses hidden outcomes and future releases, unlike online policies.
"""
from functools import lru_cache
from itertools import product
from pathlib import Path
import csv,json,random,sys
import numpy as np
from scipy.optimize import milp,Bounds,LinearConstraint
import scipy
from simulate import ROOT,schedule,check_trace,initial,state,POLICIES,write_csv

def instance(rep):
 rng=random.Random(462000+rep);n=6;C=5;w=1+rep%2;T=5+(rep//2)%4
 known=[rng.choices('01?',weights=[8,1,1])[0] for j in range(C)]
 payload=[]
 for i in range(n):
  js=[j for j in range(C) if rng.random()<.45] or [rng.randrange(C)]
  payload.append([(j,rng.choices('01?',weights=[7,2,1])[0]) for j in js])
 params=[(rng.randint(1,4),rng.randint(0,4),rng.random()<.15) for i in range(n)]
 q=list(range(n));rng.shuffle(q);rank={i:r for r,i in enumerate(q)}
 return known,payload,params,rank,w,T

def count(known,payload,selected):
 vals=[[m] for m in known]
 for i,p in enumerate(payload):
  for j,m in p:vals[j].append(m if i in selected else '?')
 return sum('1' in v or all(x=='0' for x in v) for v in vals)

def exhaustive(known,payload,params,w,T):
 n=len(payload);best=-1;feasible_count=0;best_set=None
 for mask in range(1<<n):
  ids=[i for i in range(n) if mask>>i&1]
  if any(params[i][2] or params[i][1]+params[i][0]>T for i in ids):continue
  # Assign all selected tasks to concrete identical worker calendars. Independent of MILP.
  order=tuple(sorted(ids,key=lambda i:(T-params[i][0]-params[i][1],-params[i][0],i)))
  @lru_cache(None)
  def fit(k,cal):
   if k==len(order):return True
   i=order[k];d,r,b=params[i]
   for p,occupied in enumerate(cal):
    if p and occupied==cal[p-1]:continue
    for s in range(r,T-d+1):
     block=((1<<d)-1)<<s
     if occupied&block:continue
     new=list(cal);new[p]|=block
     if fit(k+1,tuple(sorted(new))):return True
   return False
  if fit(0,(0,)*w):
   feasible_count+=1;v=count(known,payload,set(ids))
   if v>best:best=v;best_set=ids
 return best,feasible_count,best_set

def solve(known,payload,params,w,T):
 n=len(payload);C=len(known);starts=[(i,s) for i,(d,r,b) in enumerate(params) if not b for s in range(r,T-d+1)];K=len(starts);N=K+C
 A=[];hi=[]
 def constraint(v,ub):A.append(v);hi.append(ub)
 for i in range(n):constraint([int(k==i) for k,s in starts]+[0]*C,1)
 for t in range(T):constraint([int(s<=t<s+params[i][0]) for i,s in starts]+[0]*C,w)
 for j,k in enumerate(known):
  y=[int(c==j) for c in range(C)]
  if k=='1':continue
  incident=[i for i,p in enumerate(payload) if any(c==j for c,m in p)]
  positive=[i for i,p in enumerate(payload) if (j,'1') in p]
  possible_unknown=k=='?' or any((j,'?') in p for p in payload)
  if positive:constraint([-int(i in positive) for i,s in starts]+y,0)
  elif possible_unknown:constraint([0]*K+y,0)
  else:
   for b in incident:constraint([-int(i==b) for i,s in starts]+y,0)
 z=milp(np.array([0]*K+[-1]*C,dtype=float),integrality=np.ones(N),bounds=Bounds(0,1),constraints=LinearConstraint(np.array(A),-np.inf,np.array(hi)),options={'mip_rel_gap':0,'time_limit':15})
 assert z.success and z.status==0 and abs(z.mip_gap or 0)<1e-9,z.message
 x=np.rint(z.x).astype(int);assert np.max(np.abs(z.x-x))<1e-6 and (np.array(A)@x<=hi).all()
 plan=[(i,s,s+params[i][0]) for (i,s),v in zip(starts,x[:K]) if v];selected={i for i,s,e in plan};assert len(selected)==len(plan)
 for i,s,e in plan:assert not params[i][2] and params[i][1]<=s<e<=T
 for t in range(T):assert sum(s<=t<e for i,s,e in plan)<=w
 v=count(known,payload,selected);assert v==round(-z.fun)==sum(x[K:]);assert abs(z.mip_dual_bound+v)<1e-6
 return v,plan

def main():
 rec=[];witness=[];gaps={p:[] for p in POLICIES};nontrivial=0
 for rep in range(48):
  known,pl,params,rank,w,T=instance(rep);sizes=[1+sum(j==k for p in pl for j,m in p) for k in range(len(known))];inc=[tuple(j for j,m in p) for p in pl];lo=[int(x=='1') for x in known];hi=[n-int(x=='0') for n,x in zip(sizes,known)]
  exact,nfeas,subset=exhaustive(known,pl,params,w,T);opt,plan=solve(known,pl,params,w,T);assert exact==opt
  initial_count=count(known,pl,set());full=count(known,pl,set(range(len(pl))));nontrivial+=opt>initial_count;assert initial_count<=opt<=full
  q=dict(instance=rep,workers=w,deadline=T,initial=initial_count,full=full,optimal=opt,feasible_subsets=nfeas)
  for p in POLICIES:
   a=schedule(sizes,inc,(lo,hi),params,rank,w,T,p,pl.__getitem__);check_trace(a,params,rank,w,T);v=sum(s!=2 for s in a['states']);assert v==count(known,pl,set(a['done']))<=opt;gaps[p].append(opt-v);q[p]=v
  rec.append(q);witness.append(dict(instance=rep,known=known,payload=pl,params=params,rank=rank,workers=w,deadline=T,optimal_plan=plan,enumeration_subset=subset))
 write_csv('tiny_oracle.csv',rec);(ROOT/'results'/'tiny_oracle_witnesses.json').write_text(json.dumps(witness,indent=2)+'\n')
 out=dict(status='PASS',instances=len(rec),milp_enumeration_matches=len(rec),nontrivial_optimum_instances=nontrivial,online_upper_bound_checks=len(rec)*len(POLICIES),solver='SciPy '+scipy.__version__+' / HiGHS',gaps={p:dict(equal=sum(x==0 for x in v),mean_gap=sum(v)/len(v),max_gap=max(v)) for p,v in gaps.items()},scope='synthetic tiny instances only; clairvoyant retrospective optimum, not an online policy')
 (ROOT/'results'/'tiny_oracle_qa.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps(out,indent=2))
if __name__=='__main__':main()
