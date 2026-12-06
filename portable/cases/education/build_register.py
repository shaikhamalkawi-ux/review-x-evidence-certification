"""Replay the four-dispute subproblem in the portable count tool (not a fresh recoding)."""
import csv, json, itertools, sys
from pathlib import Path
HERE=Path(__file__).resolve().parent; ROOT=HERE.parents[1]
sys.path.insert(0,str(ROOT/'src'))
from portable import create,save_json,export
from claim_audit import FIELDS,CARD,TASK
from verify_certificate import verify

def read(name):
    with (HERE/name).open(newline='',encoding='utf-8') as f:return list(csv.DictReader(f))

def main(out):
    out=Path(out);out.mkdir(parents=True,exist_ok=False)
    r=next(x for x in read('reference_membership_visual.csv') if x['category']=='D')
    tab,narr=[set(map(int,r[k].split(';'))) for k in ('table_refs','narrative_refs')]
    disputed=sorted(tab^narr);common=tab&narr
    table=read('locked_table1_codes.csv');primary={int(x['reference']):x for x in read('primary_evidence.csv')};closure={int(x['ref']):x for x in read('source_closure.csv')}
    assert disputed==[41,42,48,51] and common=={32,36,37}
    assert len(table)==28 and all(sum(int(x['reference'])==i for x in table)==1 for i in disputed+sorted(common))
    assert all(next(x for x in table if int(x['reference'])==i)['subject']=='Math' for i in disputed)
    assert all(next(x for x in table if int(x['reference'])==i)['subject']=='Physics' for i in common)
    assert {i:x['admitted_D'] for i,x in primary.items()}=={41:'?',42:'0',48:'1',51:'0'}
    assert all(primary[i]['admitted_D']==closure[i]['code'] for i in disputed)
    review='https://doi.org/10.1038/s41539-025-00320-7; Table 1 p. 3 and comparison narrative p. 4'
    scope='Four disputed mathematics-reference memberships only; other 24 study rows fixed in the reconciliation; common physics members 32, 36, 37 add 3 to total D; no five-total constraint.'
    cases=[('absence','No D comparison outside physics among disputed references','absence',''),('at_least_2','At least two disputed D memberships (total D at least five conditional on three common members)','ge','2'),('at_most_2','At most two disputed D memberships (total D at most five conditional on three common members)','le','2')]
    results={}
    for phase in ('before','after'):
        rows=[]
        for suffix,claim,rule,t in cases:
            for i in disputed:
                p=primary[i];c=closure[i]; code='?' if phase=='before' else p['admitted_D']
                loc=f'{review}; ref {i}' if phase=='before' else f'{p["source_url"]}; '+(f'PDF p. {c["visual_pdf_page"]}; {p["locator"]}' if c['visual_pdf_page'] else 'Publisher abstract only; remaining comparator adaptivity unresolved')
                rows.append(dict(zip(FIELDS,[f'{phase}_{suffix}',claim,scope,f'R24 frozen education case; {phase} targeted primary-report review',rule,t,f'REF{i}',f'REF{i}',code,'1',loc])))
        with (out/f'{phase}_register.csv').open('w',encoding='utf-8',newline='') as f:
            w=csv.DictWriter(f,fieldnames=FIELDS);w.writeheader();w.writerows(rows)
        cert=create(rows);save_json(out/f'{phase}_certificate.json',cert)
        export(out/f'{phase}_conclusion_audit.csv',cert['cards'],CARD);export(out/f'{phase}_verification_tasks.csv',cert['tasks'],TASK)
        verify(cert,cert['register_sha256'])
        results[phase]={'register_sha256':cert['register_sha256'],'cards':[{k:c[k] for k in ('claim_id','lower','upper','state','withdrawal_radius','critical_blocks_json')} for c in cert['cards']]}
    (out/'trusted_register_digests.json').write_text(json.dumps({k:v['register_sha256'] for k,v in results.items()},indent=2)+'\n')
    # Independent explicit completions, separate from portable generator/checker.
    states=tuple(itertools.product((0,1),repeat=4));known={42:0,48:1,51:0}
    accepted=[v for v in states if all(v[disputed.index(i)]==x for i,x in known.items())]
    assert len(accepted)==2
    expected={'before_absence':(0,4,'UNRESOLVED',''),'before_at_least_2':(0,4,'UNRESOLVED',''),'before_at_most_2':(0,4,'UNRESOLVED',''),'after_absence':(1,2,'CERTIFIED_FALSE',1),'after_at_least_2':(1,2,'UNRESOLVED',''),'after_at_most_2':(1,2,'CERTIFIED_TRUE',1)}
    for phase, obj in results.items():
        for c in obj['cards']:
            assert (c['lower'],c['upper'],c['state'],c['withdrawal_radius'])==expected[c['claim_id']],c
            profiles=states if phase=='before' else accepted
            assert (min(map(sum,profiles)),max(map(sum,profiles)))==(c['lower'],c['upper'])
    withdrawal=[]
    for k in range(4):
        for drop in itertools.combinations(sorted(known),k):
            retained={i:x for i,x in known.items() if i not in drop};a=[v for v in states if all(v[disputed.index(i)]==x for i,x in retained.items())]
            L,U=min(map(sum,a)),max(map(sum,a));assert (L,U)==(sum(retained.values()),sum(retained.values())+4-len(retained))
            withdrawal.append({'withdrawn':';'.join(map(str,drop)) or 'none','lower':L,'upper':U,'absence':'REFUTED' if L>0 else 'VERIFIED' if U==0 else 'UNRESOLVED'})
    assert [r['withdrawn'] for r in withdrawal if r['withdrawn'] in ('42','48','51') and r['absence']=='UNRESOLVED']==['48']
    with (out/'withdrawals.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=withdrawal[0]);w.writeheader();w.writerows(withdrawal)
    (out/'summary.json').write_text(json.dumps({'original_profiles':len(states),'compatible_profiles':len(accepted),'withdrawal_subsets':len(withdrawal),'outside_physics_bounds_before':[0,4],'outside_physics_bounds_after':[1,2],'total_D_after_conditional_on_common_members':[4,5],'cards_checked':6,'register_rows':24,'phase_results':results,'scope':'Computational replay of retained R24 coding only; no semantic re-extraction'},indent=2)+'\n')
    print('Education: 6 cards, 24 register rows, 16 profiles, 2 compatible profiles, 8 withdrawals PASS')
if __name__=='__main__':main(sys.argv[1] if len(sys.argv)>1 else HERE/'outputs')
