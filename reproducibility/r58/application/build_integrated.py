#!/usr/bin/env python3
"""Patch only the v2.1 admission wrapper and reviewer instructions; preserve claim engine."""
from pathlib import Path
import hashlib,sys
BASE='ee1d84f6dd1c1ed9594358316c498a6815d8b89b6c319c3389067bd906befd34'
base=Path(sys.argv[1]).read_bytes()
if hashlib.sha256(base).hexdigest()!=BASE: raise ValueError('Unexpected v2.1 HTML baseline')
s=base.decode('utf-8')
def change(a,b):
 global s
 if s.count(a)!=1:raise ValueError('Unexpected base anchor: '+a[:80])
 s=s.replace(a,b)
change("const sgBaseClassify=classify;classify=function(){if(table&&source&&!source.synthetic){const recognized=table.headers.findIndex(h=>/^(reference number|ref number|study id|study identifier|author, year|record id|id)$/i.test(h.trim()));if(source.hash===PORTOHASH){if(table.sheet!==source.sheets[0].name)fail('HOLD: this Porto sheet is a dependent projection. Select the main matrix.');if(recognized<0||$('idCol').value!==String(recognized))fail('HOLD: use the main Porto study identifier, not source row numbers or another field.');}if(recognized>=0&&$('idCol').value==='row')fail('HOLD: a study identifier column is present. Select the identifier; row numbers cannot bypass duplicate or missing IDs.');}return sgBaseClassify();};", """// Share the replay admission policy; no generic semantic identity inference.
const sgIDNames=new Set(['reference number','ref number','study id','study identifier','author, year','record id','id']);
const sgRecognized=()=>table.headers.map((h,i)=>sgIDNames.has(norm(h))?i:-1).filter(i=>i>=0);
const sgPriorBuild=buildTable;buildTable=function(){sgPriorBuild();if(table&&source&&!source.synthetic){const recognized=sgRecognized();if(recognized.length&&$('idCol').value==='row')$('idCol').value=String(recognized[0]);}};
const sgBaseClassify=classify;classify=function(){if(table&&source&&(!source.synthetic||source.hash===starterExampleHash)){
 const recognized=sgRecognized(), idc=$('idCol').value, bc=$('blockCol').value;
 if(source.hash===PORTOHASH){if(table.sheet!==source.sheets[0].name)fail('HOLD: this Porto sheet is a dependent projection. Select the main matrix.');if(!recognized.length||idc!==String(recognized[0]))fail('HOLD: use the main Porto study identifier, not source row numbers or another field.');}
 if(recognized.length&&!recognized.includes(Number(idc)))fail('HOLD: a study identifier column is present. Select a recognized identifier; neither row numbers nor a substitute field may bypass it.');
 for(const [selected,sentinel,label] of [[idc,'row','Study identifier'],[bc,'id','Withdrawal group']]){if(selected===sentinel)continue;const i=Number(selected);if(!Number.isInteger(i)||i<0||i>=table.headers.length||table.headers.filter(h=>h===table.headers[i]).length!==1)fail('HOLD: '+label+' column name is ambiguous. Give each selected column a unique header in a clean source export.');}
 }return sgBaseClassify();};""")
change('<title>REVIEW-X | Guided claim audit — Source Guard candidate</title>','<title>REVIEW-X | Guided claim audit — Source Guard and Replay candidate</title>')
change('REVIEW-X · GUIDED AUDIT · SOURCE GUARD CANDIDATE</div>','REVIEW-X · GUIDED AUDIT · SOURCE GUARD + REPLAY CANDIDATE</div>')
change('<a href="verify-easy-audit.py" download>Optional independent certificate checker (Python)</a>.','<a href="verify_source_replay.py" download>Source-replay checker (Python)</a> and <a href="verify_easy_audit.py" download>declared-certificate checker (Python)</a>. Keep both scripts together. For a real file, run the replay checker with the exported JSON and --source ORIGINAL_FILE. It checks the literal source cells and declared calculation, not the scientific correctness of your coding.')
out=Path(__file__).with_name('REVIEW_X_Guided_Audit_v2_2_ReplayAligned_CANDIDATE.html');out.write_text(s,encoding='utf-8')
print(hashlib.sha256(out.read_bytes()).hexdigest())
