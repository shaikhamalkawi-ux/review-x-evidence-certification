#!/usr/bin/env python3
"""Verify an extracted private R58-EP3 author-review package without modifying it."""
import hashlib,zipfile,io
from pathlib import Path
r=Path(__file__).resolve().parent
rows=[line.split('  ',1) for line in (r/'SHA256SUMS.txt').read_text().splitlines() if line]
assert len(rows)==len({n for _,n in rows})
assert set(n for _,n in rows)=={p.relative_to(r).as_posix() for p in r.rglob('*') if p.is_file() and p.name!='SHA256SUMS.txt'}
count=0
def check_zip(raw):
 global count
 with zipfile.ZipFile(io.BytesIO(raw)) as z:
  assert z.testzip() is None
  count+=1
  for n in z.namelist():
   if n.lower().endswith('.zip'):check_zip(z.read(n))
for h,n in rows:
 p=r/n;assert p.resolve().is_relative_to(r.resolve());data=p.read_bytes();assert hashlib.sha256(data).hexdigest()==h,n
 if p.suffix=='.zip':check_zip(data)
print(f'PASS {len(rows)}/{len(rows)} manifested files; {count} nested ZIP checks')
