#!/usr/bin/env python3
"""Cross-check constructive frontier using inherited R55 benchmark/independent truth evaluator.
Uses numpy and pinned private replay. Not an independent human source coding exercise.
"""
import argparse, csv, hashlib, io, json, sys, tempfile, zipfile
from pathlib import Path
import numpy as np

def require(x,msg):
    if not x: raise ValueError(msg)
p=argparse.ArgumentParser();p.add_argument('--replay',type=Path,required=True);p.add_argument('--frontier',type=Path,required=True);a=p.parse_args()
require(hashlib.sha256(a.replay.read_bytes()).hexdigest()=='a81099cbde18748d72c42b7ce0560c3ef60d5b3f88d0a748fdb3691716bc89c8','replay SHA')
with tempfile.TemporaryDirectory() as d:
    root=Path(d)
    with zipfile.ZipFile(a.replay) as z, zipfile.ZipFile(io.BytesIO(z.read('baseline/R55_Reviewer_Replay_PRIVATE.zip'))) as y:
        require(y.testzip() is None,'nested CRC')
        for n in y.namelist():
            dest=(root/n).resolve();require(dest.is_relative_to(root.resolve()),'unsafe path')
        y.extractall(root)
    sys.path.insert(0,str(root/'analysis'));import benchmark as bm;bm.IN=root/'inputs';c=bm.Case('Jupyter')
    with a.frontier.open(newline='') as f: tab=list(csv.DictReader(f))
    require(len(tab)==147 and c.G==146,'cohort')
    raw=[''.join(x) for x in c.raw];checks=0
    for k,r in enumerate(tab):
        require(int(r['budget'])==k,'budget order')
        cap={j:kk for j,_,kk in c.requirements(k)};pp=['0??' if s[0]=='0' else '?'+s[1:] for s in raw]
        for gi,g in enumerate(('00','01','10','11')):
            pos=raw.count('1'+g);unknown=raw.count('?'+g);nn=pos+unknown+2*cap[16+6+3*gi];np0=(1+cap[5+3*gi]) if pos else 0
            for ch,num in [('0',nn),('1',np0)]:
                ids=[i for i,s in enumerate(raw) if s==ch+g];require(len(ids)>=num,'capacity')
                for i in ids[:num]:pp[i]=raw[i]
        ix=np.array([c.pi[tuple(s)] for s in pp]);require(c.feasible(c.gains(ix),c.requirements(k)),'legacy feasible');checks+=c.independently_verify(ix,k)
        require(len(c.witness(ix))==int(r['exact_cost'])==299+sum(min(k,j) for j in (10,14,7))+4*min(k,21)+8*min(k,1),'legacy cost')
    print(json.dumps({'status':'PASS','budgets':len(tab),'legacy_independent_claim_checks':checks,'numpy':np.__version__},indent=2))
