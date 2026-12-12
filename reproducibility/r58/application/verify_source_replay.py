#!/usr/bin/env python3
"""Verify a literal REVIEW-X claim certificate against original source bytes.
Standard library only. No source corrections, semantic validation, or formula evaluation.
Fail closed for ambiguous schemas and unsupported source layouts.
"""
import argparse,csv,hashlib,io,json,posixpath,re,zipfile
from pathlib import Path
from xml.etree import ElementTree as ET
from verify_easy_audit import check,require,normalize,MISSING

PORTO='14689de7b00df9987f7811a3a1305ff4f17d770c88772658b01b51d2e7fb5e36'
IDENTIFIERS={'reference number','ref number','study id','study identifier','author, year','record id','id'}
W='{http://schemas.openxmlformats.org/wordprocessingml/2006/main}'
X='{http://schemas.openxmlformats.org/spreadsheetml/2006/main}'
REL='{http://schemas.openxmlformats.org/officeDocument/2006/relationships}'
PR='{http://schemas.openxmlformats.org/package/2006/relationships}'
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def nonempty(c):return any(normalize(v) for v in c)
def text(e):return '' if e is None else ''.join(e.itertext())
def xml(z,name):return ET.fromstring(z.read(name))
def office(p):
    z=zipfile.ZipFile(p)
    infos=z.infolist(); require(len(infos)<=3000 and len({i.filename for i in infos})==len(infos),'Ambiguous or oversized Office archive')
    require(all(i.file_size<=40*1024*1024 and not i.flag_bits&1 for i in infos) and sum(i.file_size for i in infos)<=120*1024*1024,'Unsupported Office archive size/encryption')
    require(z.testzip() is None,'Office archive CRC failure')
    return z

def colnum(s):
    m=re.fullmatch(r'([A-Z]+)[1-9][0-9]*',s);require(m is not None,'Invalid spreadsheet coordinate')
    v=0
    for c in m.group(1):v=v*26+ord(c)-64
    require(1<=v<=512,'Column limit exceeded');return v-1

def xlsx(p):
    out=[]
    with office(p) as z:
        wb=xml(z,'xl/workbook.xml'); rel=xml(z,'xl/_rels/workbook.xml.rels')
        links={r.attrib['Id']:r.attrib['Target'] for r in rel.findall(PR+'Relationship') if r.get('TargetMode')!='External'}
        ss=[]
        if 'xl/sharedStrings.xml' in z.namelist():ss=[''.join(text(t) for t in si.iter(X+'t')) for si in xml(z,'xl/sharedStrings.xml').findall(X+'si')]
        for sh in wb.iter(X+'sheet'):
            target=links.get(sh.get(REL+'id'))
            if not target:continue
            path=target.lstrip('/') if target.startswith('/') else posixpath.normpath(posixpath.join('xl',target))
            if not path.startswith('xl/worksheets/'):continue
            root=xml(z,path); rows=[]; seen=set()
            for rr in root.iter(X+'row'):
                num=int(rr.attrib['r']);require(num>0 and num not in seen,'Duplicate/invalid worksheet row');seen.add(num)
                cells={};has=False
                for c in rr.findall(X+'c'):
                    i=colnum(c.attrib['r']);require(i not in cells and int(re.search(r'\d+$',c.attrib['r']).group())==num,'Duplicate/inconsistent cell coordinate')
                    typ=c.get('t');v=c.find(X+'v')
                    if c.find(X+'f') is not None or typ=='e':value=None;has=True
                    elif typ=='s':
                        idx=int(text(v));require(0<=idx<len(ss),'Invalid shared string index');value=ss[idx]
                    elif typ=='inlineStr':value=''.join(text(t) for t in c.iter(X+'t'))
                    else:value=text(v)
                    cells[i]=value;has=has or bool(normalize(value))
                if has:rows.append((num,[cells.get(i,'') for i in range(max(cells)+1)]))
            if rows:out.append((sh.attrib['name'],rows))
    return out

def docx(p):
    out=[]
    with office(p) as z:
        root=xml(z,'word/document.xml')
        for i,t in enumerate(root.iter(W+'tbl'),1):
            if any(t.iter(W+'vMerge')) or any(int(s.get(W+'val','1'))>1 for s in t.iter(W+'gridSpan')) or len(list(t.iter(W+'tbl')))>1:continue
            rows=[]
            for j,r in enumerate(t.findall(W+'tr'),1):
                cells=['\n'.join(''.join(text(q) for q in par.iter(W+'t')) for par in c.iter(W+'p')) for c in r.findall(W+'tc')]
                if nonempty(cells):rows.append((j,cells))
            if rows:
                suffix=' / '.join(rows[0][1][:3]); suffix=suffix.encode('utf-16-le')[:200].decode('utf-16-le',errors='ignore')
                out.append((f'Table {i} — {suffix}',rows))
    return out

def read_tables(p):
    require(p.is_file() and p.stat().st_size<=15*1024*1024,'Missing or oversized source')
    ext=p.suffix.lower()
    if ext=='.xlsx':return xlsx(p)
    if ext=='.docx':return docx(p)
    if ext in {'.csv','.tsv'}:
        # CSV record number, not physical line number; quoted multiline fields are one record.
        s=p.read_bytes().decode('utf-8-sig');rows=list(csv.reader(io.StringIO(s,newline=''),delimiter='\t' if ext=='.tsv' else ',',strict=True))
        return [('Data',[(i,r) for i,r in enumerate(rows,1) if nonempty(r)])]
    raise ValueError('Unsupported source format')

def replay(a,p):
    p=Path(p);s=a['source'];require(s.get('synthetic') is False or (s.get('synthetic') is True and s.get('sha256')=='eed08a3495c19216d853b5d5f59f6c44686c022f3b9ffb02bf661a7ddf6d233a'),'A real file-backed certificate is required (embedded Excel teaching example allowed)')
    require(sha(p)==s['sha256'],'Source SHA-256 mismatch')
    # Independently check literal mapping, threshold, witness, and minimum using the retained checker.
    base=check(a,p)
    sheets=read_tables(p); chosen=[rows for name,rows in sheets if name==s['sheet']];require(len(chosen)==1,'Selected table missing or ambiguous')
    h=s['header_row'];require(type(h) is int and h>0,'Invalid header row')
    heads=[cells for num,cells in chosen[0] if num==h]; require(len(heads)==1,'Header row missing or ambiguous')
    rows=[(num,cells) for num,cells in chosen[0] if num>h];require(len(rows)==len(a['records']) and 1<=len(rows)<=10000,'Eligible row count mismatch')
    width=max(len(heads[0]),max(len(cells) for _,cells in rows));require(width<=512,'Column limit')
    headers=[(str(heads[0][i] or '').strip() if i<len(heads[0]) else '') or f'Column {i+1} (unnamed)' for i in range(width)]
    def unique_col(name):
        hits=[i for i,v in enumerate(headers) if v==name];require(len(hits)==1,f'Column name missing/ambiguous: {name}');return hits[0]
    recognized=[i for i,v in enumerate(headers) if normalize(v) in IDENTIFIERS]
    idc=None if s['id_column']=='source row' else unique_col(s['id_column'])
    bc=None if s['block_column']=='one group per record' else unique_col(s['block_column'])
    if recognized:require(idc in recognized,'Recognized study identifier must be used; no row-number bypass or substitute field')
    if s['sha256']==PORTO:require(s['sheet']==sheets[0][0] and bool(recognized) and idc==recognized[0],'Pinned Porto projection or identifier is not admitted')
    cols=[]
    for c in a['conditions']:
        i=c['col'];require(type(i) is int and 0<=i<width and c['header']==headers[i],'Condition column/header mismatch');cols.append(i)
    def cell(cells,i):return cells[i] if i<len(cells) else ''
    def st(v):return '' if v is None else str(v).strip()
    # No silent renormalization of identifiers. Exact raw string values as imported by app.
    for (num,cells),r in zip(rows,a['records']):
        identifier=f'Row {num}' if idc is None else st(cell(cells,idc));block=identifier if bc is None else st(cell(cells,bc))
        require(type(r['row']) is int and r['row']==num and r['locator']==f"{s['sheet']}, row {num}",f'Row/locator mismatch at source row {num}')
        require(r['id']==identifier and r['block']==block,f'Identifier/group mismatch at source row {num}')
        require(r['values']==[cell(cells,i) for i in cols],f'Raw field mismatch at source row {num}')
    return {**base,'status':'PASS_SOURCE_REPLAY_AND_DECLARED_CERTIFICATE','table':s['sheet'],'rows_replayed':len(rows),'field_values_replayed':len(rows)*len(cols),'scope':'Exact selected source bytes, row/field/identity/group transcription, declared claim and witness. Not semantic coding validity, search completeness, independent study identity or source admission.'}

def comparison(a):
    require(a['schema']=='REVIEW-X-source-comparison-v1' and type(a['scope_declared']) is bool,'Wrong comparison schema or scope')
    rs=a['rows'];require(isinstance(rs,list) and 1<=len(rs)<=1000,'Invalid group count')
    seen=set();out=[];limit=2**53-1
    for r in rs:
        g=r['group'];require(isinstance(g,str) and 0<len(g)<=160 and g==g.strip() and g.lower() not in seen,'Invalid/duplicate group');seen.add(g.lower())
        n,m,l,u=(r[k] for k in ['n','published','lower','upper']);require(all(type(v) is int and 0<=v<=limit for v in (n,m,l,u)) and n>=1 and l<=u<=n,'Invalid group counts')
        status='OUTSIDE_COHORT' if m>n else 'INCOMPATIBLE' if not l<=m<=u else 'COMPATIBLE_NOT_EQUIVALENT'
        require(r['status']==status,'Group status mismatch');out.append(status)
    totals={k:sum(r[k] for r in rs) for k in ['n','published','lower','upper']};require(all(v<=limit for v in totals.values()) and a['totals']==totals,'Total mismatch')
    inside=totals['lower']<=totals['published']<=min(totals['upper'],totals['n'])
    decision='HOLD_NUMERIC_CONFLICT' if any(v!='COMPATIBLE_NOT_EQUIVALENT' for v in out) else 'NUMERICALLY_COMPATIBLE_NOT_MERGE_AUTHORIZED' if a['scope_declared'] else 'HOLD_SCOPE_UNCONFIRMED'
    require(a['pooled_inside'] is inside and a['decision']==decision and a['merge_authorized'] is False,'Comparison decision mismatch')
    return {'status':'PASS_DECLARED_COMPARISON_ARITHMETIC','groups':len(rs),'decision':decision,'merge_authorized':False,'scope':'Recomputes arithmetic of supplied comparison only. Does not verify subgroup disjointness, common coding, or the entered counts against sources.'}

def main():
    ap=argparse.ArgumentParser(description=__doc__);ap.add_argument('certificate',type=Path);ap.add_argument('--source',type=Path);args=ap.parse_args()
    a=json.loads(args.certificate.read_text(encoding='utf-8'))
    if a.get('schema')=='REVIEW-X-source-comparison-v1':require(args.source is None,'Comparison uses declared counts only');result=comparison(a)
    else:require(args.source is not None,'Original source required');result=replay(a,args.source)
    print(json.dumps(result,indent=2,ensure_ascii=False))
if __name__=='__main__':main()
