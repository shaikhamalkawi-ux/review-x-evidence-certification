#!/usr/bin/env python3
import argparse,copy,hashlib,json,tempfile,zipfile,sys
from pathlib import Path
from playwright.sync_api import sync_playwright
from verify_source_replay import replay,comparison,read_tables
from verify_easy_audit import check

def run(app,ang,porto):
    results=[]; errors=[]
    def ok(name,v=True):
        if not v:raise AssertionError(name)
        results.append({'test':name,'pass':True})
    def reject(name,fn):
        try:fn()
        except (ValueError,KeyError,TypeError):ok(name);return
        raise AssertionError('Accepted: '+name)
    with tempfile.TemporaryDirectory() as td,sync_playwright() as pw:
        tmp=Path(td);b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);p=b.new_page(accept_downloads=True);p.on('pageerror',lambda e:errors.append(str(e)));p.set_content(Path(app).read_text())
        def export():
            with p.expect_download() as d:p.evaluate("$('certificate').click()")
            return json.loads(Path(d.value.path()).read_text())
        def upload(path,hashval):
            p.locator('#file').set_input_files(str(path));p.wait_for_function('(h)=>source?.hash===h',arg=hashval)
        def claim():
            p.check('#confirm');p.click('#run');return export()
        p.locator('#realTutorial').evaluate('(e)=>e.open=true')
        for source,preset,n,L,cost in [(ang,'presetAng',89,78,46),(porto,'presetPorto',81,62,42)]:
            upload(source,hashlib.sha256(source.read_bytes()).hexdigest());p.click('#'+preset);a=claim();r=replay(a,source);ok(preset+' exact replay',r['rows_replayed']==n and r['bounds']==[L,L] and a['protection']['cost']==cost)
            # Original checker verifies the self-consistency of a false locator or ID, not its connection to the actual source.
            x=copy.deepcopy(a);x['records'][0]['locator']='fabricated source locator';ok(preset+' legacy accepts locator-only mutation',check(x,source)['status']=='PASS_DECLARED_CERTIFICATE');reject(preset+' reject fabricated locator',lambda:replay(x,source))
            x=copy.deepcopy(a);x['records'][0]['row']+=10000;reject(preset+' reject forged row number',lambda:replay(x,source))
            x=copy.deepcopy(a);x['conditions'][0]['header']='Forged header';reject(preset+' reject incorrect column header',lambda:replay(x,source))
            x=copy.deepcopy(a);x['source']['header_row']+=1;reject(preset+' reject shifted header',lambda:replay(x,source))
            x=copy.deepcopy(a);x['source']['sha256']='0'*64;reject(preset+' reject source substitution',lambda:replay(x,source))
        with p.expect_download() as d:p.click('#xlsxExample')
        sample=tmp/'example.xlsx';sample.write_bytes(Path(d.value.path()).read_bytes());upload(sample,hashlib.sha256(sample.read_bytes()).hexdigest());p.click('#useExcelExample');a=claim();ok('embedded Excel teaching file replay',replay(a,sample)['rows_replayed']==10)
        for ext,delim in [('csv',','),('tsv','\t')]:
            source=tmp/('fixture.'+ext);source.write_text('Study ID'+delim+'Property'+delim+'Note\nX'+delim+'Yes'+delim+'"First\nline"\n\nY'+delim+'No'+delim+'"Second"\nZ'+delim+'Unknown'+delim+'Third\n',encoding='utf-8-sig');upload(source,hashlib.sha256(source.read_bytes()).hexdigest());p.evaluate("conditions=[{col:1,mode:'exact',target:'yes',alias:'',other:true}];renderConditions();$('rule').value='majority';$('thresholdBox').hidden=true");a=claim();ok(ext+' multiline/blank row parity',replay(a,source)['bounds']==[1,2])
            # Tamper with a raw label while retaining the correct source hash and recomputing the full declared result.
            x=copy.deepcopy(a);x['records'][1]['values']=['Yes'];x['records'][1]['field_codes']=['1'];x['records'][1]['code']='1';x['result']={'n':3,'L':2,'U':3,'state':'T'};x['protection']=None
            ok(ext+' legacy accepts internally consistent changed data',check(x,source)['status']=='PASS_DECLARED_CERTIFICATE');reject(ext+' reject changed source field',lambda:replay(x,source))
            x=copy.deepcopy(a);x['records'][0]['block']='forged';reject(ext+' reject forged group',lambda:replay(x,source))
            x=copy.deepcopy(a);x['records'][0]['id']='forged';reject(ext+' reject forged ID',lambda:replay(x,source))
            x=copy.deepcopy(a);x['records']=x['records'][::-1];reject(ext+' reject row reorder',lambda:replay(x,source))
        p.click('#sgAng');p.click('#sgRun');withheld=p.evaluate('sgLast');ok('Ang guard arithmetic replay',comparison(withheld)['decision']=='HOLD_NUMERIC_CONFLICT');x=copy.deepcopy(withheld);x['merge_authorized']=True;reject('reject unauthorized merge',lambda:comparison(x));x=copy.deepcopy(withheld);x['rows'][0]['status']='COMPATIBLE_NOT_EQUIVALENT';reject('reject falsified subgroup status',lambda:comparison(x));x=copy.deepcopy(withheld);x['totals']['published']-=2;reject('reject falsified pooled total',lambda:comparison(x));
        p.click('#sgDemo');p.click('#sgRun');ok('unconfirmed scope remains HOLD',comparison(p.evaluate('sgLast'))['decision']=='HOLD_SCOPE_UNCONFIRMED');p.check('#sgScope');p.click('#sgRun');ok('numeric compatibility cannot authorize merge',comparison(p.evaluate('sgLast'))['merge_authorized'] is False)
        ok('no browser errors',not errors);b.close()
    return {'status':'PASS','passed':len(results),'tests':results,'scope':'Independent Python source replay of actual Chromium certificate exports; literal extraction only. No human usability or source semantic validation.'}
if __name__=='__main__':
    ap=argparse.ArgumentParser();ap.add_argument('--app',type=Path,required=True);ap.add_argument('--ang',type=Path,required=True);ap.add_argument('--porto',type=Path,required=True);ap.add_argument('--out',type=Path,required=True);a=ap.parse_args();r=run(a.app,a.ang,a.porto);a.out.write_text(json.dumps(r,indent=2)+'\n');print(r['passed'],'PASS')
