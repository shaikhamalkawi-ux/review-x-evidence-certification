"""Standalone arithmetic checker. Does not import or execute the generation engine.
Checks all fields, tasks and minimum withdrawal radius; not source truth or authorship.
"""
import argparse,hashlib,json,re,sys
from pathlib import Path
from collections import Counter,defaultdict
F='claim_id claim scope source_version rule threshold unit_id block_id match examined source_locator'.split()
K={'schema','tool_version','scientific_baseline','register_sha256','fields','register','cards','tasks'}
def require(b,message):
    if not b:raise ValueError(message)
def unique(pairs):
    out={}
    for k,v in pairs:
        require(k not in out,'Duplicate JSON key');out[k]=v
    return out

def verify(obj,expected=None):
    require(type(obj) is dict and set(obj)==K,'Certificate keys');require(obj['schema']=='review-x/count-certificate/1' and obj['tool_version']=='R18-rc1' and obj['scientific_baseline']=='R17' and obj['fields']==F,'Version or field mismatch')
    m=obj['register'];require(type(m) is list and len(m)>0,'Empty register')
    groups=defaultdict(list)
    for r in m:
        require(type(r) is list and len(r)==11 and all(type(v) is str for v in r),'Row structure')
        require(all(not any(ord(c)<32 and c not in '\t\n' or 0xD800<=ord(c)<=0xDFFF for c in v) for v in r),'Invalid string')
        require(all(j==5 or v.replace('\ufeff','').strip() for j,v in enumerate(r)),'Missing field')
        require(all(r[j]==r[j].strip() and '\ufeff' not in r[j] for j in (0,6,7)),'Ambiguous identifier')
        require(r[8] in '01?' and len(r[8])==1 and r[9] in ('0','1') and (r[9]=='1' or r[8]=='?'),'Invalid match/examined')
        groups[r[0]].append(r)
    h=hashlib.sha256(json.dumps(m,ensure_ascii=False,separators=(',',':')).encode('utf-8')).hexdigest();require(h==obj['register_sha256'],'Register hash mismatch');require(expected is None or h==expected,'Trusted register hash mismatch')
    want=[];tasks=[]
    for cid,g in sorted(groups.items()):
        n=len(g);meta=g[0][1:6];claim,scope,ver,rule,raw=meta
        require(all(r[1:6]==meta for r in g) and len(set(r[6] for r in g))==n,'Inconsistent metadata or duplicate unit')
        if rule in ('absence','presence','majority'):
            require(raw=='','Automatic rule threshold');t={'absence':0,'presence':1,'majority':n//2+1}[rule];op='le' if rule=='absence' else 'ge'
        else:
            require(rule in ('ge','le') and re.fullmatch('0|[1-9][0-9]*',raw) is not None,'Invalid rule/threshold');t=int(raw);require(0<=t<=n+1,'Threshold range');op=rule
        counts=Counter(r[8] for r in g);L=counts['1'];U=n-counts['0'];blocks=defaultdict(Counter)
        for r in g:blocks[r[7]][r[8]]+=1
        truth=lambda q:q>=t if op=='ge' else q<=t
        def state(l,u):return 'CERTIFIED_TRUE' if truth(l) and truth(u) else 'CERTIFIED_FALSE' if not truth(l) and not truth(u) else 'UNRESOLVED'
        st=state(L,U);crit=[];rad='';witness=[]
        if st!='UNRESOLVED':
            # Explicitly re-evaluate endpoint truth under individual withdrawal.
            crit=sorted(b for b,c in blocks.items() if state(L-c['1'],U+c['0'])!=st)
            # One endpoint controls loss for a monotone count claim. Ordering its
            # nonnegative losses maximizes damage among equal-cardinality subsets.
            # Direction depends on monotonicity and which endpoint certifies state.
            down=(op=='ge')==(st=='CERTIFIED_TRUE')
            key='1' if down else '0';l,u=L,U
            for b,c in sorted(blocks.items(),key=lambda x:(-x[1][key],x[0])):
                if not c[key]:break
                l-=c['1'];u+=c['0'];witness.append(b)
                if state(l,u)!=st:rad=len(witness);break
            if rad=='':witness=[]
        gap={'CERTIFIED_TRUE':'VERIFIED_GAP','CERTIFIED_FALSE':'REFUTED_GAP','UNRESOLVED':'UNRESOLVED_GAP'}[st] if rule=='absence' else ''
        status='NOT_APPLICABLE_UNRESOLVED' if st=='UNRESOLVED' else 'NO_LOSS_IN_DECLARED_FAMILY' if rad=='' else 'EXACT'
        enc=lambda x:json.dumps(x,ensure_ascii=False,separators=(',',':'))
        want.append(dict(claim_id=cid,claim=claim,scope=scope,source_version=ver,rule=rule,threshold=t,units=n,blocks=len(blocks),lower=L,upper=U,unknown=U-L,state=st,gap_state=gap,radius_status=status,withdrawal_radius=rad,critical_blocks_json=enc(crit),loss_witness_json=enc(witness),reporting_sentence=f'Within the declared {n}-unit fixed cohort, the match count is bounded by [{L}, {U}]. The count {">=" if op=="ge" else "<="} {t} claim is {st.lower().replace("_"," ")}. Conditional on coding, scope and declared completion domains; not a search-completeness or quality certificate.'))
        for r in g:
            if r[8]=='?':tasks.append(dict(claim_id=cid,unit_id=r[6],block_id=r[7],source_locator=r[10],task=('RECHECK_EXAMINED_AMBIGUITY' if r[9]=='1' else 'CHECK_UNEXAMINED') if st=='UNRESOLVED' else 'NOT_REQUIRED_FOR_CURRENT_STATE'))
    # Canonical comparison avoids Python bool/int equality loophole.
    norm=lambda x:json.dumps(x,ensure_ascii=False,sort_keys=True,separators=(',',':'))
    require(norm(obj['cards'])==norm(want),'Card mismatch');require(norm(obj['tasks'])==norm(tasks),'Task mismatch')
    return dict(status='PASS',claims=len(want),register_rows=len(m),tasks=len(tasks),register_sha256=h,external_anchor_checked=expected is not None)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('certificate');p.add_argument('--expected-register-sha256');a=p.parse_args()
    try: print(json.dumps(verify(json.loads(Path(a.certificate).read_text(encoding='utf-8'),object_pairs_hook=unique),a.expected_register_sha256),indent=2))
    except (ValueError,TypeError,KeyError,UnicodeError) as e: print('REJECTED: '+str(e),file=sys.stderr);sys.exit(1)
if __name__=='__main__':main()
