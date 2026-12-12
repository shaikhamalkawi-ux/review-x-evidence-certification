from pathlib import Path
from playwright.sync_api import sync_playwright
import argparse, json, itertools
p=argparse.ArgumentParser();p.add_argument('--ang',required=True);p.add_argument('--porto',required=True);p.add_argument('--out',default='QA.json');a=p.parse_args()
root=Path(__file__).resolve().parent; tests=[]; errors=[]
def check(name,v):
 tests.append({'name':name,'pass':bool(v)});assert v,name
with sync_playwright() as pw:
 browser=pw.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox'])
 page=browser.new_page(viewport={'width':1200,'height':900},accept_downloads=True);page.on('pageerror',lambda e:errors.append(str(e)));page.set_content((root/'REVIEW_X_Guided_Audit_v2_2_ReplayAligned_CANDIDATE.html').read_text(encoding='utf-8'))
 page.click('#sgAng');page.click('#sgRun');r=page.evaluate('sgLast');check('Ang pooled compatibility does not override subgroup conflict',r['pooled_inside'] and r['decision']=='HOLD_NUMERIC_CONFLICT' and r['totals']=={'n':89,'published':62,'lower':59,'upper':62});check('Ang subgroup 28 versus 26 flagged',r['rows'][0]['status']=='INCOMPATIBLE');check('No merge authorization',not r['merge_authorized'])
 with page.expect_download() as d: page.click('#sgExport')
 check('JSON export',json.loads(Path(d.value.path()).read_text())==r)
 page.check('#sgScope');check('Scope change invalidates comparison',page.locator('#sgResult').is_hidden());page.click('#sgRun');check('Scope attestation cannot override numeric conflict',page.evaluate('sgLast.decision')=='HOLD_NUMERIC_CONFLICT')
 page.click('#sgDemo');page.click('#sgRun');check('Compatible arithmetic without scope is HOLD',page.evaluate('sgLast.decision')=='HOLD_SCOPE_UNCONFIRMED');page.check('#sgScope');page.click('#sgRun');check('Compatible and scope declared never grants merge',page.evaluate('sgLast.decision')=='NUMERICALLY_COMPATIBLE_NOT_MERGE_AUTHORIZED' and page.evaluate('sgLast.merge_authorized')==False)
 page.fill('#sgRows','A,12,19,10,10');page.click('#sgRun');check('Published count above eligible cohort flagged',page.evaluate('sgLast.rows[0].status')=='OUTSIDE_COHORT')
 for name,value in [('duplicate subgroup','A,2,1,0,1\na,2,1,0,1'),('reversed bounds','A,2,1,2,1'),('fraction','A,2,1.5,0,1'),('empty',''),('upper exceeds cohort','A,2,1,0,3'),('negative','A,2,-1,0,1')]:
  page.fill('#sgRows',value);page.click('#sgRun');check('Reject '+name,page.locator('#sgState').inner_text()=='Invalid comparison' and page.locator('#sgExport').is_disabled() and page.evaluate('sgLast===null'))
 # exhaustive independent integer-membership oracle, including out-of-cohort counts
 rows=[[n,m,l,u] for n in range(1,9) for l in range(n+1) for u in range(l,n+1) for m in range(n+2)]
 observed=page.evaluate('(rows)=>rows.map(([n,m,l,u])=>sgCompare(`g,${n},${m},${l},${u}`,true).rows[0].status)',rows)
 expected=['OUTSIDE_COHORT' if m>n else 'COMPATIBLE_NOT_EQUIVALENT' if m in range(l,u+1) else 'INCOMPATIBLE' for n,m,l,u in rows]
 check(f'Integer membership oracle {len(rows)}/{len(rows)}',observed==expected)
 for button,expect in [('learnMajority',(10,4,7,'U')),('learnGap',(5,0,2,'U')),('learnJoint',(8,2,2,'F')),('learnProtect',(9,6,6,'T'))]:
  page.click('#'+button);rr=page.evaluate('last.result');check('Locked synthetic '+button,(rr['n'],rr['L'],rr['U'],rr['state'])==expect)
 page.locator('#realTutorial').evaluate('(e)=>e.open=true');page.locator('#file').set_input_files(a.ang);page.wait_for_function("()=>source?.hash===ANGHASH");page.click('#presetAng');page.check('#confirm');page.click('#run');rr=page.evaluate('last.result');check('Real Ang preserved 78/89',(rr['n'],rr['L'],rr['U'],rr['state'])==(89,78,78,'T'))
 check('Ang nominal and protected costs unchanged',page.evaluate('[protection(last,0).cost,protection(last,1).cost,protection(last,1).radius]')==[45,46,34]);
 page.evaluate("$('idCol').value='row';$('idCol').dispatchEvent(new Event('change'))");page.check('#confirm');page.click('#run');check('Ang known ID cannot bypass via source rows',page.locator('#claimError').inner_text().startswith('HOLD: a study identifier'))
 page.locator('#file').set_input_files(a.porto);page.wait_for_function("()=>source?.hash===PORTOHASH");page.click('#presetPorto');page.check('#confirm');page.click('#run');rr=page.evaluate('last.result');check('Real Porto preserved 62/81',(rr['n'],rr['L'],rr['U'],rr['state'])==(81,62,62,'T'))
 check('Porto nominal and protected costs unchanged',page.evaluate('[protection(last,0).cost,protection(last,1).cost,protection(last,1).radius]')==[41,42,22]);
 page.evaluate("$('idCol').value='row';$('idCol').dispatchEvent(new Event('change'))");page.check('#confirm');page.click('#run');check('Porto main cannot bypass identifier',page.locator('#claimError').inner_text().startswith('HOLD: use the main Porto'))
 for index in range(1,7):
  page.select_option('#sheet',str(index));page.check('#confirm');page.click('#run');check(f'Porto dependent projection {index} blocked',page.locator('#claimError').inner_text().startswith('HOLD: this Porto sheet'))
 # generic repeated IDs, bypass attempt
 page.locator('#file').set_input_files({'name':'duplicates.csv','mimeType':'text/csv','buffer':b'Study ID,Property\nX,Yes\nX,Yes\nY,No\n'});page.wait_for_function("()=>source?.name==='duplicates.csv'")
 page.evaluate("conditions=[{col:1,mode:'exact',target:'yes',alias:'',other:true}];renderConditions()")
 page.check('#confirm');page.click('#run');check('Duplicate study IDs rejected by retained engine','duplicate study ID' in page.locator('#claimError').inner_text())
 page.evaluate("$('idCol').value='row';$('idCol').dispatchEvent(new Event('change'))");page.check('#confirm');page.click('#run');check('Duplicate bypass via row number rejected',page.locator('#claimError').inner_text().startswith('HOLD: a study identifier'))
 page.click('#learnProtect');page.evaluate("$('budget').value=1;renderProtection()");
 with page.expect_download() as dl: page.evaluate("$('certificate').click()")
 cert=json.loads(Path(dl.value.path()).read_text());check('Original certificate schema and witness preserved',cert['schema']=='REVIEW-X-easy-audit-v1' and cert['protection']['cost']==6 and len(cert['protection']['witness'])==6);
 with page.expect_download() as dl: page.click('#xlsxExample')
 import hashlib
 check('Embedded Excel example bytes preserved',hashlib.sha256(Path(dl.value.path()).read_bytes()).hexdigest()=='eed08a3495c19216d853b5d5f59f6c44686c022f3b9ffb02bf661a7ddf6d233a');
 page.set_viewport_size({'width':390,'height':844});page.click('#sgAng');page.click('#sgRun');check('Mobile horizontal overflow absent',page.evaluate('document.documentElement.scrollWidth<=innerWidth+1'))
 check('No uncaught JS exceptions',not errors);browser.close()
Path(a.out).write_text(json.dumps({'passed':sum(x['pass'] for x in tests),'total':len(tests),'tests':tests,'browser_errors':errors,'scope':'Automated Chromium; no human usability or source semantic validation'},indent=2)+'\n')
print(f'{len(tests)}/{len(tests)} PASS')
