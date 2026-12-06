"""Demonstrate the inherited CLI/HTML malformed-input discrepancy."""
from pathlib import Path
from tempfile import TemporaryDirectory
from claim_audit import FIELDS,read,audit
from portable import parse
s=','.join(FIELDS)+'\nC,Claim,Fixed scope,V1,absence,,U,B,0,1,locator"oops\n'
with TemporaryDirectory() as d:
 p=Path(d)/'bad.csv';p.write_text(s);assert audit(read(p))[0][0]['state']=='CERTIFIED_TRUE'
try:parse(s)
except ValueError:print('PASS: R17 CLI accepts malformed unquoted quote; R18 portable profile rejects it.')
else:raise AssertionError('Malformed input accepted')
