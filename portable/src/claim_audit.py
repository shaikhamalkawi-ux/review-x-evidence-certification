"""Fixed-cohort binary count claims: exact completion and disjoint block withdrawal.
No network, inference, or third-party dependencies. User supplies correct coding and scope.
"""
import argparse, csv, json, re
from collections import defaultdict
from pathlib import Path

FIELDS=['claim_id','claim','scope','source_version','rule','threshold','unit_id','block_id','match','examined','source_locator']
CARD=['claim_id','claim','scope','source_version','rule','threshold','units','blocks','lower','upper','unknown','state','gap_state','radius_status','withdrawal_radius','critical_blocks_json','loss_witness_json','reporting_sentence']
TASK=['claim_id','unit_id','block_id','source_locator','task']

def threshold(rule,raw,n):
    if rule in ('absence','presence','majority'):
        if raw!='': raise ValueError('Automatic rule requires blank threshold')
        return ('le',0) if rule=='absence' else ('ge',1 if rule=='presence' else n//2+1)
    if rule not in ('ge','le') or not re.fullmatch(r'0|[1-9][0-9]*',raw): raise ValueError('Invalid rule/threshold')
    t=int(raw)
    if not 0<=t<=n+1: raise ValueError('Threshold outside supported range 0..n+1')
    return rule,t

def state(op,t,L,U):
    if op=='ge':return 'CERTIFIED_TRUE' if L>=t else 'CERTIFIED_FALSE' if U<t else 'UNRESOLVED'
    return 'CERTIFIED_TRUE' if U<=t else 'CERTIFIED_FALSE' if L>t else 'UNRESOLVED'

def audit(rows):
    if not rows: raise ValueError('Nonempty fixed eligible cohort required')
    by=defaultdict(list)
    for i,r in enumerate(rows,2):
        if any(not isinstance(r.get(k),str) for k in FIELDS):raise ValueError(f'Row {i}: missing required field')
        if any(not r[k].strip() for k in FIELDS if k!='threshold'):raise ValueError(f'Row {i}: blank required field')
        if r['match'] not in ('0','1','?') or r['examined'] not in ('0','1') or (r['examined']=='0' and r['match']!='?'):raise ValueError(f'Row {i}: invalid code/examined')
        by[r['claim_id']].append(r)
    cards=[];tasks=[]
    for cid,rs in sorted(by.items()):
        meta=('claim','scope','source_version','rule','threshold')
        if any(len({r[k] for r in rs})!=1 for k in meta) or len({r['unit_id'] for r in rs})!=len(rs):raise ValueError(f'{cid}: inconsistent claim or duplicate unit')
        first=rs[0];n=len(rs);rule=first['rule'];op,t=threshold(rule,first['threshold'],n)
        L=sum(r['match']=='1' for r in rs);U=sum(r['match']!='0' for r in rs);st=state(op,t,L,U)
        loss={r['block_id']:0 for r in rs};crit=[];witness=[];rad=None
        if st!='UNRESOLVED':
            # Every withdrawn positive lowers L by one; every withdrawn negative raises U by one.
            down=(op=='ge' and st=='CERTIFIED_TRUE') or (op=='le' and st=='CERTIFIED_FALSE')
            need=(L-t+1 if op=='ge' else L-t) if down else (t-U if op=='ge' else t-U+1)
            assert need>=1
            for r in rs:loss[r['block_id']]+=int(r['match']==('1' if down else '0'))
            crit=sorted(g for g,v in loss.items() if v>=need)
            total=0
            for g,v in sorted(loss.items(),key=lambda p:(-p[1],p[0])):
                if not v:break
                total+=v;witness.append(g)
                if total>=need:rad=len(witness);break
            if rad is None:witness=[]
        gap=({'CERTIFIED_TRUE':'VERIFIED_GAP','CERTIFIED_FALSE':'REFUTED_GAP','UNRESOLVED':'UNRESOLVED_GAP'}[st] if rule=='absence' else '')
        rs_status='NOT_APPLICABLE_UNRESOLVED' if st=='UNRESOLVED' else 'NO_LOSS_IN_DECLARED_FAMILY' if rad is None else 'EXACT'
        for r in rs:
            if r['match']=='?':tasks.append(dict(claim_id=cid,unit_id=r['unit_id'],block_id=r['block_id'],source_locator=r['source_locator'],task=('RECHECK_EXAMINED_AMBIGUITY' if r['examined']=='1' else 'CHECK_UNEXAMINED') if st=='UNRESOLVED' else 'NOT_REQUIRED_FOR_CURRENT_STATE'))
        cards.append(dict(claim_id=cid,claim=first['claim'],scope=first['scope'],source_version=first['source_version'],rule=rule,threshold=t,units=n,blocks=len(loss),lower=L,upper=U,unknown=U-L,state=st,gap_state=gap,radius_status=rs_status,withdrawal_radius='' if rad is None else rad,critical_blocks_json=json.dumps(crit,separators=(',',':'),ensure_ascii=False),loss_witness_json=json.dumps(witness,separators=(',',':'),ensure_ascii=False),reporting_sentence=f'Within the declared {n}-unit fixed cohort, the match count is bounded by [{L}, {U}]. The count {">=" if op=="ge" else "<="} {t} claim is {st.lower().replace("_"," ")}. Conditional on coding, scope and declared completion domains; not a search-completeness or quality certificate.'))
    return cards,tasks

def read(p):
    with open(p,encoding='utf-8-sig',newline='') as f:
        r=csv.DictReader(f);names=r.fieldnames or []
        if len(set(names))!=len(names) or not set(FIELDS)<=set(names):raise ValueError('Invalid CSV header')
        out=list(r)
        if any(None in x or any(x[k] is None for k in FIELDS) for x in out):raise ValueError('Malformed CSV row')
        return out

def write(p,rows,fields):
    with open(p,'w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows(rows)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input');p.add_argument('output');a=p.parse_args()
    cards,tasks=audit(read(a.input));d=Path(a.output);d.mkdir(parents=True,exist_ok=True)
    write(d/'conclusion_audit.csv',cards,CARD);write(d/'verification_tasks.csv',tasks,TASK);print(json.dumps(dict(claims=len(cards),unknown_tasks=len(tasks))))
if __name__=='__main__':main()
