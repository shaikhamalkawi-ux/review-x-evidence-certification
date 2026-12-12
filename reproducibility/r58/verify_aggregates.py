#!/usr/bin/env python3
"""Replay the exact finite-register arithmetic from frozen aggregate histograms only.
This is a public packaging check, not original-file/source-identity replay.
Anonymous indices are generated, never linked to original records. PFAL block
withdrawal and source-specific witnesses require the authorized private inputs.
"""
import csv,json,sys,math
from pathlib import Path
from collections import Counter
R=Path(__file__).resolve().parent
sys.path.insert(0,str(R/'r57'))
from verify_jupyter_exact_frontier import endpoint, totals, states, options, C, PRES, MAJ, elementary_oracle
sys.path.insert(0,str(R/'r58'))
from check_family_restrictions import stats, scenarios, audit_family, small_oracle

def check(x,msg):
    if not x: raise ValueError(msg)

def main():
    f=json.loads((R/'r57/JUPYTER_EXACT_FRONTIER.json').read_text())
    fam=json.loads((R/'r58/OPTIMAL_WITNESS_FAMILY.json').read_text())
    raw=[p for p,n in sorted(f['raw_pattern_counts'].items()) for _ in range(n)]
    N=len(raw); b=endpoint('???'); full=totals(raw); ss=states(full)
    check(N==146 and sum(c!='?' for p in raw for c in p)==422,'histogram totals')
    check([[full[j],-full[C+j]] for j in range(C)]==f['full_bounds'],'full bounds')
    sides={j:j if s=='T' else C+j for j,s in enumerate(ss) if s!='U'}
    def worst(pp,side,k):
        gains=[endpoint(p)[side]-b[side] for p in pp]
        return sum(endpoint(p)[side] for p in pp)-sum(sorted(gains,reverse=True)[:k])
    radii={j:next((k for k in range(1,N+1) if worst(raw,side,k)<int(ss[j]=='T')),N+1) for j,side in sides.items()}
    check({f['claims'][j]:v for j,v in radii.items()}==f['full_first_loss'],'first loss')
    w={**{j:1 for j in PRES},**{C+j:2 for j in MAJ}}
    rowterm=0
    for p in raw:
        scores={q:sum(x!='?' for x in q)-sum(v*(endpoint(q)[s]-b[s]) for s,v in w.items()) for q in options(p)}
        m=min(scores.values()); rowterm+=m
        check({q for q,v in scores.items() if v==m}==set(f['nominal_allowed_patterns'][p]),'equality menu')
    check(rowterm==-872,'row term')
    base={(i,j) for i,p in enumerate(raw) for j in ((0,) if p[0]=='0' else (1,2))}
    av={(i,j) for i,p in enumerate(raw) for j,c in enumerate(p) if c!='?'}
    check(len(base)==196,'baseline')
    totals_qa=Counter()
    for k in range(147):
        classes=[]
        for g,bits in enumerate(('00','01','10','11')):
            neg=[frozenset({(i,1),(i,2)}) for i,p in enumerate(raw) if p=='0'+bits]
            pos=[frozenset({(i,0)}) for i,p in enumerate(raw) if p=='1'+bits]
            classes.append((neg,len(pos)+raw.count('?'+bits)+2*min(k,radii[6+3*g]-1)))
            if pos: classes.append((pos,1+min(k,radii[5+3*g]-1)))
        num,cost,m,o,a=stats(base,classes,av); ref=fam['Jupyter'][k]
        check((str(num),cost,m,o,a)==(ref['optimal_witness_count'],ref['exact_cost'],ref['mandatory'],ref['optional'],ref['never_in_optimum']),'family')
        cap=lambda j:min(k,radii[j]-1)
        lower=rowterm+sum(1+cap(j) for j in PRES)+sum(2*(N+2*cap(j)) for j in MAJ)
        check(lower==cost==f['complete_frontier'][k]['exact_cost'],'frontier certificate')
        for tag,forbidden,expect in scenarios(base,classes,av):
            n,chosen=audit_family(base,classes,av,forbidden)
            check(bool(n)==expect,'restriction')
            totals_qa['Jupyter_restriction_cases']+=1
            if n:
                pp=[''.join(x if (i,j) in chosen else '?' for j,x in enumerate(p)) for i,p in enumerate(raw)]
                t=totals(pp)
                check(len(chosen)==cost and not chosen&forbidden and states(t)==ss and all(t[j]==full[j] and t[C+j]==full[C+j] for j,s in enumerate(ss) if s=='U'),'nominal witness')
                check(all(worst(pp,side,cap(j))>=int(ss[j]=='T') for j,side in sides.items()),'capped witness')
                protected=sum(worst(pp,side,k)>=int(ss[j]=='T') for j,side in sides.items())
                check(protected==ref['protected_of_15']==f['complete_frontier'][k]['protected_of_15'],'full budget protection')
                totals_qa['Jupyter_feasible']+=1
            else:totals_qa['Jupyter_infeasible_at_minimum']+=1
    p=fam['PFAL']; counts=fam['source_projection']['PFAL']['code_counts']; e=counts['energy']['0']; w0=counts['water']['0']; q=345
    check((e,w0)==(653,683),'PFAL zero quotas')
    check(str(math.comb(e,q)*math.comb(w0,q))==p['optimal_witness_count'] and 2*q+2==p['nominal_cost'] and (2,e+w0,1378-2-e-w0)==(p['mandatory'],p['optional'],p['never_in_optimum']),'PFAL nominal')
    check(math.comb(e-308,q)>0 and e-309<q,'PFAL exclusion boundary')
    totals_qa.update({'Jupyter_exact_budgets':147,'exact_family_counts':148,'small_exhaustive_restrictions':small_oracle(),'small_frontier_lemma_checks':elementary_oracle()})
    print(json.dumps({'status':'PASS_AGGREGATE_ONLY','checks':dict(totals_qa),'scope':__doc__.strip()},indent=2))
if __name__=='__main__': main()
