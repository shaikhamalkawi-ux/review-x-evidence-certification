#!/usr/bin/env python3
"""Check a REVIEW-X Easy Audit v1 JSON export using an independent code path.
Optional --source checks the exact input-file hash; this does not re-extract its cells.
No third-party packages. The certificate verifies the declared literal mapping and
single-claim, uniform-cost derived-record disclosure, not the source coding itself.
"""
import argparse, collections, hashlib, json, re, unicodedata
from pathlib import Path

MISSING={'','?','unknown','unclear','not specified','not reported','not recorded','not available','n/a','na','missing','-','—','not checked','ambiguous'}
def require(x,msg):
    if not x: raise ValueError(msg)
def normalize(x):
    return re.sub(r'\s+',' ',unicodedata.normalize('NFC', '' if x is None else str(x)).strip()).lower()
def field_code(v,c):
    if v is None or normalize(v) in MISSING:return '?'
    labels=[normalize(v)] if c['mode']=='exact' else [normalize(x) for x in re.split('[;,]',v) if normalize(x)]
    if c['target'] in labels or (c['alias'] and c['alias'] in labels):return '1'
    return '?' if not labels or any(x in MISSING for x in labels) or not c['other'] else '0'
def worst(c,k):return sum(sorted(c)[:len(c)-k])
def minimum(c,k,r):
    require(worst(c,k)>=r,'Infeasible protection requirement')
    if r==0:return 0
    if k==0:return r
    for t in range(max(c)+1):
        if sum(min(x,t) for x in c)-k*t>=r:return r+k*t
    raise ValueError('No threshold found')
def check(a,source=None):
    require(a.get('schema')=='REVIEW-X-easy-audit-v1','Wrong schema')
    cond=a['conditions']; rs=a['records']; n=len(rs)
    require(1<=len(cond)<=3 and 1<=n<=10000,'Invalid dimensions')
    for c in cond:
        require(c['mode'] in {'exact','tags'} and type(c['other']) is bool and isinstance(c['target'],str) and c['target'] not in MISSING and c['target']==normalize(c['target']) and (not c['alias'] or c['alias']==normalize(c['alias'])),'Invalid declared mapping')
    ids={}
    for r in rs:
        require(all(isinstance(r[x],str) and normalize(r[x]) not in MISSING for x in ['id','block','locator']) and r['id'] not in ids,'Invalid record identity')
        require(len(r['values'])==len(cond) and all(v is None or isinstance(v,str) for v in r['values']),'Invalid fields')
        cs=[field_code(v,c) for v,c in zip(r['values'],cond)]
        code='0' if '0' in cs else '1' if all(x=='1' for x in cs) else '?'
        require(cs==r['field_codes'] and code==r['code'],'Row classification mismatch: '+r['id'])
        ids[r['id']]=r
    cnt=collections.Counter(r['code'] for r in rs); L=cnt['1']; U=n-cnt['0']; q=a['claim'];t=q['t'];rule=q['rule']
    require(rule in ('ge','le') and type(t) is int and 0<=t<=n,'Invalid threshold')
    require(q['type'] in ('majority','presence','absence','ge','le'),'Invalid claim type')
    if q['type']=='majority':require(rule=='ge' and t==n//2+1,'Majority threshold mismatch')
    if q['type']=='presence':require(rule=='ge' and t==1,'Presence threshold mismatch')
    if q['type']=='absence':require(rule=='le' and t==0,'Absence threshold mismatch')
    if q['type'] in ('ge','le'):require(rule==q['type'],'Claim-rule mismatch')
    s=('T' if L>=t else 'F' if U<t else 'U') if rule=='ge' else ('T' if U<=t else 'F' if L>t else 'U')
    require(a['result']==dict(n=n,L=L,U=U,state=s),'Result mismatch')
    p=a['protection']; blocks=sorted({r['block'] for r in rs})
    if p is not None:
        require(s!='U','Unresolved claim cannot have determinate protection')
        k=p['requested'];require(type(k) is int and 0<=k<=len(blocks),'Invalid requested budget')
        pos=(s=='T') if rule=='ge' else (s=='F');v='1' if pos else '0'
        r=(t if rule=='ge' else t+1) if pos else (n-t+1 if rule=='ge' else n-t)
        counts=collections.Counter(x['block'] for x in rs if x['code']==v);c=[counts[b] for b in blocks]
        radius=next((h for h in range(1,len(blocks)+1) if worst(c,h)<r),None)
        cap=k if radius is None else min(k,radius-1)
        w=p['witness'];require(isinstance(w,list) and len(w)==len(set(w)) and all(i in ids and ids[i]['code']==v for i in w),'Invalid witness records')
        wcounts=collections.Counter(ids[i]['block'] for i in w)
        require(worst([wcounts[b] for b in blocks],cap)>=r,'Witness loses protection')
        require(p['cost']==len(w)==minimum(c,cap,r) and p['attainable']==cap and p['radius']==radius and p['needed']==r and p['qualifying_code']==v and p['known_derived_records']==cnt['0']+cnt['1'],'Witness minimality or protection mismatch')
    if source is not None:
        require(hashlib.sha256(Path(source).read_bytes()).hexdigest()==a['source']['sha256'],'Source hash mismatch')
    return {'status':'PASS_DECLARED_CERTIFICATE','records':n,'bounds':[L,U],'state':s,'source_hash_checked':source is not None,'protection_checked':p is not None,'scope':'Declared codes and witnesses; not independent source extraction or coding validation'}
if __name__=='__main__':
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('certificate',type=Path);ap.add_argument('--source',type=Path);args=ap.parse_args();print(json.dumps(check(json.loads(args.certificate.read_text(encoding='utf-8')),args.source),indent=2))
