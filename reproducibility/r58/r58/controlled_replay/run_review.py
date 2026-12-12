#!/usr/bin/env python3
"""Run the frozen REVIEW-X R58-EP3 certificate checks in an isolated workspace.
Private author staging only; no redistribution permission or human validation.
"""
import argparse, csv, hashlib, json, os, shutil, subprocess, sys, tempfile, zipfile
from pathlib import Path, PurePosixPath
ROOT = Path(__file__).resolve().parent
PACKAGE = 'REVIEW_X_R58_EP3_SecondReader_FigureClosure_AUTHOR_REVIEW.zip'
PINS = {
    PACKAGE: '6c8f41c48b5edcb89a61b89397fa288d1a8f9fad2753bbfb91a712f782d4db82',
    'PFAL_meta_analysis_dataset.xlsx': '34d78d9cb7363ef7ddea3ef4617ff40366b82bc9a9d2a4566b5ccef452cfcad8',
    'data_extraction_forms.zip': 'acd38b17c40f7ada37d2b00dfb17be3b74836f643b4dd0d396122a7480d9ff04',
}
def need(ok, msg):
    if not ok: raise ValueError(msg)
def digest(p):
    with p.open('rb') as f: return hashlib.file_digest(f, 'sha256').hexdigest()
def pin(p, name):
    need(p.is_file(), f'Missing required file: {name}')
    need(digest(p) == PINS[name], f'SHA-256 mismatch: {name}. Do not substitute another version.')
def extract(zpath, target):
    target.mkdir(parents=True, exist_ok=False)
    with zipfile.ZipFile(zpath) as z:
        seen = set()
        for i in z.infolist():
            p = PurePosixPath(i.filename)
            need(not p.is_absolute() and '..' not in p.parts and '\\' not in i.filename and not any(':' in x for x in p.parts), 'Unsafe archive path')
            key = str(p).casefold()
            need(key not in seen, 'Duplicate archive entry'); seen.add(key)
            need((i.external_attr >> 16) & 0o170000 != 0o120000, 'Symlink not admitted')
        need(z.testzip() is None, 'ZIP CRC failed'); z.extractall(target)
def same(a,b):
    need(digest(a)==digest(b), f'Replay differs from locked file: {b.name}')
def run_cmd(out, name, script, *args):
    env=os.environ.copy();env.pop('PYTHONOPTIMIZE',None);env['PYTHONDONTWRITEBYTECODE']='1'
    cmd=[sys.executable,str(script),*map(str,args)]
    r=subprocess.run(cmd,cwd=script.parent,env=env,stdout=subprocess.PIPE,stderr=subprocess.STDOUT,timeout=240)
    (out/f'{name}.log').write_bytes(r.stdout)
    need(r.returncode==0, f'{name} failed; see {name}.log')
    return r.stdout.decode('utf-8',errors='replace')
def read_csv(p):
    with p.open(newline='',encoding='utf-8-sig') as f:return list(csv.DictReader(f))
def main():
    p=argparse.ArgumentParser(description=__doc__)
    p.add_argument('--package',type=Path,default=ROOT/PACKAGE)
    p.add_argument('--sources',type=Path,help='Directory containing both exact original source files; omit for archive-only verification')
    p.add_argument('--out',type=Path,required=True,help='New directory, must not already exist')
    a=p.parse_args();need(sys.flags.optimize==0,'Run normal Python, not -O');need(sys.version_info >= (3,11),'Python 3.11+ required');
    package=a.package.resolve();sources=a.sources.resolve() if a.sources else None;out=a.out.resolve()
    pin(package,PACKAGE)
    if sources:
        for name in PINS:
            if name!=PACKAGE:pin(sources/name,name)
        import openpyxl
    need(not out.exists(),'Output directory already exists: choose a new path')
    out.mkdir(parents=True)
    status={'status':'RUNNING','scope':'R58-EP3 frozen computational companions only; no new optimization or semantic coding','mode':'original_source' if sources else 'archive_only','package_sha256':PINS[PACKAGE],'python':sys.version.split()[0],'checks':{},'author_and_access_gate':'HOLD'}
    def save(): (out/'RUN_STATUS.json').write_text(json.dumps(status,indent=2)+'\n',encoding='utf-8')
    save()
    try:
        with tempfile.TemporaryDirectory(prefix='reviewx_replay_') as t:
            t=Path(t);base=t/'ep3';extract(package,base)
            msg=run_cmd(out,'01_package',base/'verify_package.py');need('PASS 73/73 manifested files; 13 nested ZIP checks' in msg,'Unexpected EP3 verification scope')
            status['checks']['package']={'manifest_files':73,'nested_zips':13};save()
            pr=base/'private_replay';prior_zip=pr/'REVIEW_X_R57_EP1_Editorial_SubmissionGate_AUTHOR_REVIEW.zip';family_zip=pr/'REVIEW_X_R57_OptimalWitnessFamily_PRIVATE.zip'
            prior=t/'prior';extract(prior_zip,prior);pp=prior/'private_replay';replay_zip=pp/'REVIEW_X_R56_Compact_Comparator_Replay_PRIVATE.zip';compact=t/'compact';extract(replay_zip,compact);r55=t/'r55';extract(compact/'baseline/R55_Reviewer_Replay_PRIVATE.zip',r55)
            # Write only in isolated copies, then compare the fresh verifier outputs.
            original_qa=(compact/'results/independent_qa.json').read_bytes();original_comparison=(compact/'results/comparison.csv').read_bytes()
            run_cmd(out,'02_compact',compact/'verify_compact.py','--root',r55,'--out',compact/'results')
            need((compact/'results/independent_qa.json').read_bytes()==original_qa and (compact/'results/comparison.csv').read_bytes()==original_comparison,'Compact replay output mismatch')
            qa=json.loads(original_qa);need(qa['status']=='PASS','Compact verifier status');status['checks']['compact']=qa['counts'];save()
            msg=run_cmd(out,'03_exact_frontier',pp/'verify_exact_frontier_histogram.py','--replay',replay_zip,'--frontier',pp/'JUPYTER_ALL_BUDGETS.csv');hist=json.loads(msg);need(hist['status']=='PASS' and hist['budgets']==147,'Frontier replay mismatch');status['checks']['frontier']={k:hist[k] for k in ('budgets','row_pattern_options_checked','nominal_checks','capped_checks')};save()
            run_cmd(out,'04_optimum_families',pr/'check_family_restrictions.py','--replay',replay_zip,'--candidate',family_zip,'--out',out/'restriction_QA.json');same(out/'restriction_QA.json',pr/'restriction_QA.json');q=json.loads((out/'restriction_QA.json').read_text());need(q['status']=='PASS','Family replay status');status['checks']['families']={k:q[k] for k in ('family_count_matches','small_exhaustive_cases','restriction_cases','feasible_witnesses','no_optimum_at_fixed_cost')};save()
            # Check the exact figure CSV is the same frozen output used for the manuscript.
            source=t/'latex';extract(base/'REVIEW_X_R58_EP3_Editable_Source.zip',source)
            same(source/'figure_reproduction/JUPYTER_OPTIMUM_FAMILY_ALL_BUDGETS.csv',pr/'JUPYTER_OPTIMUM_FAMILY_ALL_BUDGETS.csv')
            family=t/'family';extract(family_zip,family);same(family/'JUPYTER_OPTIMUM_FAMILY_ALL_BUDGETS.csv',pr/'JUPYTER_OPTIMUM_FAMILY_ALL_BUDGETS.csv');same(family/'OPTIMAL_WITNESS_FAMILY.json',pr/'OPTIMAL_WITNESS_FAMILY.json')
            rows=read_csv(pr/'JUPYTER_OPTIMUM_FAMILY_ALL_BUDGETS.csv');need(len(rows)==147 and [int(r['budget']) for r in rows]==list(range(147)),'Figure data budget coverage');status['checks']['figure_source']={'rows':147,'copies_identical':True};save()
            if sources:
                rr=out/'source_family';run_cmd(out,'05_original_source',family/'verify_optimum_family.py','--paper',prior_zip,'--sources',sources,'--out',rr)
                for n in ('OPTIMAL_WITNESS_FAMILY.json','JUPYTER_OPTIMUM_FAMILY_ALL_BUDGETS.csv'):same(rr/n,pr/n)
                q=json.loads((rr/'OPTIMAL_WITNESS_FAMILY.json').read_text());need(q['status']=='PASS_PRIVATE_CANDIDATE','Source replay status');status['checks']['source_projection']=q['QA'];status['openpyxl']=openpyxl.__version__;save()
            else:status['checks']['source_projection']='NOT RUN: no original source directory supplied'
            # Copy final reader-facing files only after all requested checks pass.
            read=out/'reading';read.mkdir()
            for n in ('REVIEW_X_Manuscript.pdf','REVIEW_X_Supplement.pdf','REVIEW_X_Technical_Archive.pdf','REVIEW_X_Main_and_Supplement.pdf','REVIEW_X_Complete_Reading.pdf'):
                shutil.copy2(base/n,read/n);same(base/n,read/n)
            status['checks']['reading_files_copied']=5
            status['status']='PASS_SOURCE_REPLAY' if sources else 'PASS_ARCHIVE_ONLY';save()
    except Exception as e:
        status['status']='HOLD';status['error']=str(e);save();raise
    print(json.dumps(status,indent=2))
if __name__=='__main__':main()
