from pathlib import Path
from collections import Counter
import itertools,json,copy,csv,io,subprocess
from portable import parse,create,digest,FIELDS,save_json
from verify_certificate import verify,unique
R=Path(__file__).resolve().parents[1]
checks=0;negative=0;fixtures=[]
for n in range(1,5):
 for p in itertools.product('01?',repeat=n):
  for blocks in [list(range(n)),[i//2 for i in range(n)],[0]*n]:
   for rule,t in [(r,'') for r in ('absence','presence','majority')]+[(r,str(t)) for r in ('ge','le') for t in range(n+2)]:
    rows=[dict(claim_id='C',claim='Synthetic predicate',scope='Fixed test',source_version='synthetic',rule=rule,threshold=t,unit_id=str(i),block_id=str(g),match=v,examined='1',source_locator='row '+str(i)) for i,(v,g) in enumerate(zip(p,blocks))]
    obj=create(rows);assert verify(obj)['status']=='PASS';checks+=1
    if checks%47==0:fixtures.append(obj)
for f in ['quick_start.csv','archived_gap_map.csv']:
    if not (R/'examples'/f).exists():continue
    rows=parse((R/'examples'/f).read_bytes().decode('utf-8'));obj=create(rows);assert verify(obj)['status']=='PASS';fixtures.append(obj)
# UTF-8, astral and BMP ordering, escaped quotes, multiline, and formula-like values.
row=fixtures[0]['register'][0];u=[dict(zip(FIELDS,row)) for _ in range(2)]
for r,uid in zip(u,['\U00010000','\ue000']):r.update(claim_id='Unicode',unit_id=uid,block_id=uid,source_locator='=SUM(1,2)\n"Quoted" — مصدر',scope='测试',match='1',examined='1',rule='presence',threshold='')
obj=create(u);assert verify(obj)['status']=='PASS';fixtures.append(obj)
for bad in [[],[['x']],[list(row[:6])+[' X']+list(row[7:])],[list(row[:8])+['2']+list(row[9:])]]:
    try:create([dict(zip(FIELDS,r)) for r in bad])
    except (ValueError,KeyError):negative+=1
    else:raise AssertionError('invalid matrix accepted')
header=','.join(FIELDS)+'\n'
for raw in [header+'"unterminated',header+'x"y',header+'"x"tail',header+'a,b',header.replace('claim_id,claim','claim,claim_id')+'x',header+'\n']:
    try:parse(raw)
    except ValueError:negative+=1
    else:raise AssertionError('invalid CSV accepted')
# Mutations: changed inputs, recomputed hashes with stale results, changed results, omissions, schema, type.
mutations=0
for obj in fixtures:
 for action in ('hash','lower','state','radius','schema','missing_card','input','input_rehash','type','task'):
    o=copy.deepcopy(obj)
    if action=='hash':o['register_sha256']='0'*64
    elif action=='lower':o['cards'][0]['lower']+=1
    elif action=='state':o['cards'][0]['state']='INVALID'
    elif action=='radius':o['cards'][0]['withdrawal_radius']=999
    elif action=='schema':o['schema']='unknown'
    elif action=='missing_card':o['cards'].pop()
    elif action in ('input','input_rehash'):
        o['register'][0][1]='changed claim text'
        if action=='input_rehash':o['register_sha256']=digest(o['register'])
    elif action=='type':o['cards'][0]['units']=True
    else:o['tasks'].append({'bad':True})
    try:verify(o)
    except ValueError:mutations+=1
    else:raise AssertionError(action)
# Trusted anchor rejects even a self-consistent change; duplicate JSON keys fail.
obj=fixtures[-1];rows=[dict(zip(FIELDS,r)) for r in obj['register']];rows[0]['source_locator']='new locator';new=create(rows);assert verify(new)['status']=='PASS'
try:verify(new,obj['register_sha256'])
except ValueError:negative+=1
else:raise AssertionError('anchor mismatch accepted')
try:json.loads('{"a":1,"a":2}',object_pairs_hook=unique)
except ValueError:negative+=1
else:raise AssertionError('duplicate key accepted')
save_json(R/'qa/cross_runtime_fixtures.json',fixtures)
print(json.dumps(dict(independent_checker_cases=checks,invalid_inputs_rejected=negative,certificate_mutations_rejected=mutations,cross_runtime_fixtures=len(fixtures),status='PASS')))
