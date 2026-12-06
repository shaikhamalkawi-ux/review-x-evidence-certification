"""Independent discrete-time implementation; no event queue. Exact rational priorities."""
from pathlib import Path
from fractions import Fraction
import csv,collections,itertools,json,random
from simulate import ROOT,read,load,scenario,LEVELS,POLICIES,sha,SRC,EXPECTED,schedule,initial

def tick(raw,cs,inc,sizes,known,params,rank,w,T,policy):
 visible=set(known);active={};started=[];area=busy=0;hidden=set(rank);done=set()
 byblock=collections.defaultdict(list)
 for i,j,m in raw:byblock[i].append((j,m))
 # Independent count representation: number positive, negative and unread (including examined ambiguous).
 def rebuild():
  pos=[0]*len(cs);neg=[0]*len(cs)
  for i in visible:
   for j,m in byblock[i]:
    if m=='1':pos[j]+=1
    elif m=='0':neg[j]+=1
  high=[n-z for n,z in zip(sizes,neg)]
  return pos,high,[0 if p else 1 if h==0 else 2 for p,h in zip(pos,high)]
 lo,hi,flags=rebuild();initial_n=sum(s!=2 for s in flags)
 for t in range(T+1):
  finished=[i for i,e in active.items() if e==t]
  if finished:
   for i in finished:visible.add(i);done.add(i);del active[i]
   lo,hi,flags=rebuild()
  if t==T:break
  area+=sum(s!=2 for s in flags)
  slots=w-len(active)
  if slots:
   unseen=hidden-done
   rem=[sum(j in inc[i] for i in unseen) for j in range(len(cs))] if policy=='sound_closure_pressure' else None
   waiting=unseen-set(active)
   eligible=[]
   for i in waiting:
    d,r,b=params[i];c=[j for j in inc[i] if flags[j]==2]
    if b or r>t or t+d>T or (not c and policy!='exhaustive_fifo'):continue
    if policy=='sound_shortest':score=(d,rank[i])
    elif policy=='sound_coverage':score=(-Fraction(len(c),d),rank[i])
    elif policy=='sound_closure_pressure':score=(-Fraction(sum(1000000//rem[j] for j in c),d),rank[i])
    else:score=(rank[i],)
    eligible.append((score,i))
   for _,i in sorted(eligible)[:slots]:
    active[i]=t+params[i][0];started.append([i,t,active[i]])
  busy+=len(active)
 return dict(lower=lo,upper=hi,states=flags,done=sorted(done),starts=started,busy=busy,area=area,initial=initial_n)

def main():
 assert sha(SRC)==EXPECTED
 rows=read();cs,keys,pl,inc,sizes,units=load(rows);ki={k:i for i,k in enumerate(keys)};ci={c:j for j,c in enumerate(cs)};raw=[(ki[r['source_version'],r['block_id']],ci[r['claim_id']],r['match']) for r in rows]
 expected=json.loads((ROOT/'results/replicate0_traces.json').read_text());n=len(keys);count=0
 for cost,delay,unav,mask,w,T in itertools.product(*LEVELS):
  hidden,rank,params=scenario(n,units,0,cost,delay,unav,mask);known=set(range(n))-hidden;rank={i:rank[i] for i in hidden}
  for p in POLICIES:
   a=tick(raw,cs,inc,sizes,known,params,rank,w,T,p);b=expected['|'.join(map(str,(cost,delay,unav,mask,w,T,p)))];assert a==b,(cost,delay,unav,mask,w,T,p,a,b);count+=1
  if count%120==0:print('tick checked',count,flush=True)
 # Change values of tasks not disclosed by a policy; dispatch and all states must be identical.
 noninterference=0;altered_codes=0
 for rep,policy in itertools.product(range(12),POLICIES):
  hidden,rank,params=scenario(n,units,rep,'random',40,20,100);known=set(range(n))-hidden;rank={i:rank[i] for i in hidden};init=initial(sizes,pl,known)
  a=schedule(sizes,inc,init,params,rank,4,25,policy,pl.__getitem__)
  notseen=hidden-set(a['done']);other=[[(j, {'0':'1','1':'0','?':'1'}[m]) for j,m in p] if i in notseen else p for i,p in enumerate(pl)]
  b=schedule(sizes,inc,init,params,rank,4,25,policy,other.__getitem__);assert a==b;noninterference+=1;altered_codes+=sum(len(pl[i]) for i in notseen)
  # Full alternative latent labels: first dispatch group cannot differ before first completion.
  c=schedule(sizes,inc,init,params,rank,4,25,policy,lambda i:[(j,{'0':'1','1':'0','?':'0'}[m]) for j,m in pl[i]])
  if a['starts']:
   first=min(e for i,s,e in a['starts']);assert [x for x in a['starts'] if x[1]<first]==[x for x in c['starts'] if x[1]<first]
  else:assert not c['starts']
 report={'status':'PASS','independent_tick_exact_matches':count,'hidden_label_noninterference_cases':noninterference,'changed_unseen_code_instances':altered_codes,'scope':'replicate 0 across all cells and policies; noninterference checks on fresh-seed short disrupted cases'}
 (ROOT/'results'/'independent_tick_qa.json').write_text(json.dumps(report,indent=2)+'\n');print(json.dumps(report,indent=2))
if __name__=='__main__':main()
