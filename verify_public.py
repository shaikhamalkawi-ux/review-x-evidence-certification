"""Verify exact public payload and included independent certificate checks."""
import csv,hashlib,json,re,sys
from pathlib import Path
ROOT=Path(__file__).resolve().parent
H=lambda p:hashlib.sha256(p.read_bytes()).hexdigest()
assert (ROOT/'SHA256SUMS.txt').is_file();entries={}
for line in (ROOT/'SHA256SUMS.txt').read_text().splitlines():
 h,n=line.split('  ',1);p=Path(n);assert not p.is_absolute() and '..' not in p.parts and n not in entries;entries[n]=h;assert (ROOT/p).is_file() and H(ROOT/p)==h,n
actual={p.relative_to(ROOT).as_posix() for p in ROOT.rglob('*') if p.is_file() and p!=ROOT/'SHA256SUMS.txt' and '.git' not in p.parts and '__pycache__' not in p.parts}
# Historical archives may themselves have a named checksum file; manifest equality here concerns root payload only.
assert actual==set(entries),(actual-set(entries),set(entries)-actual)
assert H(ROOT/'docs/claim-audit.html')=='6b250818ca1ad4fd6c99999eb9ff32f8d62d14e91edafc7c7e6302c5c5bfb02c'
for n in ['claim_audit.js','portable.js']:assert H(ROOT/'docs/assets'/n)==H(ROOT/'portable/src'/n)
sy=ROOT/'cases/synergy';meta=json.loads((sy/'source/synergy_v1_metadata.json').read_text())['data'];assert meta['license']['name']=='CC0-1.0';sources=list(csv.DictReader((sy/'results/source_manifest.csv').open()));assert len(sources)==3
for r in sources:
 p=sy/'source'/(r['dataset']+'_labels.csv');assert H(p)==r['sha256'] and hashlib.sha1(p.read_bytes()).hexdigest()==r['sha1'] and p.stat().st_size==int(r['bytes']);assert list(csv.DictReader(p.open())) and set(next(csv.DictReader(p.open())).keys())=={'openalex_id','doi','pmid','label_included'}
# Explicit public file-type allowlist. No source PDF, document, workbook, archive, or private locator allowed.
for n in entries:
 p=ROOT/n;assert p.suffix in {'.py','.js','.html','.csv','.json','.md','.txt'} or p.name in {'.nojekyll','.gitignore'},n
 s=p.read_text(encoding='utf-8-sig');assert not re.search(r'drive\.google\.com|docs\.google\.com|'+r'/mnt'+r'/data|github_pat_[A-Za-z0-9_]{20,}|ghp_[A-Za-z0-9]{20,}|-----BEGIN (?:RSA |EC |OPENSSH )?PRIVATE KEY-----',s),n
for s in re.findall(r'(?:src|href)="([^"]+)"',(ROOT/'docs/index.html').read_text()):
 if not s.startswith(('http://','https://','#')):assert (ROOT/'docs'/s).is_file(),s
sys.path.insert(0,str(ROOT/'portable/src'));from verify_certificate import verify
certs=list((ROOT/'portable/outputs').glob('*/certificate.json'))+list((ROOT/'portable/cases/education/outputs').glob('*_certificate.json'))
for p in certs:assert verify(json.loads(p.read_text()))['status']=='PASS',p
print(json.dumps({'manifest_files':len(entries),'cc0_source_files':len(sources),'stored_certificates':len(certs),'status':'PASS'},indent=2))
