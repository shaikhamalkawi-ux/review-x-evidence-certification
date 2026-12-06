import itertools,json
from gap_register import audit,state

def make(pattern,blocks):
 return [dict(claim_id='c',claim='No matches',unit_id=str(i),block_id=str(g),match=v,examined='1',source_locator=f'row {i}') for i,(v,g) in enumerate(zip(pattern,blocks))]
def brute(p):
 sums=[sum(int(x) for x in z) for z in itertools.product(*[('0','1') if x=='?' else (x,) for x in p])]
 return min(sums),max(sums)
checks=0
for n in range(1,6):
 for p in itertools.product('01?',repeat=n):
  for blocks in [tuple(range(n)),tuple(i//2 for i in range(n)),(0,)*n]:
   a,t=audit(make(p,blocks));a=a[0];L,U=brute(p);st=state(L,U)
   assert (a['lower'],a['upper'],a['status'])==(L,U,st)
   assert len(t)==p.count('?')
   if st=='UNRESOLVED_GAP':assert a['withdrawal_radius']=='';checks+=1;continue
   gs=sorted(set(blocks));rad=None;crit=[]
   for k in range(1,len(gs)+1):
    for d in itertools.combinations(gs,k):
     q=tuple('?' if g in d else x for x,g in zip(p,blocks))
     if state(*brute(q))!=st:
      if rad is None:rad=k
      if k==1:crit.append(str(d[0]))
    if rad is not None:break
   assert a['withdrawal_radius']==rad and json.loads(a['critical_blocks_json'])==sorted(crit)
   witness=set(json.loads(a['loss_witness_json']));assert len(witness)==rad
   q=tuple('?' if str(g) in witness else x for x,g in zip(p,blocks));assert state(*brute(q))!=st
   checks+=1
bad=[[],make('0',[0])*2,[dict(make('0',[0])[0],examined='0')],[dict(make('0',[0])[0],source_locator='')],[dict(make('0',[0])[0],match='NA')]]
for x in bad:
 try:audit(x)
 except ValueError:pass
 else:raise AssertionError('invalid input accepted')
print(json.dumps({'exhaustive_pattern_partition_cases':checks,'invalid_input_cases':len(bad),'status':'PASS'}))
