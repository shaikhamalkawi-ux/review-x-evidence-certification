"""Exact three-property disclosure audit of the frozen author-coded register.
Run python joint_disclosure.py --r40 /path/to/R40_AppendixH_ContextValidation --out /path/to/results.
Only the existing R40 source parser is imported; integer calculations below use
no statistical model, sample-independence or prior over completions.
"""
import argparse,csv,hashlib,importlib.util,json
from collections import Counter
from itertools import product
from pathlib import Path
P=tuple(product((0,1),repeat=3))
def profile(v):
    return (sum(v),*[sum(c*p[i] for p,c in zip(P,v)) for i in range(3)],*[sum(c*p[i]*p[j] for p,c in zip(P,v)) for i,j in ((0,1),(0,2),(1,2))],v[-1])
def from_pairs(n,a,b,c,ab,ac,bc,t):
    return (n-a-b-c+ab+ac+bc-t,c-ac-bc+t,b-ab-bc+t,bc-t,a-ab-ac+t,ac-t,ab-t,t)
def bounds(n,a,b,c,ab,ac,bc):
    return max(0,ab+ac-a,ab+bc-b,ac+bc-c),min(ab,ac,bc,n-a-b-c+ab+ac+bc)
def compositions(n,k):
    if k==1:yield (n,);return
    for i in range(n+1):
        for rest in compositions(n-i,k-1):yield (i,*rest)
def run(root,out):
    spec=importlib.util.spec_from_file_location('r40_audit',root/'code/audit.py');mod=importlib.util.module_from_spec(spec);spec.loader.exec_module(mod)
    data,_=mod.load(); rows=mod.majority(mod.group(data)); counts=Counter(tuple(r[k] for k in ('A_small_group','B_both_windows','C_reading_only')) for r in rows)
    actual=tuple(counts[p] for p in P);n,a,b,c,ab,ac,bc,t=profile(actual);assert (n,a,b,c,ab,ac,bc,t)==(27,22,21,19,17,16,16,13)
    # Independent exhaustive enumeration of 3-way count tables, using the known
    # total of A and its complement to limit the search (no formula for pairs).
    singles=[];pair=[]
    for low in compositions(n-a,4):
        for high in compositions(a,4):
            v=low+high;f=profile(v)
            if f[:4]!=(n,a,b,c):continue
            singles.append(v)
            if f[4:7]==(ab,ac,bc):pair.append(v)
    L,U=bounds(n,a,b,c,ab,ac,bc)
    formula=[from_pairs(n,a,b,c,ab,ac,bc,j) for j in range(L,U+1)]
    assert set(pair)==set(formula) and set(v[-1] for v in pair)=={13,14} and actual in pair
    assert (min(v[-1] for v in singles),max(v[-1] for v in singles))==(8,19)
    # Exhaustively check formula for every feasible table for n=0..7.
    families={}
    for m in range(8):
        for v in compositions(m,8):
            f=profile(v);families.setdefault(f[:-1],set()).add(f[-1])
    for key,values in families.items():
        lo,hi=bounds(*key);assert values==set(range(lo,hi+1)),key
    # Fixed cohort; withdrawing a whole cluster means its triple indicator becomes unknown.
    withdrawal=[];neg=[]
    for r in rows:
        q=r['ABC'];lo=t-q;hi=lo+1
        withdrawal.append(dict(study_id=r['study_id'],original_match=q,lower=lo,upper=hi,state='unresolved' if hi>=14 else 'nonmajority',first_follow_row=r['first_follow_row'],first_post_row=r['first_post_row']))
        if not q:neg.append(r['study_id'])
    assert len(neg)==14 and sum(r['state']=='unresolved' for r in withdrawal)==14
    out.mkdir(parents=True,exist_ok=True)
    def csvwrite(name,rs):
        with (out/name).open('w',newline='',encoding='utf8') as f:
            w=csv.DictWriter(f,fieldnames=list(rs[0]));w.writeheader();w.writerows(rs)
    csvwrite('pairwise_completion_witnesses.csv',[dict(pattern=''.join(map(str,p)),observed=x,alternative=y) for p,x,y in zip(P,actual,next(v for v in pair if v!=actual))])
    csvwrite('cluster_withdrawals.csv',withdrawal)
    csvwrite('minimal_nonmajority_witness.csv',[dict(study_id=r['study_id'],A=r['A_small_group'],B=r['B_both_windows'],C=r['C_reading_only'],failed_predicates='|'.join(k for k,x in zip('ABC',[r['A_small_group'],r['B_both_windows'],r['C_reading_only']]) if not x),first_follow_row=r['first_follow_row'],first_post_row=r['first_post_row'],follow_up_source_rows=r['follow_up_source_rows']) for r in rows if not r['ABC']])
    s=dict(source_sha256=mod.SHA,scope='Fixed 27 follow-up clusters of raw Appendix H; no claim about selected meta-analysis or distinct interventions',observed=dict(n=n,A=a,B=b,C=c,AB=ab,AC=ac,BC=bc,ABC=t),single_margin_profiles=len(singles),single_margin_bounds=[8,19],pairwise_margin_profiles=len(pair),pairwise_margin_bounds=[L,U],full_joint_bounds=[t,t],strict_majority_threshold=14,full_joint_state='nonmajority',minimum_negative_cluster_witness_size=14,first_loss_radius=1,critical_single_cluster_withdrawals=len(neg),all_single_cluster_withdrawals=len(withdrawal),closed_form_small_n_family_checks=len(families))
    (out/'summary.json').write_text(json.dumps(s,indent=2)+'\n',encoding='utf8');print(json.dumps(s,indent=2));return s
if __name__=='__main__':
    a=argparse.ArgumentParser();a.add_argument('--r40',required=True,type=Path);a.add_argument('--out',required=True,type=Path);args=a.parse_args();run(args.r40,args.out)
