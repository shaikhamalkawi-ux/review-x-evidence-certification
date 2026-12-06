from pathlib import Path
from playwright.sync_api import sync_playwright
import json,sys,csv
from verify_certificate import verify
R=Path(__file__).resolve().parents[1]; fixtures=json.loads((R/'qa/cross_runtime_fixtures.json').read_text());path=R/'REVIEW_X_R18_Portable_Claim_Audit.html'
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium',headless=True,args=['--no-sandbox']);page=b.new_page(viewport={'width':1280,'height':940});errors=[];requests=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:requests.append(r.url));
 try:
  page.goto(path.as_uri());page.locator('#run').wait_for(timeout=5000);assert page.evaluate('!!crypto.subtle');mode='file_url'
 except Exception:
  page=b.new_page(viewport={'width':1280,'height':940});page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:requests.append(r.url));page.set_content(path.read_text());mode='local_content_fallback'
 for obj in fixtures:
  r=page.evaluate('async o=>await certificate(o.register.map(row=>Object.fromEntries(o.fields.map((k,i)=>[k,row[i]]))))',obj);assert r==obj;assert verify(r)['status']=='PASS';assert page.evaluate('o=>sha256Local(new TextEncoder().encode(JSON.stringify(o.register)))',obj)==obj['register_sha256']
 page.locator('#run').click();assert 'Confirm' in page.locator('#error').inner_text();page.locator('#confirm').check();page.locator('#run').click();page.locator('#table tbody tr').first.wait_for();assert page.locator('#table tbody tr').count()==5
 with page.expect_download() as dl:page.locator('#json').click()
 obj=json.loads(Path(dl.value.path()).read_text());assert verify(obj)['status']=='PASS';assert obj==json.loads((R/'outputs/teaching/certificate.json').read_text())
 actual_ui_exports=1
 if (R/'examples/archived_gap_map.csv').exists():
  page.locator('#file').set_input_files(str(R/'examples/archived_gap_map.csv'));page.wait_for_function("document.getElementById('input').value.includes('PFAL:')");page.locator('#confirm').check();page.locator('#run').click();page.wait_for_function("document.querySelectorAll('#table tbody tr').length===28");
  with page.expect_download() as dl:page.locator('#json').click()
  obj=json.loads(Path(dl.value.path()).read_text());assert verify(obj)['status']=='PASS';assert obj==json.loads((R/'outputs/archived/certificate.json').read_text())
  page.screenshot(path=str(R/'qa/browser_preview.png'),full_page=False)
  actual_ui_exports=2
 else:page.screenshot(path=str(R/'qa/browser_preview.png'),full_page=False)
 # Data edit invalidates existing result. Formula-like locators are neutralized in CSV exports.
 page.locator('#input').fill('bad');assert page.locator('#json').is_disabled();page.locator('#run').click();assert 'Invalid CSV header' in page.locator('#error').inner_text()
 # Strict syntax and exact schema: malformed CSV cannot produce certificate.
 header=','.join(fixtures[0]['fields'])+'\n'
 for raw in [header+'"unterminated',header+'a"b',header+'"x"tail',header+'a,b',header.replace('claim_id,claim','claim,claim_id')+'x',header+'\n']:
  assert page.evaluate('s=>{try{parseCSV(s);return false}catch(e){return true}}',raw)
 assert not errors;assert all(u.startswith('file:') for u in requests),requests;b.close()
 print(json.dumps(dict(status='PASS',browser_mode=mode,cross_runtime_certificates=len(fixtures),actual_ui_exports=actual_ui_exports,malformed_csv_rejected=6,confirmation_and_stale_output='PASS',external_requests=0,page_errors=0)))
