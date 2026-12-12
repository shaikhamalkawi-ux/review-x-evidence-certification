"""Matched general MILP comparator; no source recoding; private input rights apply.
Run with --root pointing to extracted R55 reviewer replay. The incumbent is independently checked;
solver-reported MIP bounds are not used as certified integer bounds.
"""
import argparse,csv,hashlib,json,math,sys,time
from itertools import product
from pathlib import Path
import numpy as np
import scipy
from scipy.optimize import milp,linprog,Bounds,LinearConstraint
from scipy.sparse import coo_matrix

def build(c,k):
    req=c.requirements(k)
    # Every original admissible row pattern, no grouping or restriction.
    opts=[];byrow=[];byblock=[[] for _ in range(c.G)]
    for i,(a,b) in enumerate(zip(c.raw,c.base)):
        ids=[]; available=[f for f in range(c.d) if a[f] in '01' and a[f]!=b[f]]
        for bit in product((0,1),repeat=len(available)):
            p=list(b)
            for f,on in zip(available,bit):
                if on:p[f]=a[f]
            idx=len(opts);pidx=c.pi[tuple(p)];g=(c.ends[pidx]-c.initial_ends[i]).astype(int)
            assert np.all(g>=0)
            opts.append((i,pidx,sum(bit),int(c.g[i]),g));ids.append(idx);byblock[c.g[i]].append(idx)
        byrow.append(ids)
    n=len(opts);cost=[v[2] for v in opts];integrality=[1]*n;ub=[1]*n
    rows=[];bounds=[];labels=[]
    def append(d,b,label):rows.append(d);bounds.append(b);labels.append(label)
    # >= inequalities, and separate exact row sums
    for q,(j,r,b) in enumerate(req):
        if r==0:continue
        a={i:int(v[4][j]) for i,v in enumerate(opts) if v[4][j]}
        if b==0:append(a,r,('main',q));continue
        t=len(cost);cost.append(0);integrality.append(0);ub.append(np.inf)
        a[t]=-b
        for h,indices in enumerate(byblock):
            s=len(cost);cost.append(0);integrality.append(0);ub.append(np.inf);a[s]=-1
            d={i:-int(opts[i][4][j]) for i in indices if opts[i][4][j]};d[t]=1;d[s]=1
            append(d,0,('block',q,h))
        append(a,r,('main',q))
    def matrix(rr):
        ri=[];ci=[];data=[]
        for i,r in enumerate(rr):
            for j,v in r.items():ri.append(i);ci.append(j);data.append(v)
        return coo_matrix((data,(ri,ci)),shape=(len(rr),len(cost))).tocsc()
    A=matrix(rows);E=matrix([{i:1 for i in row} for row in byrow]);return req,opts,byrow,A,E,np.array(bounds),labels,np.array(cost),np.array(integrality),np.array(ub)

def rational_certificate(c,req,opts,byrow,labels,marginals,den=1000000):
    # y (main), z (block) nonnegative. Enforce z_g <= y and sum z <= k*y exactly.
    # Then y*k - sum z and y-z_g are nonnegative auxiliary coefficients.
    raw={label:max(0.,-float(v)) for label,v in zip(labels,marginals)}
    terms=[];num=0;adjust=[v[2]*den for v in opts]
    for q,(j,r,b) in enumerate(req):
        if not r:continue
        y=max(0,math.ceil(raw[('main',q)]*den)); z=[math.floor(raw.get(('block',q,h),0.)*den) for h in range(c.G)]
        if b:y=max(y,max(z), (sum(z)+b-1)//b)
        else:assert not any(z)
        assert all(0<=x<=y for x in z) and sum(z)<=b*y
        if not y:continue
        num+=y*r
        for i,(_,_,_,h,g) in enumerate(opts):adjust[i]-=(y-z[h])*int(g[j])
        terms.append({'side':j,'required':r,'budget':b,'y':y,'z':{c.groups[h]:x for h,x in enumerate(z) if x}})
    num+=sum(min(adjust[i] for i in row) for row in byrow)
    return {'denominator':den,'numerator':int(num),'certified_lower':max(0,-((-num)//den)),'terms':terms}

def main():
    p=argparse.ArgumentParser();p.add_argument('--root',type=Path,required=True);p.add_argument('--dataset',default='Jupyter');p.add_argument('--k',type=int,required=True);p.add_argument('--seconds',type=float,default=12);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    sys.path.insert(0,str(a.root/'analysis'));import benchmark as bm;bm.IN=a.root/'inputs';c=bm.Case(a.dataset);k=a.k
    for f,m in json.loads((a.root/'inputs/INPUT_MANIFEST.json').read_text()).items():assert hashlib.sha256((a.root/'inputs'/f).read_bytes()).hexdigest()==m['sha256']
    req,opts,byrow,A,E,b,labels,cost,integrality,ub=build(c,k)
    old=json.loads((a.root/'results/hybrid_certificates'/f'{a.dataset}_k{k}_certificate.json').read_text());c.independently_verify(c.from_witness(old['witness']),k)
    # Row variables bounded by row-sum constraints; using nonnegative variables suffices in LP.
    st=time.perf_counter();lp=linprog(cost,A_ub=-A,b_ub=-b,A_eq=E,b_eq=np.ones(len(byrow)),bounds=(0,None),method='highs',options={'time_limit':a.seconds});lptime=time.perf_counter()-st
    dual=None
    if lp.success:dual=rational_certificate(c,req,opts,byrow,labels,lp.ineqlin.marginals);assert dual['certified_lower']<=old['upper']
    st=time.perf_counter();res=milp(cost,integrality=integrality,bounds=Bounds(np.zeros(len(cost)),ub),constraints=[LinearConstraint(A,b,np.inf),LinearConstraint(E,1,1),LinearConstraint(cost,0,old['upper'])],options={'time_limit':a.seconds,'mip_rel_gap':0});miptime=time.perf_counter()-st
    incumbent=None; witness=None; verify='NO_INCUMBENT'
    if res.x is not None:
        try:
            ix=[]
            for row in byrow:
                x=res.x[row];assert np.max(np.abs(x-np.rint(x)))<1e-5 and sum(np.rint(x))==1
                ix.append(opts[row[int(np.argmax(x))]][1])
            w=c.witness(np.array(ix));c.independently_verify(c.from_witness(w),k);incumbent=len(w);assert incumbent<=old['upper'];verify='PASS';witness=w
        except (AssertionError,ValueError):verify='REJECTED'
    if verify!='PASS':incumbent=None;witness=None
    lb=max(old['lower'],dual['certified_lower'] if dual else 0);upper=min(old['upper'],incumbent if incumbent is not None else old['upper']);assert lb<=upper
    out={'dataset':a.dataset,'k':k,'old_lower':old['lower'],'old_upper':old['upper'],'lp_status':int(lp.status),'lp_objective':float(lp.fun) if lp.success else None,'rational_lower':dual['certified_lower'] if dual else None,'mip_status':int(res.status),'mip_message':res.message,'mip_solver_bound_not_certified':float(res.mip_dual_bound) if getattr(res,'mip_dual_bound',None) is not None else None,'mip_incumbent':incumbent,'witness_verification':verify,'retained_lower':lb,'retained_upper':upper,'exact_by_checked_bound':lb==upper,'rows':len(byrow),'pattern_vars':len(opts),'total_vars':len(cost),'robust_inequalities':A.shape[0],'time_limit_seconds':a.seconds,'lp_seconds_local':lptime,'mip_seconds_local':miptime,'scipy':scipy.__version__,'numpy':np.__version__,'dual':dual,'witness':witness}
    (a.out/f'{a.dataset}_k{k}.json').write_text(json.dumps(out,indent=2)+'\n');print(json.dumps({x:y for x,y in out.items() if x not in ['dual','witness']},ensure_ascii=False),flush=True)
if __name__=='__main__':main()
