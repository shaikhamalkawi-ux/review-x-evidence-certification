"""Browser UI and exhaustive cross-runtime oracle for guided synthetic cases."""
import itertools,json,sys,re
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'portable/src'))
from verify_certificate import verify
from portable import create
def local_page(name):
 h=(ROOT/'docs'/name).read_text()
 def embed(m):
  f=ROOT/'docs'/m.group(1);assert f.is_file();return '<script>'+f.read_text()+'</script>'
 return re.sub(r'<script src="([^"]+)"></script>',embed,h)
with sync_playwright() as p:
  b=p.chromium.launch(executable_path='/usr/bin/chromium' if Path('/usr/bin/chromium').exists() else None,headless=True,args=['--no-sandbox']);page=b.new_page(viewport={'width':1200,'height':1000});errors=[];external=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:external.append(r.url));page.set_content(local_page('index.html'))
  def state(interval,expected):
   page.wait_for_function('x => document.getElementById("interval").textContent===x[0] && document.getElementById("state").dataset.state===x[1] && !document.getElementById("download").disabled',arg=[interval,expected]);assert page.locator('#error').inner_text()==''
  def export():
   with page.expect_download() as d:page.locator('#download').click()
   cert=json.loads(Path(d.value.path()).read_text());assert verify(cert)['status']=='PASS';return cert
  state('0–1','UNRESOLVED');assert export()['cards'][0]['unknown']==1
  page.locator('#match-4').select_option('0');state('0–0','CERTIFIED_TRUE');assert export()['cards'][0]['withdrawal_radius']==1
  page.locator('#match-4').select_option('1');state('1–1','CERTIFIED_FALSE');assert export()['cards'][0]['withdrawal_radius']==1
  page.locator('#majority').click();state('3–4','CERTIFIED_TRUE');assert export()['cards'][0]['threshold']==3
  page.locator('#before').click();state('0–4','UNRESOLVED');assert export()['cards'][0]['units']==4
  page.locator('#after').click();state('1–2','CERTIFIED_FALSE');assert export()['cards'][0]['withdrawal_radius']==1
  assert page.locator('#match-0').is_disabled() and page.locator('#claim-select').is_hidden()
  # All 3^5 partial binary registers for each of the three rules. Compare exact certificates with Python; brute-force completions independently.
  states=list(itertools.product('01?',repeat=5));rs=[]
  for rule in ['absence','presence','majority']:
   for codes in states:
    rs.append([dict(claim_id='TEST',claim=rule,scope='Fixed synthetic cohort',source_version='test',rule=rule,threshold='',unit_id=str(i),block_id=str(i),match=m,examined='0' if m=='?' else '1',source_locator=f'row {i}') for i,m in enumerate(codes)])
  count=0
  for i in range(0,len(rs),50):
   a=rs[i:i+50];results=page.evaluate('async arr=>Promise.all(arr.map(r=>certificate(r)))',a)
   for r,cert in zip(a,results):
    assert cert==create(r) and verify(cert)['status']=='PASS';c=cert['cards'][0];code=[x['match'] for x in r];all_counts=[sum(int(v) for v in w) for w in itertools.product(*[('0','1') if x=='?' else (x,) for x in code])];assert (c['lower'],c['upper'])==(min(all_counts),max(all_counts));truth=[k==0 if c['rule']=='absence' else k>=c['threshold'] for k in all_counts];assert c['state']==('CERTIFIED_TRUE' if all(truth) else 'CERTIFIED_FALSE' if not any(truth) else 'UNRESOLVED');count+=1
  page.locator('#synthetic').click();state('0–1','UNRESOLVED');page.screenshot(path='/tmp/reviewx_guided_desktop.png',full_page=True);page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');page.screenshot(path='/tmp/reviewx_guided_mobile.png',full_page=True);assert not errors,errors;assert not external,external
  page=b.new_page();page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:external.append(r.url));page.set_content(local_page('claim-audit.html'));page.locator('#confirm').check();page.locator('#run').click();page.locator('#table tbody tr').first.wait_for();assert page.locator('#table tbody tr').count()==5
  with page.expect_download() as d:page.locator('#json').click()
  assert verify(json.loads(Path(d.value.path()).read_text()))['status']=='PASS';assert not errors and not external
  print(json.dumps({'guided_ui_exports':6,'full_tool_export':1,'synthetic_cross_runtime_and_completion_cases':count,'no_external_requests':True,'no_page_errors':True,'mobile_no_horizontal_overflow':True,'test_mode':'local HTML with exact relative script assets inlined; not live deployment','status':'PASS'}));b.close()
