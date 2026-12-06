"""Exact fixed-cohort gap audit from a source-located long CSV. No external dependencies.
Input fields: claim_id, claim, unit_id, block_id, match (0/1/?), examined (0/1), source_locator.
Scope membership is fixed. Codes must be audited by the user. Does not assess study quality or search completeness.
"""
import csv,json,argparse
from collections import defaultdict
from pathlib import Path

def state(L,U):
    return 'REFUTED_GAP' if L>0 else 'VERIFIED_GAP' if U==0 else 'UNRESOLVED_GAP'

def audit(rows):
    if not rows: raise ValueError('Nonempty eligible cohort required; empty cohort is not a certified gap')
    by=defaultdict(list)
    for i,r in enumerate(rows,2):
        for k in ('claim_id','claim','unit_id','block_id','source_locator'):
            if not isinstance(r.get(k),str) or not r[k].strip(): raise ValueError(f'Row {i}: required {k}')
        if r.get('match') not in ('0','1','?') or r.get('examined') not in ('0','1'):raise ValueError(f'Row {i}: invalid code/flag')
        if r['examined']=='0' and r['match']!='?':raise ValueError(f'Row {i}: unexamined code must be unknown')
        by[r['claim_id']].append(r)
    out=[];tasks=[]
    for cid,rs in sorted(by.items()):
        if len({r['claim'] for r in rs})!=1:raise ValueError('Inconsistent claim text: '+cid)
        if len({r['unit_id'] for r in rs})!=len(rs):raise ValueError('Duplicate unit within claim: '+cid)
        L=sum(r['match']=='1' for r in rs);U=sum(r['match']!='0' for r in rs);st=state(L,U)
        loss=defaultdict(int)
        for r in rs:loss[r['block_id']]+=int(r['match']==('1' if st=='REFUTED_GAP' else '0'))
        radius=None;crit=[];witness=[]
        if st!='UNRESOLVED_GAP':
            need=L if st=='REFUTED_GAP' else 1
            crit=sorted(b for b,v in loss.items() if v>=need);s=0
            for b,v in sorted(loss.items(),key=lambda x:(-x[1],x[0])):
                if not v:break
                witness.append(b);s+=v
                if s>=need:radius=len(witness);break
            if radius is None:witness=[]
        unknown=U-L
        for r in rs:
            if r['match']=='?':tasks.append(dict(claim_id=cid,unit_id=r['unit_id'],block_id=r['block_id'],source_locator=r['source_locator'],task=('RECHECK_EXAMINED_AMBIGUITY' if r['examined']=='1' else 'CHECK_UNEXAMINED') if st=='UNRESOLVED_GAP' else 'NOT_REQUIRED_FOR_CURRENT_GAP_STATE'))
        out.append(dict(claim_id=cid,claim=rs[0]['claim'],units=len(rs),blocks=len(loss),lower=L,upper=U,unknown=unknown,status=st,withdrawal_radius='' if radius is None else radius,radius_status='NOT_APPLICABLE_UNRESOLVED' if st=='UNRESOLVED_GAP' else 'NO_LOSS_IN_DECLARED_FAMILY' if radius is None else 'EXACT',critical_blocks_json=json.dumps(crit,ensure_ascii=False,separators=(',',':')),loss_witness_json=json.dumps(witness,ensure_ascii=False,separators=(',',':')),reporting_sentence=f'In the declared {len(rs)}-record cohort, the match count was bounded by [{L}, {U}]; the absence claim was {st.lower().replace("_"," ")}. This does not establish global literature coverage or coding accuracy.'))
    return out,tasks

def write(path,rows,fields=None):
    with Path(path).open('w',newline='',encoding='utf-8') as f:
        w=csv.DictWriter(f,fieldnames=fields or list(rows[0]));w.writeheader();w.writerows(rows)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input');p.add_argument('outdir');a=p.parse_args();d=Path(a.outdir);d.mkdir(parents=True,exist_ok=True)
    with open(a.input,newline='',encoding='utf-8-sig') as f:out,tasks=audit(list(csv.DictReader(f)))
    write(d/'conclusion_audit.csv',out);write(d/'verification_tasks.csv',tasks,['claim_id','unit_id','block_id','source_locator','task']);print(json.dumps({'claims':len(out),'unknown_task_rows':len(tasks),'scope':'fixed register; known values and block membership supplied by user'},indent=2))
if __name__=='__main__':main()
