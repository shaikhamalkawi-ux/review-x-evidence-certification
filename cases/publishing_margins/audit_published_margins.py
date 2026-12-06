#!/usr/bin/env python3
"""Exact aggregate-only audit of Ang et al. Table 1, DOI 10.1002/leap.2036.
Only the three admitted per-study marginal counts are used. Endpoint tables
are feasible hypothetical completions, not observed individual study codes.
"""
from pathlib import Path
import csv,itertools,json
ROOT=Path(__file__).resolve().parent
FIELDS=['quantitative','questionnaire','correlation']
CELLS=list(itertools.product((0,1),repeat=3))
PREDICATES=[p for k in (1,2,3) for p in itertools.combinations(range(3),k)]

def intersections(t):
    return {p:sum(x for c,x in zip(CELLS,t) if all(c[i] for i in p)) for p in PREDICATES}

def completions(n,a,b,c):
    # All A,B 2x2 tables; allocate the C matches among the four AB cells.
    for ab in range(max(0,a+b-n),min(a,b)+1):
        caps=(n-a-b+ab,b-ab,a-ab,ab)
        for c0 in range(min(c,caps[0])+1):
            for c1 in range(min(c-c0,caps[1])+1):
                for c2 in range(min(c-c0-c1,caps[2])+1):
                    c3=c-c0-c1-c2
                    if 0<=c3<=caps[3]:
                        yield tuple(v for k,j in zip(caps,(c0,c1,c2,c3)) for v in (k-j,j))

def analyze(n,counts):
    seen={p:{} for p in PREDICATES}; n_tables=0
    assert all(0<=k<=n for k in counts)
    for t in completions(n,*counts):
        assert sum(t)==n and min(t)>=0
        v=intersections(t)
        assert [v[(i,)] for i in range(3)]==list(counts)
        n_tables+=1
        for p,k in v.items(): seen[p].setdefault(k,t)
    assert n_tables
    out={}
    for p,s in seen.items():
        lo,hi=min(s),max(s)
        # Separate analytic formula; exact sharpness checked by enumeration.
        assert (lo,hi)==(max(0,sum(counts[i] for i in p)-(len(p)-1)*n),min(counts[i] for i in p))
        assert set(s)==set(range(lo,hi+1))
        out[p]={'lo':lo,'hi':hi,'lo_witness':s[lo],'hi_witness':s[hi]}
    return out,n_tables

def state(lo,hi,n): return 'CERTIFIED_TRUE' if lo>n//2 else 'CERTIFIED_FALSE' if hi<=n//2 else 'UNRESOLVED'

def main():
    rows=list(csv.DictReader((ROOT/'source_margins.csv').open()))
    data=[(r['strand'],int(r['n']),tuple(int(r[f]) for f in FIELDS)) for r in rows]
    N=sum(x[1] for x in data); totals=tuple(sum(x[2][i] for x in data) for i in range(3))
    assert (N,totals)==(89,(78,62,52))
    by={}; count_tables={}
    for label,n,cs in data: by[label],count_tables[label]=analyze(n,cs)
    # Pooled analytical enclosure is the comparison baseline, not the observed joint table.
    # Exact stratified witnesses are concatenations of independently feasible tables.
    records=[]; witnesses={};
    for label,n,cs in data:
        for p,s in by[label].items():
            pred=' & '.join(FIELDS[i] for i in p)
            records.append(dict(scope=label,n=n,predicate=pred,threshold=n//2+1,lower=s['lo'],upper=s['hi'],state=state(s['lo'],s['hi'],n),pooled_lower='',pooled_upper=''))
            witnesses[f'{label}::{pred}']={k:list(s[k]) for k in ('lo_witness','hi_witness')}
    for p in PREDICATES:
        pred=' & '.join(FIELDS[i] for i in p)
        lo=sum(by[label][p]['lo'] for label,_,_ in data); hi=sum(by[label][p]['hi'] for label,_,_ in data)
        pooled=(max(0,sum(totals[i] for i in p)-(len(p)-1)*N),min(totals[i] for i in p))
        assert pooled[0]<=lo<=hi<=pooled[1]
        w={}
        for k,expected in [('lo_witness',lo),('hi_witness',hi)]:
            w[k]={label:list(by[label][p][k]) for label,_,_ in data}
            assert sum(intersections(t)[p] for t in w[k].values())==expected
        witnesses[f'All five strands::{pred}']=w
        records.append(dict(scope='All five strands',n=N,predicate=pred,threshold=N//2+1,lower=lo,upper=hi,state=state(lo,hi,N),pooled_lower=pooled[0],pooled_upper=pooled[1]))
    assert len(records)==42
    q=[r for r in records if r['scope']=='All five strands' and r['predicate']=='quantitative & questionnaire'][0]
    assert (q['lower'],q['upper'],q['state'])==(51,57,'CERTIFIED_TRUE')
    triple=[r for r in records if r['scope']=='All five strands' and r['predicate']=='quantitative & questionnaire & correlation'][0]
    assert (triple['lower'],triple['upper'],triple['pooled_lower'],triple['pooled_upper'],triple['state'])==(17,46,14,52,'UNRESOLVED')
    with (ROOT/'claim_bounds.csv').open('w',newline='') as f:
        writer=csv.DictWriter(f,fieldnames=list(records[0]));writer.writeheader();writer.writerows(records)
    (ROOT/'endpoint_witnesses.json').write_text(json.dumps({'cell_order':[''.join(map(str,x)) for x in CELLS],'interpretation':'Hypothetical admissible completions, not observed study-level data.','witnesses':witnesses},indent=2)+'\n')
    summary={'source_doi':'10.1002/leap.2036','n':N,'counts':dict(zip(FIELDS,totals)),'feasible_tables_by_strand':count_tables,'total_enumerated_tables':sum(count_tables.values()),'claim_checks':len(records),'endpoint_checks':2*len(records),'status':'PASS conditional on admitted published margins','all_strands':[r for r in records if r['scope']=='All five strands'],'pair_by_strand':[r for r in records if r['scope']!='All five strands' and r['predicate']=='quantitative & questionnaire'],'source_hold':'HTML Table 1 test-score count 19 in assessment efficacy and evaluation (n=12) conflicts with literal per-study count; not used; supplement/PDF reconciliation required. No source error asserted.'}
    (ROOT/'summary.json').write_text(json.dumps(summary,indent=2)+'\n'); print(json.dumps(summary,indent=2))
if __name__=='__main__':main()
