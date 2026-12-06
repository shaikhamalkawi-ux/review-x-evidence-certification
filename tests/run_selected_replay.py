"""Fresh isolated replay of the self-contained public worked cases."""
from pathlib import Path
import csv,hashlib,json,shutil,subprocess,sys,tempfile
ROOT=Path(__file__).resolve().parents[1]
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
with tempfile.TemporaryDirectory(prefix='reviewx_public_') as td:
 d=Path(td)/'repo';shutil.copytree(ROOT,d,ignore=shutil.ignore_patterns('__pycache__','.git'))
 def run(*args):
  print('RUN',*args,flush=True);p=subprocess.run([sys.executable,'-B',*args],cwd=d,capture_output=True,text=True,check=True);print(p.stdout.strip(),flush=True);return p
 def same(rel):assert H(d/rel)==H(ROOT/rel),rel
 for name in ['teaching','archived']:
  file='quick_start.csv' if name=='teaching' else 'archived_gap_map.csv'
  out=f'new_{name}';run('portable/src/portable.py',f'portable/examples/{file}',out,'--confirm-fixed-cohort');run('portable/src/verify_certificate.py',f'{out}/certificate.json');assert json.loads((d/out/'certificate.json').read_text())==json.loads((ROOT/'portable/outputs'/name/'certificate.json').read_text()),name
 run('portable/cases/education/build_register.py','new_education')
 for name in ['before','after']:
  f=f'{name}_certificate.json';assert json.loads((d/'new_education'/f).read_text())==json.loads((ROOT/'portable/cases/education/outputs'/f).read_text());run('portable/src/verify_certificate.py',f'new_education/{f}')
 for f in ['summary.json','withdrawals.csv','before_register.csv','after_register.csv']:
  assert H(d/'new_education'/f)==H(ROOT/'portable/cases/education/outputs'/f),f
 run('cases/synergy/src/replay.py');run('cases/synergy/src/verify_replay.py');run('cases/synergy/src/test_gap_register.py')
 for f in (ROOT/'cases/synergy/results').glob('*.csv'):same(f.relative_to(ROOT))
 run('cases/publishing_margins/audit_published_margins.py');run('cases/publishing_margins/verify_endpoints.py')
 for f in ['claim_bounds.csv','endpoint_witnesses.json','summary.json']:same(Path('cases/publishing_margins')/f)
 run('portable/src/test_portable.py')
 # Original browser test depends on exact generated fixture file; run if environment has Chromium and playwright.
 if Path('/usr/bin/chromium').exists():
  import importlib.util
  if importlib.util.find_spec('playwright'):run('portable/src/test_portable_browser.py')
 print('PASS: isolated public worked-case replay; context and historical full replay not included',flush=True)
