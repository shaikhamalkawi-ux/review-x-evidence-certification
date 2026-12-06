"""Local exact HTML/JS tests for the separate R46 exploratory simulation lab."""
from pathlib import Path
import csv,itertools,json,re,sys
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];C=ROOT/'cases/dynamic_verification';sys.path.insert(0,str(C));from simulate import schedule,POLICIES,FACTORS,LEVELS
D=C/'results';witness=json.loads((D/'tiny_oracle_witnesses.json').read_text());tiny={int(r['instance']):r for r in csv.DictReader((D/'tiny_oracle.csv').open())};summary=list(csv.DictReader((D/'factorial_summary.csv').open()));pairs=list(csv.DictReader((D/'cell_comparisons.csv').open()))
html=(ROOT/'docs/simulation.html').read_text();html=re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/'docs'/m.group(1)).read_text()+'</script>',html)
with sync_playwright() as p:
 b=p.chromium.launch(executable_path='/usr/bin/chromium' if Path('/usr/bin/chromium').exists() else None,headless=True,args=['--no-sandbox']);page=b.new_page(viewport={'width':1200,'height':900});errors=[];requests=[];page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:requests.append(r.url));page.set_content(html);assert page.locator('#err').inner_text()=='';assert page.locator('#demo-table tbody tr').count()==5
 count=0
 for x in witness:
  k=x['known'];pl=x['payload'];params=x['params'];rank={int(i):r for i,r in x['rank'].items()};sizes=[1+sum(j==h for z in pl for j,m in z) for h in range(len(k))];inc=[tuple(j for j,m in z) for z in pl];lo=[int(v=='1') for v in k];hi=[n-int(v=='0') for n,v in zip(sizes,k)]
  for policy in POLICIES:
   expected=schedule(sizes,inc,(lo,hi),params,rank,x['workers'],x['deadline'],policy,pl.__getitem__);got=page.evaluate('args=>rxSim(...args)',[k,pl,params,x['rank'],x['workers'],x['deadline'],policy]);det=got.pop('determinate');assert det==int(tiny[x['instance']][policy]);expected['starts']=[list(s) for s in expected['starts']];assert got==expected,(x['instance'],policy);count+=1
 # Validate every selected scenario, including each corpus and all pairwise losses.
 page.locator('#tab-study').click();cells=0
 for key in itertools.product(*LEVELS):
  actual=page.evaluate('v=>{["cost","study-delay","unavailable","mask","study-workers","study-deadline"].forEach((id,i)=>document.getElementById(id).value=String(v[i]));showStudy();return studyResult}',key)
  expected=[r for r in summary if all(r[k]==str(v) for k,v in zip(FACTORS,key))];assert len(expected)==5
  for r in expected:
   for c,v in actual['rows'][r['policy']].items():assert float(r[c])==v
  for q in actual['pairs']:
   r=next(r for r in pairs if all(r[k]==str(v) for k,v in zip(FACTORS,key)) and r['baseline']==q[6]);assert [int(r[k]) for k in ('wins','ties','losses')]==q[7:10] and float(r['mean_delta'])==q[10]
  assert page.locator('#study-table tbody tr').count()==5 and page.locator('#pair-table tbody tr').count()==3;cells+=1
 with page.expect_download() as d:page.locator('#export-study').click()
 rr=list(csv.DictReader(Path(d.value.path()).open()));assert len(rr)==5 and all(int(r['replicates'])==12 for r in rr)
 page.screenshot(path='/tmp/r46-study.png',full_page=True)
 page.locator('#tab-demo').click();page.locator('#workers').select_option('1');page.locator('#deadline').fill('9');page.locator('#delay').uncheck();page.locator('#blocked').uncheck();page.locator('#timeline-policy').select_option('sound_coverage');assert page.locator('#claims tbody tr').count()==5
 with page.expect_download() as d:page.locator('#export-demo').click()
 r=json.loads(Path(d.value.path()).read_text());assert r['schema']=='review-x/synthetic-scheduling-demo/1' and r['workers']==1 and r['deadline']==9 and len(r['runs'])==5;assert all(v[1]==0 and v[2]==False for v in r['params'])
 page.screenshot(path='/tmp/r46-demo.png',full_page=True);page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');page.screenshot(path='/tmp/r46-demo-mobile.png',full_page=True);page.locator('#tab-study').click();assert page.evaluate('document.documentElement.scrollWidth <= innerWidth');page.screenshot(path='/tmp/r46-study-mobile.png',full_page=True);assert not errors and not requests and page.locator('#err').inner_text()=='',(errors,requests)
 print(json.dumps({'status':'PASS','cross_runtime_exact_tiny_runs':count,'factorial_cells':cells,'factorial_rows':cells*5,'paired_comparison_rows':cells*3,'actual_exports':2,'mobile_no_horizontal_overflow':True,'external_requests':len(requests),'page_errors':len(errors),'scope':'local exact HTML/JS content; not public-site browser test'}));b.close()
