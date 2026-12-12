"""Private diagnostic: exact cost-692 PFAL tie selection, no change to R56.
Uses frozen compact replay and pinned original workbook. No optimizer needed.
Run: python check_ties.py --replay <R56 ZIP> --workbook <PFAL XLSX> --out <dir>
"""
import argparse,csv,io,json,hashlib,zipfile
from pathlib import Path
from collections import Counter
from itertools import product
from functools import lru_cache
from openpyxl import load_workbook

def require(x,msg):
    if not x: raise ValueError(msg)
def sha(b):return hashlib.sha256(b).hexdigest()
def read(z,n):return list(csv.DictReader(io.StringIO(z.read(n).decode('utf-8-sig'))))
def main():
    p=argparse.ArgumentParser();p.add_argument('--replay',type=Path,required=True);p.add_argument('--workbook',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();a.out.mkdir(parents=True,exist_ok=True)
    require(sha(a.replay.read_bytes())=='a81099cbde18748d72c42b7ce0560c3ef60d5b3f88d0a748fdb3691716bc89c8','replay hash');require(sha(a.workbook.read_bytes())=='34d78d9cb7363ef7ddea3ef4617ff40366b82bc9a9d2a4566b5ccef452cfcad8','workbook hash')
    z=zipfile.ZipFile(a.replay);require(z.testzip() is None,'outer ZIP');y=zipfile.ZipFile(io.BytesIO(z.read('baseline/R55_Reviewer_Replay_PRIVATE.zip')));require(y.testzip() is None,'nested ZIP');m=json.loads(y.read('inputs/INPUT_MANIFEST.json'))
    for n,v in m.items():require(sha(y.read('inputs/'+n))==v['sha256'],'manifest '+n)
    ref=read(y,'inputs/PFAL/reference.csv');base=read(y,'inputs/PFAL/initial.csv');groups=read(y,'inputs/PFAL/blocks.csv');spec=json.loads(y.read('inputs/PFAL/spec.json'));fields=spec['fields'];claims=spec['claims'];N=len(ref);G=sorted({x['block_id'] for x in groups});ids=[r['unit_id'] for r in ref];g=[r['block_id'] for r in groups];raw=[tuple(r[f] for f in fields) for r in ref];require(N==689 and len(G)==125 and fields==['energy','water'] and len(set(ids))==N and [r['unit_id'] for r in base]==ids==[r['unit_id'] for r in groups] and all(tuple(r[f] for f in fields)==('?', '?') for r in base),'cohort/schema')
    book=load_workbook(a.workbook,read_only=True,data_only=True)
    try:
        it=iter(book['Treatments'].values);h=next(it);cols=[h.index(k) for k in ['Study No.','In analysis','Energy use (kWh kg⁻¹)','Water use (L kg⁻¹)']];src=[]
        for i,r in enumerate(it,2):
            if r[cols[1]]!='Yes':continue
            require(type(r[cols[0]]) is int,'block type');require(all(r[j] is None or type(r[j]) in (int,float) for j in cols[2:]),'resource cell type');src.append((str(i),str(r[cols[0]]),tuple(str(int(r[j] is not None)) for j in cols[2:]),f'Treatments row {i}; Study No. {r[cols[0]]}'))
    finally:book.close()
    require(src==list(zip(ids,g,raw,[r['source_locator'] for r in ref])),'original projection/locators')
    require(Counter(raw)=={('0','0'):648,('1','0'):35,('0','1'):5,('1','1'):1},'pair counts')
    # Check the exact literal predicate definitions needed for the counting proof.
    def direct(bits):
        e,w=map(int,bits);j=e*w;return (e,2*e-1,w,2*w-1,j,2*j-1)
    keys=[''.join(x) for x in product('01',repeat=2)]
    require([c['id'] for c in claims]==['energy_present','energy_majority','water_present','water_majority','joint_present','joint_majority'],'claim ids')
    require(all(c.get('offset',0)==0 for c in claims) and all(tuple(c['table'][k] for c in claims)==direct(k) for k in keys),'truth tables')
    @lru_cache(None)
    def ext(p):
        v=[direct(k) for k in keys if all(x=='?' or x==y for x,y in zip(p,k))];return tuple((min(x),max(x)) for x in zip(*v))
    def state(l,u):return 'T' if l>0 else 'F' if u<=0 else 'U'
    def counts(pp):
        # Independent count model for energy, water and conjunction. Unknown not false.
        pairs=[]
        for f in range(3):
            L=U=0
            for e,w in pp:
                if f==0:lo,hi=int(e=='1'),int(e!='0')
                elif f==1:lo,hi=int(w=='1'),int(w!='0')
                else:lo,hi=int(e==w=='1'),int(e!='0' and w!='0')
                L+=lo;U+=hi
            pairs.extend([(L,U),(2*L-N,2*U-N)])
        return tuple(pairs)
    def truth(pp):
        ee=[ext(x) for x in pp];return tuple((sum(x[j][0] for x in ee),sum(x[j][1] for x in ee)) for j in range(6))
    expected=tuple(state(*x) for x in truth(raw));require(expected==('T','F','T','F','T','F'),'full states')
    def fromw(w):
        pp=[['?','?'] for _ in raw];seen=set()
        for x in w:
            i=x['row'];f=fields.index(x['field']);require(type(i) is int and 0<=i<N and (i,f) not in seen and x['value']==raw[i][f] and x['unit_id']==ids[i] and x['source_locator']==ref[i]['source_locator'],'witness source');pp[i][f]=raw[i][f];seen.add((i,f))
        return list(map(tuple,pp))
    def audit(name,pp):
        aa=truth(pp);require(aa==counts(pp),'nominal dual path');require(tuple(state(*v) for v in aa)==expected,'nominal states')
        loss=[0]*6;worst=[[10**9,-10**9] for _ in range(6)];ncheck=0
        for b in G:
            withdrawn=[('?', '?') if h==b else r for h,r in zip(g,pp)];v=truth(withdrawn);require(v==counts(withdrawn),'withdrawal dual path');ncheck+=6
            for j,(lo,hi) in enumerate(v):loss[j]+=state(lo,hi)!=expected[j];worst[j][0]=min(worst[j][0],lo);worst[j][1]=max(worst[j][1],hi)
        return {'name':name,'cost':sum(x!='?' for r in pp for x in r),'states':expected,'protected':sum(v==0 for v in loss),'loss_pairs':sum(loss),'critical_block_counts':loss,'joint_majority_worst_bounds':worst[5],'claim_block_checks':ncheck,'energy_zero':sum(r[0]=='0' for r in pp),'water_zero':sum(r[1]=='0' for r in pp),'joint_known_nonmatch':sum('0' in r for r in pp)}
    # Retain earlier solutions. Construct a deterministic full-union tie witness.
    old=json.loads(y.read('inputs/PFAL/k0_certificate.json'));hybrid=json.loads(y.read('results/hybrid_certificates/PFAL_k1_certificate.json'));mip=json.loads(z.read('results/PFAL_k0.json'))
    joint=raw.index(('1','1'));es=set(i for i,r in enumerate(raw) if r==('0','1'));es.update([i for i,r in enumerate(raw) if r==('0','0')][:345-len(es)])
    ws=set(range(N))-{joint}-es;require(all(raw[i][1]=='0' for i in ws),'water complement');ws.update([i for i in sorted(es) if raw[i][1]=='0'][:345-len(ws)]);require(len(es)==len(ws)==345 and len(es|ws)==688,'construction')
    candidate=[('1','1') if i==joint else ('0' if i in es else '?','0' if i in ws else '?') for i in range(N)]
    # Reconstruct the declared row-major deletion comparator, without the proposal engine.
    row_major=raw.copy()
    for i in range(N):
        for f in range(2):
            before=row_major[i];q=list(before);q[f]='?';row_major[i]=tuple(q)
            if tuple(state(*x) for x in counts(row_major))!=expected:row_major[i]=before
    row_audit=audit('reconstructed_row_major_minimum',row_major)
    require(row_audit['cost']==692 and row_audit['protected']==0,'row-major endpoint')
    results=[audit('full_register',raw),audit('archived_R12_minimum',fromw(old['witness'])),audit('archived_R56_MILP_minimum',fromw(mip['witness'])),audit('constructed_union_cover_minimum',candidate),audit('archived_k1_exact',fromw(hybrid['witness']))]
    # Upper bound: each false marginal majority requires at least 345 zeros;
    # joint presence requires both ones in the single joint-positive row.
    # At cost 692 these exhaust all selected values. Thus both marginal
    # presences, both false marginal majorities and joint presence can lose
    # certification under one block withdrawal. Only joint majority can survive.
    require(results[1]['cost']==results[2]['cost']==results[3]['cost']==692 and results[3]['protected']==1 and results[0]['protected']==results[4]['protected']==5 and results[4]['cost']==702,'result')
    require(results[1]['protected']==1,'historic certificate tie expected')
    results.insert(1,row_audit)
    out={'status':'PRIVATE_DIAGNOSTIC_PASS','source_sha256':sha(a.workbook.read_bytes()),'replay_sha256':sha(a.replay.read_bytes()),'n':N,'blocks':len(G),'source_cells_matched':2*N,'max_block_size':max(Counter(g).values()),'claims': [c['id'] for c in claims],'nominal_minimum':692,'max_protected_at_nominal_minimum':1,'min_protected_at_nominal_minimum':0,'proof_scope':'Frozen PFAL six literal claims, all unknown initial cells, fixed cohort, disjoint archived study-number blocks, unit cost. No human recoding, no claim of novel general theorem. The maximum follows from the two 345-zero requirements plus the unique joint-positive pair, and the verified attaining witness.','results':results,'checks':{'claim_block_pairs_two_code_paths':sum(r['claim_block_checks'] for r in results),'nominal_claims_two_code_paths':6*len(results),'all_manifest_inputs_verified':len(m)}}
    (a.out/'PFAL_TIE_DIAGNOSTIC.json').write_text(json.dumps(out,indent=2)+'\n'); print(json.dumps(out,indent=2))
if __name__=='__main__':main()
