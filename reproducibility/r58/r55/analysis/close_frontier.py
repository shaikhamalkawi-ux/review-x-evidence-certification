"""Independent legacy verification of hybrid frontier; takes explicit recovered R15 copy path."""
from pathlib import Path
import json,sys,subprocess,csv,shutil
ROOT=Path(__file__).resolve().parents[1]; R=Path(sys.argv[1]).resolve()
sys.path.insert(0,str(R/'toolkit'))
from withdrawal_audit import prepare,read_csv,from_witness,summarize,witness_rows
cand=json.loads((ROOT/'results/new_witnesses.json').read_text());rows=[]
for n in ['PFAL','Jupyter']:
 s=json.loads((R/f'results/{n}_spec.json').read_text()); ref=read_csv(R/f'results/{n}_reference.csv');base0=read_csv(R/f'results/{n}_initial_all.csv');g=read_csv(R/f'r14_results/{n}_blocks.csv');e,raw,base,block=prepare(s,ref,base0,[x['block_id'] for x in g]);full=summarize(e,base,raw,block)
 for k in [0,1,2,3,5,10]:
  path=R/f'results/{n}_k{k}_certificate.json';c=json.loads(path.read_text());old=c['upper']; candidates=[a for a in cand if a['dataset']==n and a['budget']==k]; best=min(candidates,key=lambda a:a['cost']);method='locked certified witness'
  if best['cost']<old:
   c['witness']=best['witness'];c['upper']=best['cost'];method=best['method']+' '+best.get('order','');c['optimal']=c['upper']==c['lower']
  p=from_witness(e,raw,base,c['witness']);ss=summarize(e,base,p,block);c['claims']=ss;c['upper']=len(c['witness']);assert all(a['state']==b['state'] and (a['state']!='UNRESOLVED' or (a['lower'],a['upper'])==(b['lower'],b['upper'])) and (a['state']=='UNRESOLVED' or b['first_loss'] is None or b['first_loss']>min(k,a['first_loss']-1 if a['first_loss'] is not None else k)) for a,b in zip(full,ss));path.write_text(json.dumps(c,indent=2)+'\n');out=ROOT/'results'/'hybrid_certificates';out.mkdir(exist_ok=True);shutil.copyfile(path,out/path.name)
  rows.append(dict(dataset=n,k=k,lower=c['lower'],old_upper=old,new_upper=c['upper'],exact=c['optimal'],protected=sum(z['state']!='UNRESOLVED' and (z['first_loss'] is None or z['first_loss']>k) for z in ss),method=method))
with (ROOT/'results/hybrid_frontier.csv').open('w',newline='') as f:w=csv.DictWriter(f,fieldnames=list(rows[0]));w.writeheader();w.writerows(rows)
# Run legacy verifier on the modified COPY, retaining all original duals and direct lower bound evidence.
p=subprocess.run([sys.executable,str(R/'src/verify_frontier.py')],cwd=R,capture_output=True,text=True);(ROOT/'qa/legacy_frontier_reverification.log').write_text(p.stdout+p.stderr);assert p.returncode==0,p.stderr
shutil.copyfile(R/'qa/verification.json',ROOT/'qa/legacy_frontier_reverification.json');print(rows);print(p.stdout)
