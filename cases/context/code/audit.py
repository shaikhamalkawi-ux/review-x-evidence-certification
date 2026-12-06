"""Replay frozen Appendix H descriptive-context audit. Python 3.10+, standard library."""
from pathlib import Path
from collections import Counter, defaultdict
from itertools import product, combinations
from xml.etree import ElementTree as ET
from zipfile import ZipFile
import csv, hashlib, json, re, sqlite3, argparse
ROOT=Path(__file__).resolve().parents[1]
SOURCE=ROOT/'sources/CL2-17-e1152-s009.xlsx'
SHA='0434c8919556da27ef2af7f97a3b29d3014ceb27fde05ec090b357f2b450714e'
HTML_SHA='6911517ca89c4f42d25b243d12dd946182cb7125358cedba59a0bf0f2239e782'
METHODS=['CAI','Coaching_personnel','Incentives','Medium_group','Other_method','Peer_assisted','Progress_monitoring','Small_group']
SUBJECTS=['Reading','Math','Composite']; TIMES=['Post','Follow_up']
PAIRS=list(combinations(range(3),2)); QUERIES=list(product(METHODS,SUBJECTS,TIMES))
N={'m':'http://schemas.openxmlformats.org/spreadsheetml/2006/main'}
def sha(p):return hashlib.sha256(p.read_bytes()).hexdigest()
def load():
    assert sha(SOURCE)==SHA
    assert sha(ROOT/'sources/ED_review.html')==HTML_SHA
    html=(ROOT/'sources/ED_review.html').read_text(encoding='utf-8')
    assert '10.1002/cl2.1152' in html and 'CL2-17-e1152-s009.xlsx' in html
    with ZipFile(SOURCE) as z:
        assert z.testzip() is None
        ss=[''.join(t.text or '' for t in x.findall('.//m:t',N)) for x in ET.fromstring(z.read('xl/sharedStrings.xml'))]
        def rows(sheet):
            for r in ET.fromstring(z.read('xl/worksheets/'+sheet+'.xml')).findall('.//m:sheetData/m:row',N):
                d={}
                for c in r.findall('m:c',N):
                    assert c.find('m:f',N) is None, 'Unexpected formula in locked data'
                    v=c.find('m:v',N)
                    if v is None:continue
                    k=re.sub(r'\d','',c.attrib['r']); d[k]=ss[int(v.text)] if c.attrib.get('t')=='s' else v.text
                yield int(r.attrib['r']),d
        info=dict(rows('sheet1')); assert 'Appendix H' in info[1]['A']; assert info[11]['B']=='Number identifying the study cluster.'
        rr=list(rows('sheet2')); header=rr[0][1]; assert len(header)==71 and len(set(header.values()))==71
        fields=list(header.values()); data=[dict(row=i,**{h:d.get(k) for k,h in header.items()}) for i,d in rr[1:]]
    assert len(data)==1334 and all(d['Study_ID'] and d['Authors'] and d['Title'] for d in data)
    assert set(d['Test_subject'] for d in data)==set(SUBJECTS)
    assert all(d[m] in ('0','1') for d in data for m in METHODS+TIMES)
    assert all(int(d['Post'])+int(d['Follow_up'])==1 for d in data)
    return data,fields

def group(data):
    g=defaultdict(list)
    for d in data:g[d['Study_ID']].append(d)
    return dict(sorted(g.items()))

def classify(ds,m,s,t):
    patterns=[(d['row'],(d[m]=='1',d['Test_subject']==s,d[t]=='1')) for d in ds]
    single=[next((r for r,p in patterns if p[i]),None) for i in range(3)]
    pair=[next((r for r,p in patterns if p[i] and p[j]),None) for i,j in PAIRS]
    exact=[r for r,p in patterns if all(p)]
    u=all(x is not None for x in single); p=all(x is not None for x in pair); e=bool(exact)
    assert e<=p<=u
    return int(u),int(p),int(e),single,pair,exact

def grid(groups,scope):
    rows=[]
    for k,ds in groups.items():
        for m,s,t in QUERIES:
            u,p,e,sw,pw,ew=classify(ds,m,s,t)
            rows.append(dict(scope=scope,unit=k,method=m,subject=s,time=t,unary=u,pairwise=p,exact=e,exact_row_count=len(ew),exact_witness_row=ew[0] if ew else '',method_witness=sw[0],subject_witness=sw[1],time_witness=sw[2],method_subject_witness=pw[0],method_time_witness=pw[1],subject_time_witness=pw[2]))
    return rows

def majority(g):
    rr=[]
    for k,ds in g.items():
        f=[d for d in ds if d['Follow_up']=='1']
        if not f:continue
        p=[d for d in ds if d['Post']=='1']
        subjects=sorted({d['Test_subject'] for d in f}); A=any(d['Small_group']=='1' for d in f); B=bool(p); C=subjects==['Reading']; R='Reading' in subjects
        rr.append(dict(study_id=k,report_labels=' | '.join(sorted({d['Authors'] for d in ds})),post_rows=len(p),follow_up_rows=len(f),follow_up_subjects=' | '.join(subjects),small_group_values=' | '.join(sorted({d['Small_group'] for d in f})),A_small_group=int(A),B_both_windows=int(B),C_reading_only=int(C),any_reading=int(R),AB=int(A and B),AC=int(A and C),BC=int(B and C),ABC=int(A and B and C),AB_any_reading=int(A and B and R),first_post_row=p[0]['row'] if p else '',first_follow_row=f[0]['row'],small_group_follow_row=next((d['row'] for d in f if d['Small_group']=='1'),''),follow_up_source_rows=';'.join(str(d['row']) for d in f)))
    return rr

def sql_independent(data,rows,gr):
    """Independent SQL conditional counts from normalized observed relation, no Python pattern reuse."""
    con=sqlite3.connect(':memory:'); con.execute('CREATE TABLE obs (unit TEXT,row_id INT,subject TEXT,period TEXT,'+','.join(m+' INT' for m in METHODS)+')')
    con.executemany('INSERT INTO obs VALUES ('+','.join(['?']*12)+')',[(d['Study_ID'],d['row'],d['Test_subject'],'Post' if d['Post']=='1' else 'Follow_up',*[int(d[m]) for m in METHODS]) for d in data])
    by={(r['scope'],r['unit'],r['method'],r['subject'],r['time']):(r['unary'],r['pairwise'],r['exact']) for r in rows}
    check=0
    for scope in ['register','study_cluster']:
        for m,s,t in QUERIES:
            sql=f'''SELECT {"'ALL'" if scope=='register' else 'unit'}, MAX({m}=1),MAX(subject=?),MAX(period=?),MAX({m}=1 AND subject=?),MAX({m}=1 AND period=?),MAX(subject=? AND period=?),MAX({m}=1 AND subject=? AND period=?) FROM obs'''
            if scope=='study_cluster': sql+=' GROUP BY unit'
            for unit,a,b,c,ab,ac,bc,abc in con.execute(sql,(s,t,s,t,s,t,s,t)):
                assert by[scope,unit,m,s,t]==(int(a and b and c),int(ab and ac and bc),abc);check+=1
    # Study cluster majority: all rows satisfy time partition, use conditional aggregates.
    q='''SELECT unit, SUM(period='Post'),SUM(period='Follow_up'),MAX(period='Follow_up' AND Small_group=1),MAX(period='Follow_up' AND subject!='Reading'),MAX(period='Follow_up' AND subject='Reading') FROM obs GROUP BY unit HAVING SUM(period='Follow_up')>0'''
    expected={r['study_id']:r for r in gr}; j=0
    for k,post,follow,a,notread,read in con.execute(q):
        r=expected[k]; assert (post,follow,a,int(post>0),int(read and not notread),read)==(r['post_rows'],r['follow_up_rows'],r['A_small_group'],r['B_both_windows'],r['C_reading_only'],r['any_reading']);j+=1
    con.close();return check,j

def write_csv(path,rows):
    with path.open('w',encoding='utf-8',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(rows[0])); w.writeheader();w.writerows(rows)

def summarize(grid_rows):
    return dict(queries=len(grid_rows),unary_present=sum(r['unary'] for r in grid_rows),pairwise_present=sum(r['pairwise'] for r in grid_rows),exact_present=sum(r['exact'] for r in grid_rows),unary_unsupported=sum(r['unary'] and not r['exact'] for r in grid_rows),pairwise_unsupported=sum(r['pairwise'] and not r['exact'] for r in grid_rows))

def run(out):
    data,fields=load(); g=group(data); gr=majority(g); whole=grid({'ALL':data},'register'); grouped=grid(g,'study_cluster'); allrows=whole+grouped
    check,j=sql_independent(data,allrows,gr)
    assert check==9408 and j==27
    unique={}; duplicate_rows=[]
    for d in data:
        key=tuple(d[k] for k in fields)
        if key in unique:duplicate_rows.append(dict(duplicate_row=d['row'],first_identical_row=unique[key]['row'],study_id=d['Study_ID'],period='Post' if d['Post']=='1' else 'Follow_up'))
        else:unique[key]=d
    dedup=list(unique.values()); gd=group(dedup)
    # Boolean query membership invariance under exact duplicate suppression, not a new inclusion rule.
    for r in allrows:
        ds=dedup if r['scope']=='register' else gd[r['unit']]
        assert classify(ds,r['method'],r['subject'],r['time'])[:3]==(r['unary'],r['pairwise'],r['exact'])
    gdmaj=majority(gd)
    assert [(r['study_id'],r['ABC'],r['A_small_group'],r['B_both_windows'],r['C_reading_only']) for r in gdmaj]==[(r['study_id'],r['ABC'],r['A_small_group'],r['B_both_windows'],r['C_reading_only']) for r in gr]
    totals={k:sum(r[k] for r in gr) for k in ['A_small_group','B_both_windows','C_reading_only','any_reading','AB','AC','BC','ABC','AB_any_reading']}
    assert totals==dict(A_small_group=22,B_both_windows=21,C_reading_only=19,any_reading=21,AB=17,AC=16,BC=16,ABC=13,AB_any_reading=13)
    assert all(len({d['Small_group'] for d in g[r['study_id']]})==1 for r in gr)
    assert all(set(d['Test_subject'] for d in g[r['study_id']])==set(d['Test_subject'] for d in g[r['study_id']] if d['Follow_up']=='1') for r in gr)
    assert len(g)==195 and len(gr)==27 and len(duplicate_rows)==9
    reg=summarize(whole); clu=summarize(grouped)
    assert reg==dict(queries=48,unary_present=48,pairwise_present=32,exact_present=29,unary_unsupported=19,pairwise_unsupported=3)
    assert clu==dict(queries=9360,unary_present=322,pairwise_present=320,exact_present=320,unary_unsupported=2,pairwise_unsupported=0)
    # No inference of intervention identity from the program name field.
    report_groups=defaultdict(list)
    for d in data:report_groups[d['Authors'],d['Title']].append(d)
    assert len(report_groups)==202
    sr=[d for d in data if d['Follow_up']=='1' and d['Small_group']=='1' and d['Test_subject']=='Reading']
    summary=dict(source_sha256=SHA,education_html_sha256=HTML_SHA,rows=len(data),fields=len(fields),clusters=len(g),report_label_title_pairs=len(report_groups),post_rows=sum(d['Post']=='1' for d in data),follow_up_rows=sum(d['Follow_up']=='1' for d in data),post_clusters=sum(any(d['Post']=='1' for d in ds) for ds in g.values()),follow_up_clusters=len(gr),follow_up_report_pairs=sum(any(d['Follow_up']=='1' for d in ds) for ds in report_groups.values()),both_window_report_pairs=sum(any(d['Post']=='1' for d in ds) and any(d['Follow_up']=='1' for d in ds) for ds in report_groups.values()),exact_duplicate_rows=len(duplicate_rows),duplicate_periods=dict(Counter(r['period'] for r in duplicate_rows)),unique_rows_after_exact_dedup=len(dedup),post_rows_after_exact_dedup=sum(d['Post']=='1' for d in dedup),follow_up_rows_after_exact_dedup=sum(d['Follow_up']=='1' for d in dedup),study_cluster_majority=totals,strict_majority_threshold=14,small_group_reading_follow_up_same_row_count=len(sr),small_group_reading_follow_up_same_row_cluster_count=len({d['Study_ID'] for d in sr}),register_grid=reg,cluster_grid=clu,independent_sql_grid_checks=check,independent_sql_majority_checks=j,dedup_grid_checks=len(allrows),dedup_majority_checks=len(gr),study_name_keys=len({(d['Study_ID'],d['Name']) for d in data}),report_name_keys=len({(d['Study_ID'],d['Authors'],d['Title'],d['Name']) for d in data}),scope='Appendix H raw coded rows and author-declared study clusters only; not the exact meta-analytic selection, intervention identities, independently recoded primary studies, effects, or universal absence.')
    assert summary['post_rows']==1041 and summary['follow_up_rows']==293 and summary['post_clusters']==189 and len(sr)==246 and summary['small_group_reading_follow_up_same_row_cluster_count']==17
    out.mkdir(parents=True,exist_ok=True)
    write_csv(out/'study_followup_certificates.csv',gr);write_csv(out/'register_query_grid.csv',whole);write_csv(out/'study_cluster_query_grid.csv',grouped);write_csv(out/'unsupported_projection_witnesses.csv',[r for r in allrows if r['unary'] and not r['exact']]);write_csv(out/'exact_duplicate_rows.csv',duplicate_rows)
    # Scope reconciliation: counts from source paper and entire supplied workbook are kept distinct.
    reconc=[('Overall effect rows',1334,len(data),'MATCH'),('Study clusters',195,len(g),'MATCH'),('Short-term selected effect rows',1030,summary['post_rows'],'DIFFERENT_SCOPE_OR_SELECTION_HOLD'),('Follow-up selected effect rows',195,summary['follow_up_rows'],'DIFFERENT_SCOPE_OR_SELECTION_HOLD'),('Follow-up study clusters',27,len(gr),'NUMERIC_MATCH_UNIT_QUALIFIED'),('Both windows among follow-up',22,totals['B_both_windows'],'DIFFERENT_SCOPE_OR_SELECTION_HOLD'),('Small-group among follow-up',22,totals['A_small_group'],'NUMERIC_MATCH_UNIT_QUALIFIED'),('Reading only among follow-up',19,totals['C_reading_only'],'NUMERIC_MATCH_UNIT_QUALIFIED')]
    write_csv(out/'published_vs_workbook_counts.csv',[dict(quantity=k,published=p,raw_workbook=w,status=s) for k,p,w,s in reconc]);(out/'summary.json').write_text(json.dumps(summary,indent=2,ensure_ascii=False)+'\n',encoding='utf-8')
    return summary
if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--out',type=Path,default=ROOT/'outputs');a=p.parse_args();print(json.dumps(run(a.out),indent=2,ensure_ascii=False))
