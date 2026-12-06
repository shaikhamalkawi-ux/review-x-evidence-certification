"""Frozen SYNERGY V1 label-transfer test. Rebuild all outputs from source files."""
import csv,json,hashlib,random,collections
from fractions import Fraction
from pathlib import Path
from gap_register import audit,write,state
R=Path(__file__).resolve().parents[1];S=R/'source';O=R/'results';O.mkdir(exist_ok=True)
NAMES=('Donners_2021','Hall_2012','Menon_2022');FRACS=('0.1','0.25','0.5','0.75','0.9')
def main():
    m=json.loads((S/'synergy_v1_metadata.json').read_text())['data'];assert m['datasetPersistentId']=='doi:10.34894/HE6NAQ' and (m['versionNumber'],m['versionMinorNumber'])==(1,0)
    scopes=[];cases=[];sources=[];register=[]
    for name in NAMES:
        p=S/(name+'_labels.csv');b=p.read_bytes();matches=[f['dataFile'] for f in m['files'] if f['label']=='labels.csv' and f['directoryLabel'].endswith('/'+name)];assert len(matches)==1;f=matches[0];assert f['checksum']['type']=='SHA-1' and hashlib.sha1(b).hexdigest()==f['checksum']['value'] and len(b)==f['filesize']
        rows=sorted(list(csv.DictReader(p.open(newline='',encoding='utf-8-sig'))),key=lambda x:x['openalex_id']);assert rows and len({r['openalex_id'] for r in rows})==len(rows) and all(r['openalex_id'].strip() and r['label_included'] in ('0','1') for r in rows)
        sources.append(dict(dataset=name,dataverse_file_id=f['id'],bytes=len(b),sha1=hashlib.sha1(b).hexdigest(),sha256=hashlib.sha256(b).hexdigest(),records=len(rows),included=sum(r['label_included']=='1' for r in rows),checksum_status='PASS',source='https://doi.org/10.34894/HE6NAQ'))
        for scope,rr in [('ALL',rows),('DOI_PRESENT',[r for r in rows if r['doi'].strip()]),('DOI_BLANK',[r for r in rows if not r['doi'].strip()])]:
            if not rr:continue
            cid=name+':'+scope;claim='No archived included record in '+cid
            v=[r['label_included']=='1' for r in rr];n=len(v);P=sum(v);target=state(P,P);radius=P if P else 1
            reg=[dict(claim_id=cid,claim=claim,unit_id=r['openalex_id'],block_id=r['openalex_id'],match=r['label_included'],examined='1',source_locator=f'Dataverse file {f["id"]}; OpenAlex ID {r["openalex_id"]}') for r in rr];register.extend(reg)
            out,_=audit(reg);assert out[0]['status']==target and out[0]['withdrawal_radius']==radius
            scopes.append(dict(dataset=name,scope=scope,records=n,included=P,status=target,withdrawal_radius=radius))
            for frac in FRACS:
                nh=int(Fraction(frac)*n)
                for rep in range(20):
                    order=random.Random(2026120400+rep).sample(range(n),nh);hidden=set(order);L=P-sum(v[i] for i in hidden);U=L+nh;st=state(L,U);naive=state(L,L);assert st=='UNRESOLVED_GAP' or st==target
                    # REVIEW-X stop at determinate state, updating bounds after every successful read.
                    l,u=L,U;reads=0
                    for i in order:
                        if state(l,u)!='UNRESOLVED_GAP':break
                        reads+=1;l+=int(v[i]);u-=int(not v[i])
                    assert state(l,u)==target
                    # ordinary first-positive or exhaustive-negative rule on identical hidden order.
                    conventional=0 if L else next((j+1 for j,i in enumerate(order) if v[i]),nh)
                    assert reads==conventional
                    cases.append(dict(dataset=name,scope=scope,mask_fraction=frac,replicate=rep,records=n,hidden=nh,lower=L,upper=U,reviewx_status=st,full_status=target,naive_status=naive,naive_error=int(naive!=target),certificate_error=int(st!='UNRESOLVED_GAP' and st!=target),reviewx_reads=reads,conventional_reads=conventional,full_reads=nh))
    write(O/'source_manifest.csv',sources);write(O/'full_scope_audit.csv',scopes);write(O/'mask_replay.csv',cases);write(O/'full_source_located_register.csv',register)
    # User examples: every scope retained, partial case is replicate 0 at 0.9 mask; no outcome selection.
    examples=[]
    for cid in sorted({x['claim_id'] for x in register}):
        rr=[x.copy() for x in register if x['claim_id']==cid];mask=random.Random(2026120400).sample(range(len(rr)),int(Fraction('0.9')*len(rr)))
        for i in mask:rr[i]['match']='?';rr[i]['examined']='0'
        examples.extend(rr)
    write(O/'example_partial_register.csv',examples);cards,tasks=audit(examples);write(O/'example_conclusion_audit.csv',cards);write(O/'example_verification_tasks.csv',tasks,['claim_id','unit_id','block_id','source_locator','task'])
    summary=[]
    for scope in ['ALL','DOI_PRESENT','DOI_BLANK','ALL_SCOPES']:
        for frac in FRACS+('TOTAL',):
            rr=[x for x in cases if (scope=='ALL_SCOPES' or x['scope']==scope) and (frac=='TOTAL' or x['mask_fraction']==frac)]
            summary.append(dict(scope=scope,mask_fraction=frac,cases=len(rr),determinate=sum(x['reviewx_status']!='UNRESOLVED_GAP' for x in rr),unresolved=sum(x['reviewx_status']=='UNRESOLVED_GAP' for x in rr),naive_errors=sum(x['naive_error'] for x in rr),certificate_errors=sum(x['certificate_error'] for x in rr),reviewx_reads=sum(x['reviewx_reads'] for x in rr),conventional_reads=sum(x['conventional_reads'] for x in rr),full_reads=sum(x['full_reads'] for x in rr)))
    write(O/'replay_summary.csv',summary);print(json.dumps({'scopes':scopes,'aggregate':summary[-1]},indent=2))
if __name__=='__main__':main()
