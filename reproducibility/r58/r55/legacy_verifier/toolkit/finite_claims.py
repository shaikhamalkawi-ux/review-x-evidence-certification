"""Exact local finite-table claim certification; integer margins, Cartesian domains.
'?' means both binary values remain possible, NOT a negative code. A read can
return '?' (examined but ambiguous). This module cannot verify source coding.
"""
from itertools import product
from functools import lru_cache
import argparse,csv,json
from pathlib import Path

class Engine:
    def __init__(self,fields,claims):
        self.fields=tuple(fields);self.n=len(fields);self.claims=tuple(claims)
        if not 1<=self.n<=8 or len(set(fields))!=self.n or not all(isinstance(f,str) and f.strip() for f in fields):raise ValueError('1–8 unique named binary fields required')
        self.keys=tuple(''.join(map(str,t)) for t in product((0,1),repeat=self.n))
        if not claims or len({c['id'] for c in claims})!=len(claims):raise ValueError('unique claim ids required')
        for c in claims:
            if not c['id'] or not c.get('claim') or set(c['table'])!=set(self.keys) or any(type(v)!=int for v in c['table'].values()) or type(c.get('offset',0))!=int:raise ValueError('complete integer table, claim text and integer offset required')
        self.offset=tuple(c.get('offset',0) for c in claims)
    @lru_cache(maxsize=100000)
    def local(self,pattern):
        if len(pattern)!=self.n or set(pattern)-set('01?'):raise ValueError('bad pattern')
        keys=[k for k in self.keys if all(a=='?' or a==b for a,b in zip(pattern,k))]
        lo=[];hi=[];dep=[]
        for c in self.claims:
            t=c['table'];vs=[t[k] for k in keys];lo.append(min(vs));hi.append(max(vs))
            dep.append(tuple(pattern[j]=='?' and any(t[k]!=t[k[:j]+'1'+k[j+1:]] for k in keys if k[j]=='0') for j in range(self.n)))
        return tuple(lo),tuple(hi),tuple(dep)
    @staticmethod
    def states(lo,hi):return tuple('TRUE' if a>0 else 'FALSE' if b<=0 else 'UNRESOLVED' for a,b in zip(lo,hi))
    def totals(self,patterns):
        lo=list(self.offset);hi=list(self.offset)
        for p in patterns:
            a,b,_=self.local(tuple(p))
            for j in range(len(lo)):lo[j]+=a[j];hi[j]+=b[j]
        return lo,hi
    def audit(self,rows):
        # Each field consists of a value and a separate examined flag.
        if not rows or len({r['unit_id'] for r in rows})!=len(rows):raise ValueError('nonempty cohort with unique IDs required')
        ps=[];reads=[]
        for r in rows:
            if not r['unit_id'].strip() or not r['source_locator'].strip():raise ValueError('nonempty source locator and ID required')
            p=tuple(r[f] for f in self.fields);q=tuple(r[f+'_examined'] for f in self.fields)
            if any(v not in ('0','1') for v in q) or any(v not in ('0','1','?') for v in p) or any(e=='0' and v!='?' for v,e in zip(p,q)):raise ValueError('unexamined fields must be ?, examined flags 0/1')
            ps.append(p);reads.append(q)
        lo,hi=self.totals(ps);st=self.states(lo,hi)
        tasks=[];ambiguities=[];skips=[]
        for r,p,q in zip(rows,ps,reads):
            _,_,d=self.local(p)
            for f,name in enumerate(self.fields):
                ids=[c['id'] for j,c in enumerate(self.claims) if st[j]=='UNRESOLVED' and d[j][f]]
                base={'unit_id':r['unit_id'],'source_locator':r['source_locator'],'field':name,'affects_unresolved':ids}
                if q[f]=='0':(tasks if ids else skips).append(base)
                elif p[f]=='?':ambiguities.append(base)
        return {'claims':[{'id':c['id'],'claim':c['claim'],'lower':lo[j],'upper':hi[j],'state':st[j]} for j,c in enumerate(self.claims)],'relevant_unexamined':tasks,'dispensable_for_current_claim_states':skips,'examined_ambiguities':ambiguities,'scope':'Finite archived coding only; no review quality, search completeness, or semantic validation.'}

def main():
    p=argparse.ArgumentParser(description=__doc__);p.add_argument('spec');p.add_argument('csv');p.add_argument('out');a=p.parse_args()
    s=json.loads(Path(a.spec).read_text());e=Engine(s['fields'],s['claims'])
    if not all(isinstance(s.get(k),str) and s[k].strip() for k in ('cohort','unit','assumptions')):raise ValueError('cohort, unit and assumptions required')
    with open(a.csv,newline='',encoding='utf-8-sig') as f:out=e.audit(list(csv.DictReader(f)))
    out['specification']=s;Path(a.out).write_text(json.dumps(out,indent=2)+'\n')
if __name__=='__main__':main()
