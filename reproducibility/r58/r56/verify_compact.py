"""Independent exact certificate verifier. Python stdlib only; no solver or proposal engine.
Checks all new rational lower certificates and feasible upper witnesses from source registers.
Old bounds are used only after separate legacy baseline verification (R55 replay)."""
import argparse,csv,hashlib,json
from collections import Counter,defaultdict
from itertools import product,combinations
from functools import lru_cache
from pathlib import Path

def read(p):
    with p.open(encoding='utf-8-sig',newline='') as f:return list(csv.DictReader(f))
def verify(root,out):
    stats=Counter();summ=[]
    for name in ['PFAL','Jupyter']:
        d=root/'inputs'/name;spec=json.loads((d/'spec.json').read_text());fields=spec['fields'];cs=spec['claims'];C=len(cs);ref=read(d/'reference.csv');base=read(d/'initial.csv');blocks=read(d/'blocks.csv');assert [x['unit_id'] for x in ref]==[x['unit_id'] for x in base]==[x['unit_id'] for x in blocks];assert len(set(x['unit_id'] for x in ref))==len(ref)
        raw=[tuple(x[f] for f in fields) for x in ref];initial=[tuple(x[f] for f in fields) for x in base];gs=[x['block_id'] for x in blocks];groups=set(gs)
        keys=list(map(''.join,product('01',repeat=len(fields))))
        @lru_cache(None)
        def ep(p):
            a=[[c['table'][q] for q in keys if all(x=='?' or x==y for x,y in zip(p,q))] for c in cs];return tuple(min(v) for v in a)+tuple(-max(v) for v in a)
        offset=tuple(c.get('offset',0) for c in cs)+tuple(-c.get('offset',0) for c in cs)
        def totals(pp):return [offset[j]+sum(ep(p)[j] for p in pp) for j in range(2*C)]
        def state(l,neg_u):return 'T' if l>0 else 'F' if neg_u>=0 else 'U'
        def gain(pp):
            a={g:[0]*(2*C) for g in groups}
            for p,b,g in zip(pp,initial,gs):
                for j,(v,w) in enumerate(zip(ep(p),ep(b))):assert v>=w;a[g][j]+=v-w
            return a
        def reqs(k):
            t0=totals(initial);tf=totals(raw);gg=gain(raw);rr={}
            for j in range(C):
                s=state(tf[j],tf[C+j]);
                if s=='U':rr[j]=(tf[j]-t0[j],0);rr[C+j]=(tf[C+j]-t0[C+j],0);continue
                z=j if s=='T' else C+j;r=max(0,(1 if s=='T' else 0)-t0[z]);a=sorted((v[z] for v in gg.values()),reverse=True);full=sum(a);radii=[h for h in range(len(a)+1) if full-sum(a[:h])<r];cap=min(k,radii[0]-1) if radii else k;assert cap>=0;rr[z]=(r,cap)
            return rr
        def witness(w,k,rr):
            p=[list(b) for b in initial];seen=set()
            for e in w:
                i=e['row'];f=fields.index(e['field']);assert type(i)==int and 0<=i<len(raw) and (i,f) not in seen and raw[i][f] in ('0','1') and initial[i][f]!=raw[i][f] and e['value']==raw[i][f] and e['unit_id']==ref[i]['unit_id'] and e['source_locator']==ref[i]['source_locator'];p[i][f]=raw[i][f];seen.add((i,f))
            pp=list(map(tuple,p));a=totals(pp);full=totals(raw);gg=gain(pp)
            for j in range(C):
                s=state(full[j],full[C+j]);assert state(a[j],a[C+j])==s
                if s=='U':assert (a[j],a[C+j])==(full[j],full[C+j])
                else:
                    z=j if s=='T' else C+j;r,cap=rr[z];hs=set(sorted(groups,key=lambda g:(-gg[g][z],g))[:cap]);t=totals([b if h in hs else q for q,b,h in zip(pp,initial,gs)]);assert state(t[j],t[C+j])==s;stats['explicit_worst_subset_checks']+=1
                stats['witness_claim_checks']+=1
            return len(seen)
        for k in [0,1,2,3,5,10]:
            j=json.loads((out/f'{name}_k{k}.json').read_text());old=json.loads((root/'results'/'hybrid_certificates'/f'{name}_k{k}_certificate.json').read_text());assert j['dataset']==name and j['k']==k and (j['old_lower'],j['old_upper'])==(old['lower'],old['upper']);rr=reqs(k);assert witness(old['witness'],k,rr)==old['upper'];stats['baseline_witnesses']+=1
            if j['witness'] is not None:assert witness(j['witness'],k,rr)==j['mip_incumbent'];stats['new_witnesses']+=1
            dual=j['dual'];assert dual is not None;den=dual['denominator'];assert type(den)==int and den>0;num=0;terms=[];seen=set()
            for t in dual['terms']:
                side=t['side'];r,b=rr[side];assert side not in seen and (r,b)==(t['required'],t['budget']) and r>0;seen.add(side);y=t['y'];zs=t['z'];assert type(y)==int and y>=0 and set(zs)<=groups and all(type(z)==int and 0<=z<=y for z in zs.values()) and sum(zs.values())<=b*y;num+=r*y;terms.append((side,y,zs));stats['rational_dual_requirements']+=1
            for a,p,h in zip(raw,initial,gs):
                fs=[f for f in range(len(fields)) if a[f] in ('0','1') and a[f]!=p[f]];vals=[]
                for mask in product((0,1),repeat=len(fs)):
                    q=list(p)
                    for f,x in zip(fs,mask):
                        if x:q[f]=a[f]
                    gain0=[u-v for u,v in zip(ep(tuple(q)),ep(p))];vals.append(sum(mask)*den-sum((y-zs.get(h,0))*gain0[s] for s,y,zs in terms));stats['rational_row_patterns']+=1
                num+=min(vals)
            lb=max(0,-((-num)//den));assert num==dual['numerator'] and lb==dual['certified_lower']==j['rational_lower'];assert max(lb,old['lower'])==j['retained_lower'];assert min(old['upper'],j['mip_incumbent'] if j['mip_incumbent'] is not None else old['upper'])==j['retained_upper'];assert j['retained_lower']<=j['retained_upper'];stats['certificates']+=1
            summ.append({a:j[a] for a in ['dataset','k','old_lower','old_upper','rational_lower','mip_status','mip_incumbent','witness_verification','retained_lower','retained_upper','exact_by_checked_bound']})
    return dict(stats),summ
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args()
    for f,m in json.loads((a.root/'inputs'/'INPUT_MANIFEST.json').read_text()).items():assert hashlib.sha256((a.root/'inputs'/f).read_bytes()).hexdigest()==m['sha256']
    stats,summary=verify(a.root,a.out);(a.out/'independent_qa.json').write_text(json.dumps({'status':'PASS','counts':stats},indent=2)+'\n');print(stats)
    with (a.out/'comparison.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(summary[0]));w.writeheader();w.writerows(summary)
