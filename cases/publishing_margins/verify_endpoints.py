#!/usr/bin/env python3
"""Check persisted endpoint certificates against original published margins."""
import csv,json,itertools
from pathlib import Path
p=Path(__file__).resolve().parent
raw={r['strand']:r for r in csv.DictReader((p/'source_margins.csv').open())}
claims=list(csv.DictReader((p/'claim_bounds.csv').open()))
cert=json.loads((p/'endpoint_witnesses.json').read_text())
assert cert['cell_order']==['000','001','010','011','100','101','110','111']
fields=['quantitative','questionnaire','correlation']
cells=list(itertools.product((0,1),repeat=3))
nchecks=0
for q in claims:
    scope=q['scope']; pred=q['predicate']; cols=[fields.index(f) for f in pred.split(' & ')]
    assert int(q['threshold'])==int(q['n'])//2+1
    obj=cert['witnesses'][scope+'::'+pred]
    for label,bound in [('lo_witness','lower'),('hi_witness','upper')]:
        block=obj[label] if scope=='All five strands' else {scope:obj[label]}
        assert set(block)==(set(raw) if scope=='All five strands' else {scope})
        count=0
        for strand,t in block.items():
            r=raw[strand]; assert len(t)==8 and all(type(v) is int and v>=0 for v in t)
            assert sum(t)==int(r['n'])
            for i,f in enumerate(fields):assert sum(t[j] for j,c in enumerate(cells) if c[i])==int(r[f])
            count+=sum(t[j] for j,c in enumerate(cells) if all(c[i] for i in cols))
        assert count==int(q[bound]); nchecks+=1
    expected='CERTIFIED_TRUE' if int(q['lower'])>=int(q['threshold']) else 'CERTIFIED_FALSE' if int(q['upper'])<int(q['threshold']) else 'UNRESOLVED'
    assert q['state']==expected
assert nchecks==84
print('PASS: 84 persisted endpoint certificates, 42 threshold states')
