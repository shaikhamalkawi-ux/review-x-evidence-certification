"""Verify and replay R55 in an isolated temporary directory."""
from pathlib import Path
import csv,hashlib,subprocess,sys,tempfile,shutil,json
R=Path(__file__).resolve().parent
for line in (R/'SHA256SUMS.txt').read_text().splitlines():
 h,p=line.split('  ',1);assert hashlib.sha256((R/p).read_bytes()).hexdigest()==h,p
with tempfile.TemporaryDirectory(prefix='reviewx_r55_') as d:
 t=Path(d)
 for sub in ('analysis','inputs','legacy_verifier','results','app','qa'):shutil.copytree(R/sub,t/sub)
 subprocess.run([sys.executable,str(t/'analysis/reproduce.py')],cwd=t,check=True)
 matches={}
 for p in sorted((R/'results').rglob('*')):
  if not p.is_file():continue
  rel=p.relative_to(R);q=t/rel
  if p.name=='robust_greedy_runs.csv':
   def normalized(path):
    with path.open(newline='') as f:return [{k:v for k,v in r.items() if k!='seconds_local'} for r in csv.DictReader(f)]
   ok=normalized(p)==normalized(q)
  else:ok=p.read_bytes()==q.read_bytes()
  matches[str(rel)]=ok
 assert len(matches)==17 and all(matches.values()),matches
 print(json.dumps({'status':'PASS','matched_result_files':len(matches),'excluded_field':'seconds_local','matches':matches},indent=2))
