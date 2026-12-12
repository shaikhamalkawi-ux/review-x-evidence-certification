"""Withdrawal of disclosed evidence blocks, keeping cohort and coding rule fixed.
The reference is already examined. No semantic error or search-completeness claim.
Uses only Python standard library and the existing finite-table engine.
"""
import argparse, json
from pathlib import Path
from collections import defaultdict
from itertools import accumulate
from finite_claims import Engine
from disclosure_verify import validate,read_csv,require,MODES

def prepare(spec,ref,init,groups):
    f,c,raw,base=validate(spec,ref,init,{'fields':dict.fromkeys(spec['fields'],1),'row':0},MODES[1]);e=Engine(f,c)
    require(len(groups)==len(raw) and all(isinstance(x,str) and x.strip() for x in groups),'explicit block ID per row required')
    block=defaultdict(list)
    for i,g in enumerate(groups):block[g].append(i)
    return e,raw,base,dict(block)

def metrics(e,base,p,block):
    L,U=e.totals(p);C=len(L);loss={}
    for g,ids in block.items():
        a=[0]*C;b=[0]*C
        for i in ids:
            l,u,_=e.local(p[i]);l0,u0,_=e.local(base[i])
            for j in range(C):a[j]+=l[j]-l0[j];b[j]+=u0[j]-u[j]
        loss[g]=(a,b)
    return L,U,loss

def summarize(e,base,p,block):
    L,U,loss=metrics(e,base,p,block);states=e.states(L,U);out=[]
    for j,(c,s) in enumerate(zip(e.claims,states)):
        one_l=L[j]-max(v[0][j] for v in loss.values());one_u=U[j]+max(v[1][j] for v in loss.values())
        r=None;critical=[];witness=[]
        if s!='UNRESOLVED':
            side=0 if s=='TRUE' else 1;need=L[j] if s=='TRUE' else 1-U[j]
            order=sorted(loss,key=lambda g:(-loss[g][side][j],g));v=[loss[g][side][j] for g in order]
            critical=[g for g in order if loss[g][side][j]>=need]
            r=next((k for k,z in enumerate(accumulate(v),1) if z>=need),None)
            witness=order[:r] if r is not None else []
        out.append(dict(id=c['id'],state=s,lower=L[j],upper=U[j],one_block_lower=one_l,one_block_upper=one_u,first_loss=r,critical_blocks=critical,first_loss_witness=witness))
    return out

def build_guarded(e,raw,base,block):
    """Feasible inclusion-minimal in row-major code order for the stated guard."""
    p=raw.copy();rl,ru=e.totals(raw);st=e.states(rl,ru);C=len(st)
    full=summarize(e,base,raw,block)
    guards={j for j,x in enumerate(full) if x['state']!='UNRESOLVED' and not x['critical_blocks']}
    L,U,loss=metrics(e,base,p,block);group={i:g for g,ids in block.items() for i in ids}
    def feasible():
        if e.states(L,U)!=st:return False
        if any((L[j],U[j])!=(rl[j],ru[j]) for j,s in enumerate(st) if s=='UNRESOLVED'):return False
        return all(L[j]-max(v[0][j] for v in loss.values())>0 if st[j]=='TRUE' else U[j]+max(v[1][j] for v in loss.values())<=0 for j in guards)
    def change(i,q):
        g=group[i];a,b,_=e.local(p[i]);c,d,_=e.local(q)
        for j in range(C):
            L[j]+=c[j]-a[j];U[j]+=d[j]-b[j];loss[g][0][j]+=c[j]-a[j];loss[g][1][j]+=b[j]-d[j]
        p[i]=q
    for i in range(len(raw)):
        for j,v in enumerate(raw[i]):
            if v==base[i][j]:continue
            old=p[i];new=old[:j]+(base[i][j],)+old[j+1:];change(i,new)
            if not feasible():change(i,old)
    require(feasible(),'guard construction failed');return p,sorted(guards)

def witness_rows(e,ref,base,p):
    return [dict(row=i,unit_id=ref[i]['unit_id'],source_locator=ref[i]['source_locator'],field=f,value=v) for i,q in enumerate(p) for j,(f,v) in enumerate(zip(e.fields,q)) if v!=base[i][j]]
def from_witness(e,raw,base,w):
    p=[list(q) for q in base];seen=set()
    for x in w:
        i=x['row'];j=e.fields.index(x['field']);require(type(i)==int and 0<=i<len(raw) and (i,j) not in seen and base[i][j]=='?' and raw[i][j] in ('0','1') and raw[i][j]==x['value'],'invalid witness cell');seen.add((i,j));p[i][j]=x['value']
    return list(map(tuple,p))
def main():
    a=argparse.ArgumentParser(description=__doc__);a.add_argument('spec');a.add_argument('reference');a.add_argument('initial');a.add_argument('blocks',help='CSV unit_id,block_id, same order as reference');a.add_argument('output');a.add_argument('--witness',help='Existing verified disclosure certificate JSON (optional)');a=a.parse_args()
    s=json.loads(Path(a.spec).read_text());r=read_csv(a.reference);b=read_csv(a.initial);g=read_csv(a.blocks);require([x['unit_id'] for x in g]==[x['unit_id'] for x in r],'block map identity mismatch');e,raw,base,block=prepare(s,r,b,[x['block_id'] for x in g]);p,guards=build_guarded(e,raw,base,block)
    result={'scope':'Fixed cohort and initial domains; block withdrawal, not study removal or actual errors. Guarded witness feasible, not certified globally minimal.','guarded_claims':[e.claims[j]['id'] for j in guards],'full':summarize(e,base,raw,block),'guarded':summarize(e,base,p,block),'witness':witness_rows(e,r,base,p)}
    if a.witness:
        from disclosure_verify import verify
        c=json.loads(Path(a.witness).read_text());verify(s,r,b,c);q=from_witness(e,raw,base,c['witness']);result['supplied_witness']=summarize(e,base,q,block)
    Path(a.output).write_text(json.dumps(result,indent=2)+'\n')
if __name__=='__main__':main()
