#!/usr/bin/env python3
"""R57 exact-frontier check, using histogram arithmetic and integer local formulas.
No optimizer and no import from either candidate verifier. Pinned original replay,
identical frozen predicates, all-unknown initial domains and one form per block.
This is a separate computational check, not independent human coding.
"""
import argparse,csv,hashlib,io,json,zipfile
from collections import Counter
from itertools import product
from pathlib import Path

def need(test,message):
    if not test: raise ValueError(message)
GROUPS=('00','01','10','11')
PRES=(5,11,14); MAJ=(6,9,12,15)
# signed contributions for complete assignments. Claim order is pinned and tested.
def complete(bits):
    a,b,c=map(int,bits); vals=[a,2*a-1,b,c]
    for g in GROUPS:
        q=int(bits[1:]==g);vals.extend([q,q*a,q*(2*a-1)])
    return vals

def local(p):
    a,b,c=p; a0=int(a=='1');a1=int(a!='0')
    lo=[a0,2*a0-1,int(b=='1'),int(c=='1')]
    hi=[a1,2*a1-1,int(b!='0'),int(c!='0')]
    for g in GROUPS:
        l=int(p[1:]==g);u=int(all(x=='?' or x==y for x,y in zip(p[1:],g)))
        lo.extend([l,l*a0,l if a0 else -u]);hi.extend([u,u*a1,u if a1 else -l])
    return lo,hi

def opts(p):return map(''.join,product(*[('?',) if x=='?' else ('?',x) for x in p]))
def total(hist):
    return tuple(tuple(sum(n*local(p)[s][j] for p,n in hist.items()) for j in range(16)) for s in (0,1))
def states(bounds):return tuple('T' if l>0 else 'F' if u<=0 else 'U' for l,u in zip(*bounds))
def worst(hist,j,s,k):
    # For a given direction, restore the k largest local margin losses.
    # Histogram arithmetic: no row expansion, no sorting of source IDs.
    side=0 if s=='T' else 1;sign=1 if s=='T' else -1
    v=sign*total(hist)[side][j];base=local('???')[side][j];loss=Counter()
    for p,n in hist.items():loss[sign*(local(p)[side][j]-base)]+=n
    need(min(loss)>=0,'domain enlargement must not improve certification')
    for d in sorted(loss,reverse=True):
        take=min(k,loss[d]);v-=take*d;k-=take
    return v

def holds(hist,j,s,k):return worst(hist,j,s,k)>=int(s=='T')
def run(replay,frontier):
    need(hashlib.sha256(replay.read_bytes()).hexdigest()=='a81099cbde18748d72c42b7ce0560c3ef60d5b3f88d0a748fdb3691716bc89c8','replay SHA')
    with zipfile.ZipFile(replay) as z,zipfile.ZipFile(io.BytesIO(z.read('baseline/R55_Reviewer_Replay_PRIVATE.zip'))) as y:
        def rows(n):return list(csv.DictReader(io.StringIO(y.read('inputs/Jupyter/'+n+'.csv').decode('utf-8-sig'))))
        r=rows('reference');a=rows('initial');b=rows('blocks');spec=json.loads(y.read('inputs/Jupyter/spec.json'))
        ids=[x['unit_id'] for x in r];n=len(ids);raw=[''.join(x[f] for f in 'ABC') for x in r]
        need(n==146==len(set(ids)) and ids==[x['unit_id'] for x in a]==[x['unit_id'] for x in b]==[x['block_id'] for x in b],'fixed singleton blocks')
        need(all(''.join(x[f] for f in 'ABC')=='???' for x in a),'initial domains')
        for bits in map(''.join,product('01',repeat=3)):need(complete(bits)==[x['table'][bits] for x in spec['claims']],'claim truth table')
        need(all(x['offset']==0 for x in spec['claims']),'zero offsets')
        h=Counter(raw);full=total(h);ss=states(full);need(ss.count('U')==1 and ss[8]=='U' and (full[0][8],full[1][8])==(0,2),'unresolved endpoint')
        radius={j:next((k for k in range(1,n+1) if not holds(h,j,s,k)),n+1) for j,s in enumerate(ss) if s!='U'}
        need([radius[j] for j in PRES]==[11,15,8] and [radius[j] for j in MAJ]==[22,2,2,1],'full radii')
        # Unscaled integer Lagrangian: gains relative to ???. Enumerate every local option.
        base=local('???');mins={};allowed={};local_count=0
        for p in sorted(h):
            adj={}
            for q in opts(p):
                l,u=local(q);adj[q]=sum(v!='?' for v in q)-sum(l[j]-base[0][j] for j in PRES)-2*sum(base[1][j]-u[j] for j in MAJ);local_count+=1
            mins[p]=min(adj.values());allowed[p]=sorted(q for q in adj if adj[q]==mins[p])
            need(mins[p]==(-7 if p[0]=='0' else -4),'adjusted row minimum')
            need(allowed[p]==sorted([p,'0??'] if p[0]=='0' else [p,'?'+p[1:]] if p[0]=='1' else [p]),'zero-slack local menu')
        row_term=sum(h[p]*mins[p] for p in h);need(row_term==-872,'row term')
        tab=list(csv.DictReader(frontier.open(newline='')));need(len(tab)==147,'budget coverage')
        result=[];ncheck=0;wcheck=0
        for k,row in enumerate(tab):
            need(int(row['budget'])==k,'budget identity');cap={j:min(k,r-1) for j,r in radius.items()}
            selected=Counter()
            for i,g in enumerate(GROUPS):
                neg,pos,unk=[h[a+g] for a in '01?'];a=pos+unk+2*cap[6+3*i];p=1+cap[5+3*i] if pos else 0
                need(0<=a<=neg and 0<=p<=pos,'capacity')
                selected['0'+g]+=a;selected['0??']+=neg-a;selected['1'+g]+=p;selected['?'+g]+=pos-p+unk
            bounds=total(selected);need(states(bounds)==ss and (bounds[0][8],bounds[1][8])==(0,2),'nominal state/endpoint');ncheck+=16
            for j,s in enumerate(ss):
                if s!='U':need(holds(selected,j,s,cap[j]),'capped worst subset');wcheck+=1
            prot=sum(holds(selected,j,s,k) for j,s in enumerate(ss) if s!='U')
            cost=sum(n*sum(c!='?' for c in p) for p,n in selected.items());lb=row_term+sum(1+cap[j] for j in PRES)+2*sum(n+2*cap[j] for j in MAJ)
            need(cost==lb==int(row['exact_cost']) and prot==int(row['protected_of_15']),'frontier certificate')
            result.append({'k':k,'cost':cost,'protected':prot,'protected_at_one':sum(holds(selected,j,s,1) for j,s in enumerate(ss) if s!='U')})
        need(result[0]['protected_at_one']==8,'all nominal minimizers have this histogram')
        need(all(x['cost']==422 for x in result[21:]),'saturation')
        return {'status':'PASS','budgets':147,'row_pattern_options_checked':local_count,'nominal_checks':ncheck,'capped_checks':wcheck,'costs':[x['cost'] for x in result],'full_budget_protected':[x['protected'] for x in result],'nominal_protected_at_one':8,'row_minimum_sum':row_term,'scope':'Frozen histogram and literal predicates; no solver or human recoding.'}
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--replay',type=Path,required=True);p.add_argument('--frontier',type=Path,required=True);a=p.parse_args();print(json.dumps(run(a.replay,a.frontier),indent=2))
