import csv,random,json,math,itertools,hashlib
from pathlib import Path
R=Path(__file__).resolve().parents[1]
def read(p):return list(csv.DictReader(p.open(encoding='utf-8-sig')))
scopes={}
for p in sorted((R/'source').glob('*_labels.csv')):
 d=read(p); name=p.name.removesuffix('_labels.csv'); a=sorted(d,key=lambda x:x['openalex_id']);
 for key,rr in [('ALL',a),('DOI_PRESENT',[x for x in a if x['doi'].strip()]),('DOI_BLANK',[x for x in a if not x['doi'].strip()])]:
  if rr:scopes[name,key]=[int(x['label_included']) for x in rr]
seen=set();err=0
for r in read(R/'results/mask_replay.csv'):
 k=r['dataset'],r['scope'];v=scopes[k];n=len(v);m=int(r['hidden']);rep=int(r['replicate']);s=k+(r['mask_fraction'],rep);assert s not in seen;seen.add(s);assert m==math.floor(float(r['mask_fraction'])*n+1e-9)
 order=random.Random(2026120400+rep).sample(range(n),m);mask=set(order);observed=[x for i,x in enumerate(v) if i not in mask];h=sum(observed);u=h+m;full='REFUTED_GAP' if any(v) else 'VERIFIED_GAP';st='REFUTED_GAP' if any(observed) else 'UNRESOLVED_GAP' if m else 'VERIFIED_GAP';naive='REFUTED_GAP' if any(observed) else 'VERIFIED_GAP';cnt=0 if any(observed) else next((j for j,i in enumerate(order,1) if v[i]),m)
 assert (int(r['records']),int(r['lower']),int(r['upper']),r['full_status'],r['reviewx_status'],r['naive_status'],int(r['reviewx_reads']),int(r['conventional_reads']))==(n,h,u,full,st,naive,cnt,cnt);assert int(r['naive_error'])==(naive!=full);assert int(r['certificate_error'])==(st!='UNRESOLVED_GAP' and st!=full)
assert len(seen)==len(scopes)*100
for r in read(R/'results/full_scope_audit.csv'):
 v=scopes[r['dataset'],r['scope']];assert (int(r['records']),int(r['included']),int(r['withdrawal_radius']))==(len(v),sum(v),max(1,sum(v)))
print(json.dumps({'replayed_cases':len(seen),'scope_checks':len(scopes),'status':'PASS'}))
