"""Matched capped-robustness comparison; no new source coding. All candidates verified."""
import csv,json,random,sys,time,hashlib
from pathlib import Path
from itertools import product
from collections import Counter,defaultdict
import numpy as np
from balanced import minimum,surviving
ROOT=Path(__file__).resolve().parents[1]; IN=ROOT/'inputs'; OUT=ROOT/'results'
BUDGETS=[0,1,2,3,5,10]
def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig',newline='')))
def write_csv(p,rows):
 with p.open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
class Case:
 def __init__(self,name):
  self.name=name; p=IN/name;self.spec=json.loads((p/'spec.json').read_text());self.fields=self.spec['fields'];self.C=len(self.spec['claims']);self.d=len(self.fields);self.refs=read(p/'reference.csv');self.initial=read(p/'initial.csv');g=read(p/'blocks.csv');assert [r['unit_id'] for r in self.refs]==[r['unit_id'] for r in self.initial]==[r['unit_id'] for r in g];self.groups=sorted(set(r['block_id'] for r in g));self.g=np.array([self.groups.index(r['block_id']) for r in g]);self.G=len(self.groups);self.raw=[tuple(r[f] for f in self.fields) for r in self.refs];self.base=[tuple(r[f] for f in self.fields) for r in self.initial];self.patterns=list(product('01?',repeat=self.d));self.pi={p:i for i,p in enumerate(self.patterns)};self.ix0=np.array([self.pi[x] for x in self.base]);self.ixfull=np.array([self.pi[x] for x in self.raw]);self.offset=np.array([c.get('offset',0) for c in self.spec['claims']]);keys=[''.join(p) for p in product('01',repeat=self.d)];self.ends=[]
  for p in self.patterns:
   arr=np.array([[c['table'][k] for c in self.spec['claims']] for k in keys if all(x=='?' or x==y for x,y in zip(p,k))]);self.ends.append(np.r_[arr.min(axis=0),-arr.max(axis=0)])
  self.ends=np.array(self.ends,dtype=np.int64);self.initial_ends=self.ends[self.ix0];self.initial_total=self.initial_ends.sum(axis=0)+np.r_[self.offset,-self.offset];self.full_total=self.ends[self.ixfull].sum(axis=0)+np.r_[self.offset,-self.offset];self.full_gains=self.gains(self.ixfull);self.req=[]
  for j in range(self.C):
   l,u=self.full_total[j],-self.full_total[self.C+j]
   if l>0:self.req.append((j,max(0,1-self.initial_total[j]),False))
   elif u<=0:self.req.append((self.C+j,max(0,-self.initial_total[self.C+j]),False))
   else:self.req.extend([(j,l-self.initial_total[j],True),(self.C+j,-u-self.initial_total[self.C+j],True)])
  self.cells=[(i,j) for i,p in enumerate(self.raw) for j,v in enumerate(p) if v in '01' and v!=self.base[i][j]]
  self.req=[(j,int(r),u) for j,r,u in self.req];self.full_radii={j:next((k for k in range(self.G+1) if surviving(list(self.full_gains[:,j]),k)<r),None) for j,r,u in self.req if not u}
 def gains(self,ix):
  g=np.zeros((self.G,2*self.C),dtype=np.int64);np.add.at(g,self.g,self.ends[ix]-self.initial_ends);return g
 def requirements(self,k):return [(j,r,0 if u else min(k,self.full_radii[j]-1 if self.full_radii[j] is not None else k)) for j,r,u in self.req]
 def feasible(self,g,req):
  sums=g.sum(axis=0);sg=np.sort(g,axis=0)[::-1].cumsum(axis=0);return all(sums[j]-(sg[k-1,j] if k else 0)>=r for j,r,k in req)
 def greedy(self,order,k):
  ix=self.ixfull.copy();g=self.full_gains.copy();req=self.requirements(k)
  for i,j in order:
   old=ix[i];p=list(self.patterns[old]);p[j]=self.base[i][j];new=self.pi[tuple(p)];diff=self.ends[new]-self.ends[old];g[self.g[i]]+=diff
   if self.feasible(g,req):ix[i]=new
   else:g[self.g[i]]-=diff
  assert self.feasible(g,req);return ix
 def witness(self,ix):return [{'row':i,'unit_id':self.refs[i]['unit_id'],'source_locator':self.refs[i]['source_locator'],'field':self.fields[j],'value':self.raw[i][j]} for i,j in self.cells if self.patterns[ix[i]][j]!=self.base[i][j]]
 def from_witness(self,w):
  p=[list(x) for x in self.base];seen=set()
  for v in w:
   i=v['row'];j=self.fields.index(v['field']);assert (i,j) not in seen and (i,j) in self.cells and self.raw[i][j]==v['value'] and self.refs[i]['unit_id']==v['unit_id'] and self.refs[i]['source_locator']==v['source_locator'];p[i][j]=v['value'];seen.add((i,j))
  return np.array([self.pi[tuple(x)] for x in p])
 def independently_verify(self,ix,k):
  # Direct truth-table evaluation for nominal and each worst subset, no gain arrays used to evaluate margins.
  patterns=[self.patterns[i] for i in ix]; ref=[self.patterns[i] for i in self.ixfull];base=self.base
  keys=[''.join(p) for p in product('01',repeat=self.d)]
  from functools import lru_cache
  @lru_cache(None)
  def ext(p,j):
   c=self.spec['claims'][j];v=[c['table'][key] for key in keys if all(a=='?' or a==b for a,b in zip(p,key))];return min(v),max(v)
  # Independently compute per-block endpoint changes via plain Python.
  def totals(pp,j):return (int(self.offset[j])+sum(ext(p,j)[0] for p in pp),int(self.offset[j])+sum(ext(p,j)[1] for p in pp))
  def state(l,u):return 'T' if l>0 else 'F' if u<=0 else 'U'
  for j in range(self.C):
   l,u=totals(ref,j);a,b=totals(patterns,j);s=state(l,u);assert state(a,b)==s
   if s=='U':assert (l,u)==(a,b);continue
   sign=0 if s=='T' else 1; mult=1 if s=='T' else -1
   def losses(pp):
    z=[0]*self.G
    for i,p in enumerate(pp):z[self.g[i]]+=mult*(ext(p,j)[sign]-ext(base[i],j)[sign])
    return z
   rr=losses(ref);need=l if s=='T' else 1-u; acc=0;radius=None
   for q,v in enumerate(sorted(rr,reverse=True),1):
    acc+=v
    if acc>=need:radius=q;break
   budget=min(k,radius-1 if radius is not None else k);z=losses(patterns);bad=set(sorted(range(self.G),key=lambda h:(-z[h],h))[:budget]);ww=[base[i] if self.g[i] in bad else p for i,p in enumerate(patterns)];assert state(*totals(ww,j))==s
  return self.C
 def marginal(self,k):
  # Identify only genuinely single-field monotone presence/majority tables from the original specification.
  # Convert the original signed margin gain into additional unit requirements.
  out=[]; chosen=set(); details=[]
  for f in range(self.d):
   for value in ('0','1'):
    idx=[[i for i in range(len(self.raw)) if self.g[i]==h and self.base[i][f]=='?' and self.raw[i][f]==value] for h in range(self.G)];cap=list(map(len,idx));req=[];ids=[]
    for j,r,b in self.requirements(k):
     c=self.spec['claims'][j%self.C]; side=int(j>=self.C);tbl=c['table']; low={v:{z for key,z in tbl.items() if key[f]==v} for v in ('0','1')}
     if any(len(z)!=1 for z in low.values()):continue
     a,bv=[next(iter(low[v])) for v in ('0','1')];gain= (bv-a) if value=='1' else (a-bv)
     if side:gain=-gain
     if gain<=0:continue
     req.append((b,(r+gain-1)//gain));ids.append(c['id']+(' upper' if side else ' lower'))
    if req:
     m,x,ms=minimum(cap,req)
     for ids_h,n in zip(idx,x):chosen.update((i,f) for i in ids_h[:n])
     details.append({'field':self.fields[f],'value':value,'capacities':cap,'requirements':req,'claim_ids':ids,'minimum':m,'block_counts':x})
  return len(chosen),details,chosen

def main():
 allrows=[];summ=[];marginal=[];witnesses=[];checks=0
 for name in ['PFAL','Jupyter']:
  c=Case(name);cells=c.cells; orders=[('row-major',cells),('reverse-row-major',cells[::-1]),('field-major',sorted(cells,key=lambda v:(v[1],v[0]))),('reverse-field-major',sorted(cells,key=lambda v:(v[1],v[0]),reverse=True))]
  for seed in range(20261204,20261224):
   p=cells.copy();random.Random(seed).shuffle(p);orders.append((str(seed),p))
  for k in BUDGETS:
   locked=json.loads((IN/name/f'k{k}_certificate.json').read_text());ix=c.from_witness(locked['witness']);assert len(c.witness(ix))==locked['upper'];checks+=c.independently_verify(ix,k)
   projected,det,selected=c.marginal(k);assert projected<=locked['upper'];marginal.append({'dataset':name,'budget':k,'marginal_lower':projected,'locked_lower':locked['lower'],'detail':det})
   # PFAL: align positive witnesses on unique joint row, without changing required counts. This is a check of sufficiency, not general joint exactness.
   if name=='PFAL':
    joint=next(i for i,p in enumerate(c.raw) if p==('1','1'))
    for f in range(c.d):
     # force joint in a selected positive block, switching a whole selected positive code if necessary
     if (joint,f) not in selected:
      pos=[(i,j) for i,j in selected if j==f and c.raw[i][j]=='1']; same=[x for x in pos if c.g[x[0]]==c.g[joint]];selected.remove(sorted(same or pos)[0]);selected.add((joint,f))
    pp=[list(x) for x in c.base]
    for i,j in selected:pp[i][j]=c.raw[i][j]
    ii=np.array([c.pi[tuple(x)] for x in pp]);checks+=c.independently_verify(ii,k);assert len(selected)==locked['lower']==locked['upper'];witnesses.append({'dataset':name,'budget':k,'method':'balanced-count-aligned','cost':len(selected),'witness':c.witness(ii)})
   costs=[];best=None
   for label,order in orders:
    tic=time.perf_counter();p=c.greedy(order,k);elapsed=time.perf_counter()-tic;w=c.witness(p);cost=len(w);checks+=c.independently_verify(p,k);assert cost>=locked['lower'];costs.append(cost);allrows.append({'dataset':name,'k':k,'order':label,'cost':cost,'checked_lower':locked['lower'],'locked_upper':locked['upper'],'seconds_local':round(elapsed,6),'verified':True})
    if best is None or cost<best[0]:best=(cost,label,w)
   witnesses.append({'dataset':name,'budget':k,'method':'best-of-24-greedy','order':best[1],'cost':best[0],'witness':best[2]})
   summ.append({'dataset':name,'k':k,'locked_lower':locked['lower'],'locked_upper':locked['upper'],'marginal_lower':projected,'row_major':costs[0],'greedy_best':min(costs),'greedy_median':float(np.median(costs)),'greedy_worst':max(costs),'greedy_ties_upper':sum(v==locked['upper'] for v in costs),'greedy_better_than_upper':sum(v<locked['upper'] for v in costs),'upper_advantage_vs_best':min(costs)-locked['upper']})
   print(summ[-1],flush=True)
 write_csv(OUT/'robust_greedy_runs.csv',allrows);write_csv(OUT/'robust_comparison.csv',summ);(OUT/'marginal_certificate_details.json').write_text(json.dumps(marginal,indent=2)+'\n');(OUT/'new_witnesses.json').write_text(json.dumps(witnesses,indent=2)+'\n');(ROOT/'qa/benchmark_qa.json').write_text(json.dumps({'matched_cases':len(summ),'greedy_runs':len(allrows),'independent_claim_budget_checks':checks,'baseline_witnesses_verified':12,'balanced_joint_pfal_witnesses_verified':6,'all_pass':True,'scope':'Retrospective same-register comparison; no source coding or human data. Timing local only.'},indent=2)+'\n')
if __name__=='__main__':main()
