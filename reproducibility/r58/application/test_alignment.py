#!/usr/bin/env python3
"""New regression cases for admission parity, not a new scientific dataset."""
import hashlib,json,tempfile,argparse
from pathlib import Path
from playwright.sync_api import sync_playwright
from verify_source_replay import replay

def run(old,new):
 tests=[]
 def test(name,cond):
  tests.append({'name':name,'pass':bool(cond)})
  if not cond:raise AssertionError(name)
 with tempfile.TemporaryDirectory() as td,sync_playwright() as pw:
  b=pw.chromium.launch(executable_path='/usr/bin/chromium',args=['--no-sandbox']);p=b.new_page(accept_downloads=True);errs=[];p.on('pageerror',lambda e:errs.append(str(e)))
  def init(html,raw,name):
   p.goto('about:blank');p.set_content(Path(html).read_text());f=Path(td)/name;f.write_text(raw,encoding='utf-8');p.locator('#file').set_input_files(str(f));p.wait_for_function('(h)=>source?.hash===h',arg=hashlib.sha256(f.read_bytes()).hexdigest());p.locator('#sourceOptions details').first.evaluate('(e)=>e.open=true');return f
  def select(idc,bc='id',col=2):
   p.select_option('#idCol',idc);p.select_option('#blockCol',bc);p.evaluate('(col)=>{conditions=[{col,mode:"exact",target:"yes",alias:"",other:true}];renderConditions();$("rule").value="majority"}',col);p.check('#confirm');p.click('#run')
  def export():
   with p.expect_download() as d:p.evaluate("$('certificate').click()")
   return json.loads(Path(d.value.path()).read_text())
  def rejected():return p.evaluate('last===null') and p.locator('#claimError').inner_text().startswith('HOLD:')
  dup='Study ID,Alternative,Property\nX,unique1,Yes\nX,unique2,Yes\nY,unique3,No\n'
  f=init(old,dup,'bypass.csv');select('1');test('v2.1 accepts substitute ID despite duplicate known IDs',p.evaluate('last.result.n===3'))
  c=export()
  try: replay(c,f)
  except ValueError: mismatch=True
  else: mismatch=False
  test('v2.1 export rejected by source replay',mismatch)
  f=init(new,dup,'bypass.csv');select('1');test('v2.2 blocks substitute ID',rejected());select('0');test('v2.2 still rejects duplicate recognized ID',p.evaluate('last===null') and 'duplicate study ID' in p.locator('#claimError').inner_text())
  f=init(new,'Study ID,Alternative,Property\nX,u1,Yes\nY,u2,No\nZ,u3,Unknown\n','valid.csv');select('0');test('valid ID produces source-replayable certificate',replay(export(),f)['bounds']==[1,2]);select('row');test('row fallback with known ID rejected',rejected())
  f=init(new,'Study   ID,Other,Property\nX,u1,Yes\nY,u2,No\n','spacing.csv');test('normalized recognized header defaults to ID',p.locator('#idCol').input_value()=='0');select('1');test('normalized recognized ID cannot be bypassed',rejected());select('0');test('normalized header valid replay',replay(export(),f)['bounds']==[1,1])
  f=init(new,'Study ID,Study ID,Property\nX,X2,Yes\nY,Y2,No\n','ambiguous-id.csv');select('0');test('ambiguous selected identifier header rejected',rejected() and 'ambiguous' in p.locator('#claimError').inner_text())
  f=init(new,'Study ID,Group,Property,Group\nX,G1,Yes,A\nY,G2,No,B\n','ambiguous-group.csv');select('0','1');test('ambiguous selected withdrawal-group header rejected',rejected() and 'ambiguous' in p.locator('#claimError').inner_text())
  f=init(new,'Other,Property\nX,Yes\nY,No\n','no-recognized.csv');select('row',col=1);test('row fallback with no recognized ID remains explicit and replayable',replay(export(),f)['bounds']==[1,1])
  f=init(new,'Study ID,Record ID,Property\nX,R1,Yes\nY,R2,Yes\n','two-recognized.csv');select('1');test('alternative recognized identifier permitted and replayable',replay(export(),f)['bounds']==[2,2])
  test('no uncaught browser exceptions',not errs);b.close()
 return {'status':'PASS','passed':len(tests),'tests':tests,'scope':'New synthetic admission/parity checks including two demonstrations of the old mismatch; no independent human validation.'}
if __name__=='__main__':
 a=argparse.ArgumentParser();a.add_argument('--old',type=Path,required=True);a.add_argument('--new',type=Path,required=True);a.add_argument('--out',type=Path,required=True);a=a.parse_args();r=run(a.old,a.new);a.out.write_text(json.dumps(r,indent=2)+'\n');print(r['passed'],'PASS')
