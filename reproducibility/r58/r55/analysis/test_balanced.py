from balanced import *
from collections import defaultdict
from itertools import combinations_with_replacement,combinations
import json,random
from pathlib import Path
checks=defaultdict(int); rng=random.Random(5512)
for n in range(1,6):
 for c in product(range(4),repeat=n):
    states=list(product(*(range(i+1) for i in c)))
    by=defaultdict(list)
    for x in states:by[sum(x)].append(x)
    for m,xs in by.items():
        a=waterfill(c,m)
        for k in range(n+1):
            assert surviving(a,k)==max(surviving(x,k) for x in xs); checks['fixed_total_budget_optimality']+=1
    # All single requirements and a fixed-seed random multi-requirement suite.
    for k in range(n+1):
        for r in range(surviving(c,k)+1):
            m,x,_=minimum(c,[(k,r)])
            assert m==min(sum(y) for y in states if surviving(y,k)>=r);checks['single_requirement_exact_minimum']+=1
    for _ in range(4):
        req=[(k,rng.randrange(surviving(c,k)+1)) for k in rng.sample(range(n+1),min(3,n+1))]
        m,x,_=minimum(c,req)
        assert m==min(sum(y) for y in states if all(surviving(y,k)>=r for k,r in req));checks['multiple_requirement_exact_minimum']+=1
    if sum(c):
        try:minimum(c,[(n,1)]);raise AssertionError('admitted impossible')
        except ValueError:checks['infeasible_rejected']+=1
    checks['capacity_vectors']+=1
print(json.dumps(checks,indent=2));(Path(__file__).resolve().parents[1]/'qa/balanced_tests.json').write_text(json.dumps(checks,indent=2)+'\n')
