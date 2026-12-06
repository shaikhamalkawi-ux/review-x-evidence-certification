"""Workspace 2.0 browser tests and independent enumeration of aggregate bounds."""
import csv,itertools,json,re,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
ROOT=Path(__file__).resolve().parents[1];sys.path.insert(0,str(ROOT/'portable/src'))
from verify_certificate import verify
from portable import create

def html(name):
    return re.sub(r'<script src="([^"]+)"></script>',lambda m:'<script>'+(ROOT/'docs'/m[1]).read_text()+'</script>',(ROOT/'docs'/name).read_text())
def comp(n,k):
    if k==1:yield (n,);return
    for a in range(n+1):
        for r in comp(n-a,k-1):yield (a,*r)

def profile(v):
    cells=list(itertools.product((0,1),repeat=3))
    return (sum(v),*[sum(x for x,k in zip(v,cells) if k[i]) for i in range(3)],*[sum(x for x,k in zip(v,cells) if k[i] and k[j]) for i,j in [(0,1),(0,2),(1,2)]],v[-1])

def main():
    browser_checks=0;family_count=0;errors=[];requests=[]
    with sync_playwright() as p:
        b=p.chromium.launch(executable_path='/usr/bin/chromium' if Path('/usr/bin/chromium').exists() else None,headless=True,args=['--no-sandbox'])
        page=b.new_page(viewport={'width':1280,'height':950});page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:requests.append(r.url));page.set_content(html('index.html'))
        def ready():page.wait_for_function('!document.getElementById("download").disabled')
        def export(button):
            with page.expect_download() as d:page.locator('#'+button).click()
            return Path(d.value.path()).read_text()
        ready();assert page.locator('#unknown').inner_text()=='1';assert page.locator('#task-body').inner_text().find('Check unexamined source')>=0;assert '20.0%' in page.locator('#percent').inner_text();assert 'Register SHA-256:' in export('report');assert 'CHECK_UNEXAMINED' in export('tasks-csv');browser_checks+=5
        page.locator('#after').click();ready();assert 'REF48' in page.locator('#critical').text_content();assert 'REF48' in page.locator('#witness').text_content();assert 'NOT_REQUIRED_FOR_CURRENT_STATE' in export('tasks-csv');browser_checks+=3
        page.locator('#custom').click();assert page.locator('#download').is_disabled();page.locator('#size').fill('3');page.locator('#build').click();page.locator('#version').fill('synthetic test');page.locator('#cohort').fill('Three declared test rows');page.locator('#claim').fill('At least two matches');page.locator('#claim-select').select_option('ge');page.locator('#threshold').fill('2')
        for i in range(3):page.locator(f'#source_locator-{i}').fill(f'Synthetic locator {i}')
        page.locator('#block_id-1').fill('B1');page.locator('#match-0').select_option('1');page.locator('#match-1').select_option('1');page.locator('#match-2').select_option('?checked');page.locator('#custom-confirm').check();ready();cert=json.loads(export('download'));assert verify(cert)['status']=='PASS';c=cert['cards'][0];assert (c['lower'],c['upper'],c['blocks'],c['withdrawal_radius'])==(2,3,2,1);assert json.loads(c['critical_blocks_json'])==['B1'];assert c['state']=='CERTIFIED_TRUE';assert 'NOT_REQUIRED_FOR_CURRENT_STATE' in export('tasks-csv');browser_checks+=5
        page.locator('#match-1').select_option('0');ready();cert=json.loads(export('download'));assert verify(cert)['status']=='PASS' and cert['cards'][0]['state']=='UNRESOLVED';assert 'RECHECK_EXAMINED_AMBIGUITY' in export('tasks-csv');browser_checks+=2
        page.locator('#size').fill('4');assert page.locator('#download').is_disabled();page.locator('#custom-confirm').click();assert page.locator('#download').is_disabled();assert 'Create/reset' in page.locator('#result-pending').inner_text();page.locator('#size').fill('3');page.locator('#threshold').fill('5');page.locator('#custom-confirm').check();page.wait_for_function('document.getElementById("error").textContent.length>0');assert page.locator('#download').is_disabled();browser_checks+=4
        page.locator('#synthetic').click();ready();page.set_viewport_size({'width':390,'height':844});assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');browser_checks+=1
        page=b.new_page(viewport={'width':390,'height':844});page.on('pageerror',lambda e:errors.append(str(e)));page.on('request',lambda r:requests.append(r.url));page.set_content(html('margins.html'));assert page.locator('#bounds').inner_text()=='[51, 57]';assert page.locator('#state').get_attribute('data-state')=='CERTIFIED_TRUE';q=json.loads(export('export'));assert q['n']==89 and len(q['bounds'])==7;expected=list(csv.DictReader((ROOT/'cases/publishing_margins/claim_bounds.csv').open()));labels={'A':'quantitative','B':'questionnaire','C':'correlation'}
        actual=[]
        for r in q['by_stratum']+[{'label':'All five strands','n':q['n'],'bounds':q['bounds']}]:
            for x in r['bounds']:
                actual.append((r['label'],' & '.join(labels[k] for k in x['predicate'].split('∩')),r['n'],x['lower'],x['upper'],x['threshold'],x['state']))
        assert set(actual)=={(r['scope'],r['predicate'],int(r['n']),int(r['lower']),int(r['upper']),int(r['threshold']),r['state']) for r in expected} and len(actual)==42;browser_checks+=4
        page.locator('#predicate').select_option('A∩B∩C');assert page.locator('#bounds').inner_text()=='[17, 46]';assert 'Ignoring strata would give [14, 52]' in page.locator('#explain').inner_text();page.locator('#linked').click();assert page.locator('#bounds').inner_text()=='[13, 14]';q=json.loads(export('export'));assert q['margins_only_triple']==[8,19] and q['observed_linked_triple']==13;assert q['endpoints']==[[1,0,1,3,2,3,4,13],[0,1,2,2,3,2,3,14]];browser_checks+=5
        page.locator('#own').click();page.locator('#scope').fill('Synthetic two-property cohort');page.locator('#n').fill('10');page.locator('#a').fill('8');page.locator('#b').fill('7');page.locator('#c').fill('');page.locator('#calculate').click();assert page.locator('#bounds').inner_text()=='[5, 7]';assert page.locator('#state').get_attribute('data-state')=='UNRESOLVED';page.locator('#a').fill('11');assert page.locator('#results').is_hidden();page.locator('#calculate').click();assert page.locator('#results').is_hidden() and 'whole counts' in page.locator('#error').inner_text();browser_checks+=4
        page.locator('#a').fill('8');page.locator('#c').fill('5');page.locator('#pairs').check();page.locator('#ab').fill('0');page.locator('#ac').fill('0');page.locator('#bc').fill('0');page.locator('#calculate').click();assert page.locator('#results').is_hidden() and 'Incompatible' in page.locator('#error').inner_text();browser_checks+=1
        # Enumerate feasible 3-way families independently, compare every formula and witness.
        families={};singles={}
        for n in range(1,8):
            for v in comp(n,8):
                f=profile(v);families.setdefault(f[:-1],set()).add(f[-1]);singles.setdefault(f[:4],set()).add(f[-1])
        for keys,fn in [(families,'k=>analyze(k[0],k.slice(1,4),k.slice(4)).bounds.at(-1)'),(singles,'k=>analyze(k[0],k.slice(1)).bounds.at(-1)')]:
            items=list(keys.items())
            for i in range(0,len(items),200):
                batch=items[i:i+200];ans=page.evaluate(f'ks=>ks.map({fn})',[list(k) for k,v in batch])
                for (k,v),a in zip(batch,ans):assert (a['lower'],a['upper'])==(min(v),max(v)) and v==set(range(min(v),max(v)+1));family_count+=1
        page.locator('#published').click();assert page.evaluate('document.documentElement.scrollWidth<=innerWidth');browser_checks+=1
        assert not errors and not requests,(errors,requests);b.close()
    print(json.dumps({'status':'PASS','workspace_browser_assertion_groups':browser_checks,'independent_aggregate_margin_families':family_count,'published_bounds_matched':42,'linked_endpoint_witnesses_matched':2,'no_external_requests':True,'no_page_errors':True,'mode':'local exact HTML/script assets; not live navigation'},indent=2))
if __name__=='__main__':main()
