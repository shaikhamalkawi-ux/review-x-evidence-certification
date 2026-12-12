#!/usr/bin/env python3
"""Exact counts and membership in minimum disclosures for frozen REVIEW-X R57.
No original source rows emitted; no solver or semantic recoding.
"""
from pathlib import Path
from collections import Counter, defaultdict
from itertools import product, combinations
from functools import lru_cache
from math import comb, log10
import argparse,csv,hashlib,io,json,random,zipfile
import verify_source_projection as projection

def require(x,msg):
    if not x: raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
PINS={'paper':'699fd3d0f34bf4feb3be600ac07dd391faac006782691e3ce1681a915d6f8243','replay':'a81099cbde18748d72c42b7ce0560c3ef60d5b3f88d0a748fdb3691716bc89c8'}
def read_csv(b):return list(csv.DictReader(io.StringIO(b.decode('utf-8-sig'))))
class Case:
    def __init__(self,z,name,source,raw=None):
        r,a,b=[read_csv(z.read(f'inputs/{name}/{f}.csv')) for f in ('reference','initial','blocks')];spec=json.loads(z.read(f'inputs/{name}/spec.json'))
        self.fields=spec['fields'];self.claims=spec['claims'];self.n=len(r);self.ids=[x['unit_id'] for x in r];self.groups=[x['block_id'] for x in b];self.raw=[''.join(x[f] for f in self.fields) for x in r];self.base='?'*len(self.fields)
        require(self.ids==[x['unit_id'] for x in a]==[x['unit_id'] for x in b] and len(set(self.ids))==self.n,'identity');require(all(''.join(x[f] for f in self.fields)==self.base for x in a),'initial');require(all(x['offset']==0 for x in self.claims),'offset')
        src={x['unit_id']:x for x in source};require(set(src)==set(self.ids),'source identity')
        for i,x in enumerate(r):
            y=src[x['unit_id']];require(y['source_locator']==x['source_locator'] and y['block_id']==self.groups[i] and ''.join(y[f] for f in self.fields)==self.raw[i],'source mismatch')
            if raw is not None:require(all(raw[x['unit_id']][f]==x[f+'_response'] for f in self.fields),'literal response')
        self.keys=list(map(''.join,product('01',repeat=len(self.fields))));self.full=self.bounds(self.raw);self.states=self.state(self.full);self.blocks=len(set(self.groups));self.radii={j:next((k for k in range(1,self.blocks+1) if not self.survive(self.raw,j,k)),self.blocks+1) for j,s in enumerate(self.states) if s!='U'}
    @lru_cache(None)
    def extrema(self,p):
        ts=[q for q in self.keys if all(a=='?' or a==b for a,b in zip(p,q))];require(bool(ts),'empty domain');v=[[c['table'][q] for q in ts] for c in self.claims];return tuple((min(x),max(x)) for x in v)
    def bounds(self,pp):
        h=Counter(pp);return tuple(tuple(sum(n*self.extrema(p)[j][s] for p,n in h.items()) for s in (0,1)) for j in range(len(self.claims)))
    @staticmethod
    def state(bounds):return tuple('T' if l>0 else 'F' if u<=0 else 'U' for l,u in bounds)
    def survive(self,pp,j,k):
        s=self.states[j];require(s!='U','not determinate');side=int(s=='F');sign=1 if s=='T' else -1;v0=self.extrema(self.base)[j][side];losses=defaultdict(int);margin=0
        for p,g in zip(pp,self.groups):
            v=self.extrema(p)[j][side];losses[g]+=sign*(v-v0);margin+=sign*v
        require(min(losses.values())>=0,'negative loss');return margin-sum(sorted(losses.values(),reverse=True)[:k])>=int(s=='T')
    def check(self,pp,k,cost):
        require(len(pp)==self.n and all(all(a=='?' or a==b for a,b in zip(p,r)) for p,r in zip(pp,self.raw)),'witness source');require(sum(len(p)-p.count('?') for p in pp)==cost,'cost');b=self.bounds(pp);require(self.state(b)==self.states,'nominal states');require(all(b[j]==self.full[j] for j,s in enumerate(self.states) if s=='U'),'unresolved endpoints');require(all(self.survive(pp,j,min(k,r-1)) for j,r in self.radii.items()),'capped survival');return sum(self.survive(pp,j,k) for j in self.radii)

def classify(n,q):
    require(0<=q<=n,'quota capacity');return comb(n,q),('mandatory' if q==n else 'never' if q==0 else 'optional')
def exhaustive_quota_test():
    checks=0
    for n in range(8):
        for q in range(n+1):
            sets=list(map(set,combinations(range(n),q)));count,cls=classify(n,q);require(len(sets)==count,'comb count')
            for j in range(n):
                inc=sum(j in w for w in sets);require(('mandatory' if inc==count else 'never' if inc==0 else 'optional')==cls,'membership');require(count-inc==(comb(n-1,q) if q<=n-1 else 0),'exclusion');checks+=1
    return checks

def pfal(c):
    require(c.fields==['energy','water'] and c.n==689 and c.blocks==125,'PFAL spec');require(Counter(c.raw)=={'00':648,'01':5,'10':35,'11':1},'PFAL counts')
    for b in c.keys:
        e,w=map(int,b);require([x['table'][b] for x in c.claims]==[e,2*e-1,w,2*w-1,e*w,2*e*w-1],'PFAL claims')
    require(c.states==('T','F','T','F','T','F'),'PFAL states');joint=c.raw.index('11');en=[i for i,p in enumerate(c.raw) if p[0]=='0'];wa=[i for i,p in enumerate(c.raw) if p[1]=='0'];q=c.n//2+1;cost=2*q+2;require(q==345 and cost==692 and len(en)==653 and len(wa)==683,'PFAL exact quota')
    def make(es,ws):
        es,ws=set(es),set(ws);return ['11' if i==joint else ('0' if i in es else '?')+('0' if i in ws else '?') for i in range(c.n)]
    for t in range(24):
        rng=random.Random(57001+t);c.check(make(rng.sample(en,q),rng.sample(wa,q)),0,cost)
    # Every optimum must have q zeros per attribute and unique joint-positive pair.
    # Any two q-subsets yield >=q known joint nonmatches, so the quota family is exact.
    for ls in (en,wa):require(0<q<len(ls),'PFAL optional')
    num=comb(len(en),q)*comb(len(wa),q)
    return {'nominal_cost':cost,'known_coordinates':1378,'mandatory':2,'optional':1336,'never_in_optimum':40,'optimal_witness_count':str(num),'log10_count':log10(num),'witness_instances_checked':24,'scope':'k=0 only; two unique joint-positive cells mandatory in every feasible nominal witness; zeros optional in minimum-cost family.'}

def jupyter(c,table):
    require(c.fields==list('ABC') and c.n==146==c.blocks and c.groups==c.ids,'Jupyter singleton identity');h=Counter(c.raw);P=(5,11,14);M=(6,9,12,15);groups=('00','01','10','11');require(c.states.count('U')==1 and c.states[8]=='U' and c.full[8]==(0,2),'Jupyter unresolved')
    for b in c.keys:
        a,d,e=map(int,b);v=[a,2*a-1,d,e]
        for g in groups:
            m=int(b[1:]==g);v.extend([m,m*a,m*(2*a-1)])
        require(v==[x['table'][b] for x in c.claims],'claim definition')
    require([c.radii[j] for j in P]==[11,15,8] and [c.radii[j] for j in M]==[22,2,2,1],'weighted radii')
    # Re-derive local equality menus by independent truth-table enumeration.
    rowmin=0;options=0;ini=c.extrema(c.base)
    for r,n in h.items():
        d={}
        for p in map(''.join,product(*[('?',) if x=='?' else ('?',x) for x in r])):
            ex=c.extrema(p);d[p]=3-p.count('?')-sum(ex[j][0]-ini[j][0] for j in P)-2*sum(ini[j][1]-ex[j][1] for j in M);options+=1
        mn=min(d.values());rowmin+=n*mn;expected={r,'0??'} if r[0]=='0' else {r,'?'+r[1:]} if r[0]=='1' else {r}
        require({p for p,v in d.items() if v==mn}==expected and mn==(-7 if r[0]=='0' else -4),'equality menus')
    require(rowmin==-872 and options==72,'certificate local terms');out=[];samples=0;membership_checks=0
    for k in range(c.n+1):
        cap={j:min(k,r-1) for j,r in c.radii.items()};quota=[];N=1;cost=196;mandatory=196;optional=0;never=0
        for i,g in enumerate(groups):
            neg=[j for j,r in enumerate(c.raw) if r=='0'+g];pos=[j for j,r in enumerate(c.raw) if r=='1'+g];unk=h['?'+g];q=len(pos)+unk+2*cap[M[i]];t=1+cap[5+3*i] if pos else 0
            for ls,v,fields in [(neg,q,(1,2)),(pos,t,(0,))]:
                count,cls=classify(len(ls),v);N*=count;cost+=len(fields)*v;n=len(ls)*len(fields)
                if cls=='mandatory':mandatory+=n
                elif cls=='optional':optional+=n
                else:never+=n
                for _ in ls:
                    inc=comb(len(ls)-1,v-1) if v else 0;exc=comb(len(ls)-1,v) if v<len(ls) else 0;require(inc+exc==count and ('mandatory' if exc==0 else 'never' if inc==0 else 'optional')==cls,'quota membership');membership_checks+=1
                quota.append((ls,v,fields))
        require(cost==rowmin+sum(1+cap[j] for j in P)+2*sum(c.n+2*cap[j] for j in M)==int(table[k]['exact_cost']),'exact cost');require(mandatory+optional+never==422 and mandatory<=cost<=mandatory+optional,'partition')
        # Different choices of identities at the same quotas have identical pattern histograms.
        for order in range(4):
            pp=[list('0??' if r[0]=='0' else '?'+r[1:]) for r in c.raw];rng=random.Random(57000+4*k+order)
            for ls,v,fields in quota:
                chosen=ls[:v] if order==0 else (ls[-v:] if v else []) if order==1 else rng.sample(ls,v)
                for i in chosen:
                    for f in fields:pp[i][f]=c.raw[i][f]
            prot=c.check(list(map(''.join,pp)),k,cost);require(prot==int(table[k]['protected_of_15']),'protection');samples+=1
        out.append({'budget':k,'exact_cost':cost,'mandatory':mandatory,'optional':optional,'never_in_optimum':never,'optimal_witness_count':str(N),'log10_count':log10(N),'protected_of_15':prot})
    require(out[0]['mandatory']==216 and out[0]['optional']==206 and all(x['optimal_witness_count']=='1' for x in out[21:]),'endpoints')
    return out,{'budgets':len(out),'witness_instances_checked':samples,'nominal_claim_checks':samples*16,'capped_claim_checks':samples*15,'local_options':options,'quota_identity_checks':membership_checks}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('--paper',type=Path,required=True);p.add_argument('--sources',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    require(sha(a.paper.read_bytes())==PINS['paper'],'R57-EP1 SHA');stats=projection.audit(a.sources);pf=projection.pfal(a.sources/'PFAL_meta_analysis_dataset.xlsx');ju,raw=projection.jupyter(a.sources/'data_extraction_forms.zip')
    with zipfile.ZipFile(a.paper) as z:
        require(z.testzip() is None,'paper CRC');r=z.read('private_replay/REVIEW_X_R56_Compact_Comparator_Replay_PRIVATE.zip');require(sha(r)==PINS['replay'],'replay SHA');table=read_csv(z.read('private_replay/JUPYTER_ALL_BUDGETS.csv'));require(len(table)==147 and [int(x['budget']) for x in table]==list(range(147)),'frontier table')
        with zipfile.ZipFile(io.BytesIO(r)) as zr,zipfile.ZipFile(io.BytesIO(zr.read('baseline/R55_Reviewer_Replay_PRIVATE.zip'))) as y:
            require(zr.testzip() is None and y.testzip() is None,'replay CRC');res_p=pfal(Case(y,'PFAL',pf));res_j,qa=jupyter(Case(y,'Jupyter',ju,raw),table)
    data={'status':'PASS_PRIVATE_CANDIDATE','input_sha256':PINS,'source_projection':stats,'PFAL':res_p,'Jupyter':res_j,'QA':{**qa,'small_exhaustive_membership_checks':exhaustive_quota_test(),'source_codes_matched':1816,'source_locators_matched':835,'block_ids_matched':835,'literal_responses_matched':438},'boundary':'Counts of distinct coordinate subsets, not probabilities, independent review samples, or semantic coding verification. All 147 budgets Jupyter v1 only. PFAL k=0 only. No manuscript or frozen results changed.'}
    (a.out/'OPTIMAL_WITNESS_FAMILY.json').write_text(json.dumps(data,indent=2)+'\n')
    with (a.out/'JUPYTER_OPTIMUM_FAMILY_ALL_BUDGETS.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(res_j[0]));w.writeheader();w.writerows(res_j)
    print(json.dumps({'PFAL':{k:v for k,v in res_p.items() if k!='optimal_witness_count'},'Jupyter_selected':[res_j[k] for k in (0,1,2,3,5,10,21)],'QA':data['QA']},indent=2))
if __name__=='__main__':main()
