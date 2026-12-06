"""Fixed R46 factorial simulation; standard-library event queue."""
import csv,collections,hashlib,heapq,itertools,json,random
from pathlib import Path
ROOT=Path(__file__).resolve().parent
SRC=ROOT/'inputs/archived_gap_map.csv'; EXPECTED='a9db7dfa8ab257c03e300b2c6a7d936d8962bb373f34f13ceee7364f319dd6cc'
POLICIES=('exhaustive_fifo','sound_fifo','sound_shortest','sound_coverage','sound_closure_pressure')
FACTORS=('cost','delay','unavailable_pct','mask_pct','workers','deadline')
LEVELS=(('constant','random','size'),(0,40),(0,20),(50,100),(1,4),(25,100))
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def read():
 with SRC.open(newline='',encoding='utf-8') as f:return list(csv.DictReader(f))
def state(l,u):return 0 if l>0 else 1 if u==0 else 2 # false,true,unresolved
def load(rows):
 cs=sorted({r['claim_id'] for r in rows});ix={c:i for i,c in enumerate(cs)};blocks=collections.defaultdict(list);units=collections.defaultdict(set)
 for r in rows:
  assert r['rule']=='absence' and r['examined']=='1' and r['match'] in ('0','1','?')
  k=(r['source_version'],r['block_id']);blocks[k].append((ix[r['claim_id']],r['match']));units[k].add(r['unit_id'])
 keys=sorted(blocks);pl=[blocks[k] for k in keys];inc=[tuple(sorted({j for j,_ in p})) for p in pl];sizes=[sum(r['claim_id']==c for r in rows) for c in cs]
 return cs,keys,pl,inc,sizes,[len(units[k]) for k in keys]
def scenario(n,unit_counts,rep,cost,delay,unavailable_pct,mask_pct):
 seed=460001+rep;order=list(range(n));random.Random(seed*10+1).shuffle(order);rank={i:r for r,i in enumerate(order)}
 h=set(order[:n if mask_pct==100 else n//2]);rng=random.Random(seed*10+2);rand_d=[rng.randint(1,7) for _ in range(n)];rng=random.Random(seed*10+3);rel=[rng.randint(0,40) for _ in range(n)];rng=random.Random(seed*10+4);unav=[rng.random()<.2 for _ in range(n)]
 total=sum(unit_counts);duration=[4]*n if cost=='constant' else rand_d if cost=='random' else [1+(3*u*n+total-1)//total for u in unit_counts]
 return h,rank,[(duration[i],rel[i] if delay else 0,unav[i] if unavailable_pct else False) for i in range(n)]
def initial(sizes,payload,known):
 l=[0]*len(sizes);u=sizes.copy()
 for i in known:
  for j,m in payload[i]:l[j]+=m=='1';u[j]-=m=='0'
 return l,u
def schedule(sizes,incidence,initial_bounds,params,rank,workers,T,policy,complete):
 l,u=[a.copy() for a in initial_bounds];pending=set(rank);running=[];done=[];starts=[];t=0;busy=area=0;remain=[0]*len(sizes)
 for i in rank:
  for j in incidence[i]:remain[j]+=1
 initial_count=sum(state(a,b)!=2 for a,b in zip(l,u))
 while True:
  while running and running[0][0]==t:
   e,i=heapq.heappop(running);done.append(i)
   for j,m in complete(i):l[j]+=m=='1';u[j]-=m=='0'
   for j in incidence[i]:remain[j]-=1
  unresolved=[state(a,b)==2 for a,b in zip(l,u)]
  if t==T:break
  if policy!='exhaustive_fifo':pending={i for i in pending if any(unresolved[j] for j in incidence[i])}
  available=[i for i in pending if not params[i][2] and params[i][1]<=t and params[i][0]<=T-t];slots=workers-len(running)
  if slots and available:
   if policy=='sound_closure_pressure':weights=[1000000//max(1,r) if unresolved[j] else 0 for j,r in enumerate(remain)]
   def pr(i):
    d=params[i][0]
    if policy=='sound_shortest':return (d,rank[i])
    if policy=='sound_coverage':return (-sum(unresolved[j] for j in incidence[i])/d,rank[i])
    if policy=='sound_closure_pressure':return (-sum(weights[j] for j in incidence[i])/d,rank[i])
    return (rank[i],)
   for i in sorted(available,key=pr)[:slots]:
    pending.remove(i);end=t+params[i][0];heapq.heappush(running,(end,i));starts.append((i,t,end));busy+=end-t
  nt=min([T]+[e for e,i in running]+[params[i][1] for i in pending if not params[i][2] and t<params[i][1] and params[i][1]+params[i][0]<=T]);assert nt>t
  area+=(nt-t)*(len(sizes)-sum(unresolved));t=nt
 assert not running and len(done)==len(starts)==len(set(done))
 return dict(lower=l,upper=u,states=[state(a,b) for a,b in zip(l,u)],done=sorted(done),starts=starts,busy=busy,area=area,initial=initial_count)
def check_trace(a,params,rank,w,T):
 occ=[0]*T
 for i,s,e in a['starts']:
  d,r,b=params[i];assert i in rank and not b and r<=s<e<=T and e-s==d
  for k in range(s,e):occ[k]+=1
 assert max(occ,default=0)<=w and sum(occ)==a['busy'];assert sorted(i for i,s,e in a['starts'])==a['done']
def write_csv(name,rs):
 with (ROOT/'results'/name).open('w',newline='',encoding='utf-8') as f:w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
def main():
 assert sha(SRC)==EXPECTED
 rows=read();cs,keys,pl,inc,sizes,unit_counts=load(rows);n=len(keys);assert (len(rows),len(cs),n)==(2213,28,271)
 full=[state(a,b) for a,b in zip(*initial(sizes,pl,range(n)))];assert full.count(2)==1
 keyix={k:i for i,k in enumerate(keys)};ci={c:j for j,c in enumerate(cs)};raw=[(keyix[r['source_version'],r['block_id']],ci[r['claim_id']],r['match']) for r in rows]
 rec=[];sentinel={};checks=tracechecks=0
 for rep in range(12):
  for cost,delay,unav,mask,w,T in itertools.product(*LEVELS):
   hidden,rank,params=scenario(n,unit_counts,rep,cost,delay,unav,mask);known=set(range(n))-hidden;rank={i:rank[i] for i in hidden};init=initial(sizes,pl,known)
   reach=known|{i for i in hidden if not params[i][2] and params[i][0]+params[i][1]<=T};ceiling=sum(state(a,b)!=2 for a,b in zip(*initial(sizes,pl,reach)))
   for policy in POLICIES:
    a=schedule(sizes,inc,init,params,rank,w,T,policy,pl.__getitem__);check_trace(a,params,rank,w,T);tracechecks+=1
    vis=known|set(a['done']);lo=[0]*len(cs);up=sizes.copy()
    for i,j,m in raw:
     if i in vis:lo[j]+=m=='1';up[j]-=m=='0'
    assert (lo,up)==(a['lower'],a['upper']) and all(v==2 or v==z for v,z in zip(a['states'],full));checks+=len(cs)
    det=sum(x!=2 for x in a['states']);assert a['initial']<=det<=ceiling
    q=dict(replicate=rep,**dict(zip(FACTORS,(cost,delay,unav,mask,w,T))),policy=policy,initial=a['initial'],determinate=det,pfal=sum(v!=2 for c,v in zip(cs,a['states']) if c.startswith('PFAL:')),jupyter=sum(v!=2 for c,v in zip(cs,a['states']) if c.startswith('Jupyter:')),completed=len(a['done']),busy=a['busy'],area=a['area'],reachable_ceiling=ceiling,hidden_blocks=len(hidden),unavailable_blocks=sum(params[i][2] for i in hidden))
    rec.append(q)
    if rep==0:sentinel['|'.join(map(str,(cost,delay,unav,mask,w,T,policy)))]=a
  print('replicate',rep,'runs',len(rec),flush=True)
 assert len(rec)==5760;write_csv('runs.csv',rec)
 groups=collections.defaultdict(list);cases=collections.defaultdict(dict)
 for r in rec:groups[tuple(r[k] for k in (*FACTORS,'policy'))].append(r);cases[tuple(r[k] for k in ('replicate',*FACTORS))][r['policy']]=r
 metrics=['initial','determinate','pfal','jupyter','completed','busy','area','reachable_ceiling'];summ=[]
 for k,v in sorted(groups.items()):
  assert len(v)==12;summ.append(dict(zip((*FACTORS,'policy'),k))|{'replicates':len(v)}|{f'mean_{m}':sum(r[m] for r in v)/len(v) for m in metrics})
 write_csv('factorial_summary.csv',summ);comps=[]
 for contender,base in [('sound_coverage','sound_fifo'),('sound_coverage','sound_shortest'),('sound_coverage','sound_closure_pressure'),('sound_closure_pressure','sound_shortest')]:
  for key,level in [('all','all')]+[(k,l) for k,levels in zip(FACTORS,LEVELS) for l in levels]:
   chosen=[v for v in cases.values() if key=='all' or v[contender][key]==level];d=[v[contender]['determinate']-v[base]['determinate'] for v in chosen];b=[v[contender]['busy']-v[base]['busy'] for v in chosen];ar=[v[contender]['area']-v[base]['area'] for v in chosen]
   comps.append(dict(contender=contender,baseline=base,factor=key,level=level,cases=len(d),wins=sum(x>0 for x in d),ties=sum(x==0 for x in d),losses=sum(x<0 for x in d),mean_delta=sum(d)/len(d),mean_delta_busy=sum(b)/len(b),mean_delta_area=sum(ar)/len(ar),min_delta=min(d),max_delta=max(d)))
 write_csv('paired_comparison.csv',comps);cells=[]
 for k in itertools.product(*LEVELS):
  v=[c for ck,c in cases.items() if ck[1:]==k];assert len(v)==12
  for base in ('sound_shortest','sound_closure_pressure','sound_fifo'):
   d=[c['sound_coverage']['determinate']-c[base]['determinate'] for c in v];cells.append(dict(zip(FACTORS,k))|dict(baseline=base,wins=sum(x>0 for x in d),ties=sum(x==0 for x in d),losses=sum(x<0 for x in d),mean_delta=sum(d)/len(d)))
 write_csv('cell_comparisons.csv',cells)
 (ROOT/'results'/'replicate0_traces.json').write_text(json.dumps(sentinel,separators=(',',':'))+'\n')
 ds=[x[0] for x in scenario(n,unit_counts,0,'size',0,0,100)[2]];report=dict(status='PASS',rows=len(rows),claims=len(cs),blocks=n,full_determinate=27,full_unresolved=1,scenarios=len(cases),runs=len(rec),state_endpoint_checks=checks,resource_trace_checks=tracechecks,invalid_determinate=0,durations_size=dict(min=min(ds),max=max(ds),mean=sum(ds)/n),comparisons=[r for r in comps if r['factor']=='all'])
 (ROOT/'results'/'summary.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
