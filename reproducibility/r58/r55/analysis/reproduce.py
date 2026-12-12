"""Replay the new comparison and the independent legacy frontier verification.
Run from any directory. Private source terms apply. Do not use python -O.
"""
from pathlib import Path
import tempfile,shutil,subprocess,sys,json,hashlib,csv
R=Path(__file__).resolve().parents[1]
for p,meta in json.loads((R/'inputs/INPUT_MANIFEST.json').read_text()).items():assert hashlib.sha256((R/'inputs'/p).read_bytes()).hexdigest()==meta['sha256']
for script in ['test_balanced.py','benchmark.py']:subprocess.run([sys.executable,str(R/'analysis'/script)],check=True,cwd=R)
with tempfile.TemporaryDirectory() as d:
 t=Path(d)/'R15';shutil.copytree(R/'legacy_verifier',t);(t/'results').mkdir();(t/'r14_results').mkdir();(t/'qa').mkdir()
 for n in ['PFAL','Jupyter']:
  p=R/'inputs'/n
  for a,b in [('spec.json',f'results/{n}_spec.json'),('reference.csv',f'results/{n}_reference.csv'),('initial.csv',f'results/{n}_initial_all.csv'),('blocks.csv',f'r14_results/{n}_blocks.csv')]+[(f'k{k}_certificate.json',f'results/{n}_k{k}_certificate.json') for k in [0,1,2,3,5,10]]:shutil.copyfile(p/a,t/b)
 subprocess.run([sys.executable,str(R/'analysis/close_frontier.py'),str(t)],check=True,cwd=R)
print('R55 computational replay PASS. Browser tests are separate: python analysis/test_quick_start.py')
