"""REVIEW-X R18 portable audit certificate, fixed-cohort profile. No network."""
import argparse,csv,hashlib,json,sys
from pathlib import Path
from claim_audit import FIELDS,CARD,TASK,audit
SCHEMA='review-x/count-certificate/1'; VERSION='R18-rc1'; CORE='R17'
KEYS={'schema','tool_version','scientific_baseline','register_sha256','fields','register','cards','tasks'}

def parse(text):
    # Strict CSV syntax shared by the portable profile: no stray quotes, no trailing
    # characters after quoted fields. Normalize CRLF and CR to LF to match the browser text-area route.
    text=text.removeprefix('\ufeff').replace('\r\n','\n').replace('\r','\n'); grid=[]; row=[]; v=[]; mode='start'; i=0
    while i<len(text):
        c=text[i]; i+=1
        if mode=='quoted':
            if c=='"':
                if i<len(text) and text[i]=='"':v.append('"');i+=1
                else: mode='closed'
            else:v.append(c)
            continue
        if c in ',\r\n':
            row.append(''.join(v));v=[];mode='start'
            if c!=',':
                if c=='\r' and i<len(text) and text[i]=='\n':i+=1
                grid.append(row);row=[]
        elif c=='"':
            if mode!='start':raise ValueError('Invalid CSV quote')
            mode='quoted'
        else:
            if mode=='closed':raise ValueError('Invalid trailing character after quote')
            v.append(c);mode='plain'
    if mode=='quoted':raise ValueError('Unterminated CSV quote')
    if row or v or mode=='closed':grid.append(row+[''.join(v)])
    if not grid or grid[0]!=FIELDS:raise ValueError('Portable profile requires exact ordered header')
    return [dict(zip(FIELDS,r)) for r in validate_matrix(grid[1:])]

def validate_matrix(matrix):
    if not isinstance(matrix,list) or not matrix:raise ValueError('Nonempty register required')
    for i,r in enumerate(matrix,2):
        if not isinstance(r,list) or len(r)!=len(FIELDS):raise ValueError(f'Row {i}: wrong field count')
        for j,v in enumerate(r):
            if not isinstance(v,str) or any(ord(c)<32 and c not in '\t\n' or 0xD800<=ord(c)<=0xDFFF for c in v):raise ValueError(f'Row {i}: invalid string')
            # Fixed cross-runtime whitespace definition. Reject leading/trailing whitespace on identifiers.
            if j!=5 and not v.strip():raise ValueError(f'Row {i}: blank field')
            if j in (0,6,7) and (v!=v.strip() or '\ufeff' in v):raise ValueError(f'Row {i}: ambiguous identifier')
            if j!=5 and not v.replace('\ufeff','').strip():raise ValueError(f'Row {i}: blank field')
    return matrix

def canonical(matrix):
    return json.dumps(matrix,ensure_ascii=False,separators=(',',':')).encode('utf-8')

def digest(matrix):return hashlib.sha256(canonical(matrix)).hexdigest()

def create(rows):
    matrix=validate_matrix([[r[k] for k in FIELDS] for r in rows]);cards,tasks=audit(rows)
    return dict(schema=SCHEMA,tool_version=VERSION,scientific_baseline=CORE,register_sha256=digest(matrix),fields=FIELDS,register=matrix,cards=cards,tasks=tasks)

def save_json(path,obj):Path(path).write_text(json.dumps(obj,ensure_ascii=False,indent=2)+'\n',encoding='utf-8')

def safe_cell(v):return "'"+v if isinstance(v,str) and v.lstrip().startswith(('=','+','-','@')) else v

def export(path,rows,fields):
    with open(path,'w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=fields);w.writeheader();w.writerows({k:safe_cell(r[k]) for k in fields} for r in rows)

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('input');p.add_argument('output');p.add_argument('--confirm-fixed-cohort',action='store_true');a=p.parse_args()
    if not a.confirm_fixed_cohort:p.error('Declare and confirm fixed eligible cohort and match coding')
    try: obj=create(parse(Path(a.input).read_bytes().decode('utf-8')))
    except (ValueError,UnicodeError) as e:p.error(str(e))
    d=Path(a.output);d.mkdir(parents=True,exist_ok=False) # no stale certificates or overwrites
    save_json(d/'certificate.json',obj);export(d/'conclusion_audit.csv',obj['cards'],CARD);export(d/'verification_tasks.csv',obj['tasks'],TASK)
    print(json.dumps(dict(claims=len(obj['cards']),tasks=len(obj['tasks']),register_sha256=obj['register_sha256'])))
if __name__=='__main__':main()
