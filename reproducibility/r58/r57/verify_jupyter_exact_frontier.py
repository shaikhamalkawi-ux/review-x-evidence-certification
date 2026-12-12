#!/usr/bin/env python3
"""R57 candidate: exact single-form-block frontier and nominal tie characterization.
No optimizer, third-party libraries or raw-data redistribution. Use pinned source + R56 replay.
Proof in SCIENTIFIC_NOTE.md. This verifies the finite literal-code model, not study coding truth.
"""
import argparse, csv, hashlib, io, json, re, zipfile, math
from collections import Counter
from itertools import product, combinations
from functools import lru_cache
from pathlib import Path

REPLAY='a81099cbde18748d72c42b7ce0560c3ef60d5b3f88d0a748fdb3691716bc89c8'
SOURCE='acd38b17c40f7ada37d2b00dfb17be3b74836f643b4dd0d396122a7480d9ff04'
PROJECTION='02c5cf979e0e9c51ab599df8387368530d48dc0acaab02da49b6af93329563a0'
BUDGETS=(0,1,2,3,5,10)
PRES=(5,11,14); MAJ=(6,9,12,15); C=16
QUESTIONS=('Was the research done with an industry collaborator?', 'What type of solution has been proposed?', 'How do developers provide access to their solutions?')
KEYS=list(map(''.join,product('01',repeat=3)))
def require(v,msg):
    if not v: raise ValueError(msg)
def sha(b): return hashlib.sha256(b).hexdigest()
def read(z,n): return list(csv.DictReader(io.StringIO(z.read(n).decode('utf-8-sig'))))
def state(l,u): return 'T' if l>0 else 'F' if u<=0 else 'U'
def response(lines,q):
    hits=[i for i,s in enumerate(lines) if re.fullmatch(r'\s*#{1,6}\s+'+re.escape(q)+r'\s*',s,re.I)]
    require(len(hits)==1,'source question '+q); a=hits[0]+1
    b=next((i for i in range(a,len(lines)) if re.match(r'^\s*(#{1,6}\s|---\s*$)',lines[i])),len(lines))
    v=' '.join(s.strip() for s in lines[a:b] if s.strip());require(v,'empty source response');return v

def direct(k):
    a,b,c=map(int,k); out=[a,2*a-1,b,c]
    for x,y in product((0,1),repeat=2):
        m=int((b,c)==(x,y));out.extend((m,m*a,m*(2*a-1)))
    return tuple(out)

def independent_ext(p):
    # Closed formulas from the literal predicates, not table enumeration.
    a,b,c=p; alo,ahi=int(a=='1'),int(a!='0');l=[alo,2*alo-1,int(b=='1'),int(c=='1')];u=[ahi,2*ahi-1,int(b!='0'),int(c!='0')]
    for x,y in product('01',repeat=2):
        ml=int(b==x and c==y);mu=int(b in ('?',x) and c in ('?',y))
        l.extend((ml,ml*alo, -mu if alo==0 else ml));u.extend((mu,mu*ahi,mu if ahi==1 else -ml))
    return tuple(l)+tuple(-v for v in u)

@lru_cache(None)
def endpoint(p):
    v=[direct(q) for q in KEYS if all(x=='?' or x==y for x,y in zip(p,q))]
    r=tuple(min(t) for t in zip(*v))+tuple(-max(t) for t in zip(*v))
    require(r==independent_ext(p),'closed formula vs truth table '+p);return r

def totals(pp):
    z=[endpoint(p) for p in pp];return tuple(sum(v) for v in zip(*z))
def states(t): return tuple(state(t[j],-t[C+j]) for j in range(C))
def options(p): return [''.join(x) for x in product(*[('?',v) if v in '01' else ('?',) for v in p])]

def elementary_oracle():
    # Independently test the exact robust-margin equivalence for abstract local
    # upper contributions -1,0,1 and lower presence contributions 0,1.
    count=0
    for n in range(1,7):
        for vec in product((-1,0,1),repeat=n):
            for k in range(n+1):
                actual=all(sum(vec)+sum(1-vec[i] for i in s)<=0 for h in range(k+1) for s in combinations(range(n),h))
                require(actual==(sum(vec)<=-2*k),'negative margin lemma');count+=1
        for vec in product((0,1),repeat=n):
            for k in range(n+1):
                actual=all(sum(vec)-sum(vec[i] for i in s)>0 for h in range(k+1) for s in combinations(range(n),h))
                require(actual==(sum(vec)>=k+1),'presence lemma');count+=1
    return count

def verify(replay, source):
    require(sha(replay.read_bytes())==REPLAY and sha(source.read_bytes())==SOURCE,'input SHA mismatch')
    with zipfile.ZipFile(replay) as z, zipfile.ZipFile(source) as orig:
        require(z.testzip() is None and orig.testzip() is None,'ZIP integrity')
        with zipfile.ZipFile(io.BytesIO(z.read('baseline/R55_Reviewer_Replay_PRIVATE.zip'))) as y:
            require(y.testzip() is None,'nested replay integrity');m=json.loads(y.read('inputs/INPUT_MANIFEST.json'))
            for n,v in m.items(): require(sha(y.read('inputs/'+n))==v['sha256'],'input manifest '+n)
            ref=read(y,'inputs/Jupyter/reference.csv'); base=read(y,'inputs/Jupyter/initial.csv'); blocks=read(y,'inputs/Jupyter/blocks.csv');spec=json.loads(y.read('inputs/Jupyter/spec.json'));cs=spec['claims'];names=[r['unit_id'] for r in ref]; raw=[''.join(r[f] for f in 'ABC') for r in ref];N=len(raw)
            require(N==146 and len(set(names))==N and [r['unit_id'] for r in base]==names==[r['unit_id'] for r in blocks] and [r['block_id'] for r in blocks]==names and all(''.join(r[f] for f in 'ABC')=='???' for r in base),'cohort/block/initial assumptions')
            require(spec['fields']==list('ABC') and len(cs)==C and all(c['offset']==0 for c in cs) and all(tuple(c['table'][k] for c in cs)==direct(k) for k in KEYS),'frozen truth tables')
            members=sorted(n for n in orig.namelist() if n.startswith('data_extraction_forms/') and n.lower().endswith('.md'))
            require(members==names and len(members)==len(set(members)),'original form identity/order')
            projection=[]
            for r,p,n in zip(ref,raw,names):
                vals=[response(orig.read(n).decode('utf-8-sig').splitlines(),q) for q in QUESTIONS];a,b,c=map(str.casefold,vals); code=('1' if a=='yes' else '0' if a=='no' else '?')+str(int(b=='developed solution'))+str(int(c=='tool'))
                require(code==p and vals==[r[f+'_response'] for f in 'ABC'] and r['source_locator']==n,'source literal mismatch')
                projection.append(dict(unit_id=n,block_id=n,source_locator=n,**dict(zip('ABC',code))))
            require(sha(json.dumps(projection,sort_keys=True,ensure_ascii=False,separators=(',',':')).encode())==PROJECTION,'source projection hash')
            require(sum(v!='?' for p in raw for v in p)==422,'determinate field count')
            for p in map(''.join,product('01?',repeat=3)): endpoint(p)
            b=endpoint('???');initial=tuple(N*x for x in b);full=totals(raw);ss=states(full); require(ss.count('U')==1 and ss[8]=='U' and all(ss[j]=='T' for j in PRES) and all(ss[j]=='F' for j in MAJ),'reference states')
            # Exact full-register radii: direct sort of all per-form margin changes.
            radii={}; sides={}
            for j,s in enumerate(ss):
                if s=='U':continue
                side=j if s=='T' else C+j;target=1 if s=='T' else 0
                losses=sorted((endpoint(p)[side]-b[side] for p in raw),reverse=True); require(all(v>=0 for v in losses),'domain monotonicity')
                r=next((h for h in range(1,N+1) if full[side]-sum(losses[:h])<target),None);radii[j]=r;sides[j]=side
            require(sum(r is None or r>1 for r in radii.values())==14,'full protection')
            def cap(j,k): return k if radii[j] is None else min(k,radii[j]-1)
            nominal=json.loads(z.read('results/Jupyter_k0.json'));d=nominal['dual'];den=d['denominator'];terms=d['terms']; w={t['side']:t['y'] for t in terms}
            require(den==1000000 and len(terms)==7 and w=={**{j:den for j in PRES},**{C+j:2*den for j in MAJ}} and all(t['budget']==0 and not t['z'] and t['required']==(1 if t['side']<C else N) for t in terms),'pinned nominal dual structure')
            adj={};allowed={}; counts=Counter(raw)
            for p in counts:
                adj[p]={q:den*sum(v!='?' for v in q)-sum(w[s]*(endpoint(q)[s]-b[s]) for s in w) for q in options(p)}
                m0=min(adj[p].values());allowed[p]=sorted(q for q in adj[p] if adj[p][q]==m0)
                expected=sorted([p,'0??'] if p[0]=='0' else [p,'?'+p[1:]] if p[0]=='1' else [p]);require(allowed[p]==expected,'minimum-face options '+p)
            row_term=sum(counts[p]*min(v.values()) for p,v in adj.items());base_num=sum(t['y']*t['required'] for t in terms)+row_term
            require(base_num==d['numerator']==299*den and d['certified_lower']==299,'exact nominal lower')
            def decode(wit):
                pp=[list('???') for _ in raw];seen=set()
                for x in wit:
                    i=x['row'];f='ABC'.index(x['field']);require(type(i) is int and 0<=i<N and (i,f) not in seen and x['value']==raw[i][f] in '01' and x['unit_id']==names[i]==x['source_locator'],'witness source');pp[i][f]=x['value'];seen.add((i,f))
                return list(map(''.join,pp))
            checks=Counter()
            def audit(pp,k):
                require(len(pp)==N and all(p in options(r) for p,r in zip(pp,raw)),'admissible witness');t=totals(pp);require(states(t)==ss and (t[8],t[C+8])==(full[8],full[C+8]),'nominal targets')
                protected=0; first_loss=[];caps=[]
                # For every determinate claim explicitly restore a worst subset;
                # also verify endpoint bounds by the closed formula path.
                for j,s in enumerate(ss):
                    if s=='U':first_loss.append(None);continue
                    side=sides[j];target=1 if s=='T' else 0;order=sorted(range(N),key=lambda i:(-(endpoint(pp[i])[side]-b[side]),i));ls=[endpoint(pp[i])[side]-b[side] for i in order];require(all(v>=0 for v in ls),'witness gain')
                    h=cap(j,k);bad=set(order[:h]);restored=['???' if i in bad else p for i,p in enumerate(pp)];total=totals(restored);closed=sum(independent_ext(p)[side] for p in restored)
                    require(total[side]==closed==t[side]-sum(ls[:h]) and total[side]>=target,'worst subset restoration');checks['capped_worst_subset_checks']+=1
                    first_loss.append(next((v for v in range(1,N+1) if t[side]-sum(ls[:v])<target),None));protected+=int(t[side]-sum(ls[:k])>=target);caps.append(h)
                # Explicit all single-form withdrawals, for every claim incl U.
                lost=[0]*C
                for i in range(N):
                    restored=pp.copy();restored[i]='???';q=totals(restored);cl=tuple(sum(v) for v in zip(*(independent_ext(p) for p in restored)));require(q==cl,'single withdrawal two paths')
                    for j,s in enumerate(ss): lost[j]+=int(s!='U' and state(q[j],-q[C+j])!=s);checks['single_form_claim_checks']+=1
                return {'cost':sum(v!='?' for p in pp for v in p),'protected_requested':protected,'protected_one':sum(s!='U' and n==0 for s,n in zip(ss,lost)),'loss_pairs_one':sum(lost),'critical_forms_one':lost,'first_loss':first_loss,'nominal_bounds':[[t[j],-t[C+j]] for j in range(C)]}
            results=[]; ties=[]
            for k in BUDGETS:
                old=json.loads(y.read(f'results/hybrid_certificates/Jupyter_k{k}_certificate.json'));new=json.loads(z.read(f'results/Jupyter_k{k}.json'))
                name='R56 compact' if new['witness'] is not None and new['mip_incumbent']<=old['upper'] else 'R55 retained hybrid';wit=new['witness'] if name=='R56 compact' else old['witness'];pp=decode(wit);a=audit(pp,k)
                # For a true unit presence, robustness needs L>=1+cap.
                # For a false signed subgroup majority, robustness needs U<=-2*cap.
                # Apply the SAME checked nonnegative nominal multipliers to stronger necessary constraints.
                req={j:1+cap(j,k) for j in PRES};req.update({C+j:N+2*cap(j,k) for j in MAJ})
                num=sum(w[s]*req[s] for s in w)+row_term;require(num%den==0,'integer lower');lb=num//den
                t=totals(pp);require(all(t[s]-initial[s]>=req[s] for s in req),'strengthened constraints at upper witness')
                require(lb==a['cost']==new['retained_upper'],'exact frontier closure')
                results.append({'budget':k,'previous_interval':[new['retained_lower'],new['retained_upper']],'exact_minimum':lb,'witness':name,'protected_of_15':a['protected_requested'],'caps':{cs[j]['id']:cap(j,k) for j in (*PRES,*MAJ)},'integer_bound_numerator':num,'witness_audit':a})
            # Every equality-cost witness must choose ONLY adjusted-cost minimizers and
            # saturate each positive dual term. The row pattern choices then force the
            # group counts below; these force all claim bounds and protection counts.
            group_info={};all_nominal_count=1
            for group in map(''.join,product('01',repeat=2)):
                n0,n1,nu=(counts[a+group] for a in '01?'); nf=n1+nu; pos=int(n1>0)
                require(nf<=n0 and (group!='01')==bool(n1) and nf>=2,'group face structure')
                all_nominal_count*=math.comb(n0,nf)*(n1 if pos else 1)
                group_info[group]={'negative':n0,'positive':n1,'ambiguous':nu,'negative_full_selected':nf,'positive_full_selected':pos,'known_scope_count':2*nf}
            # Construct both extreme-index selections; all such assignments have same
            # row-type / selected-pattern multiplicities, hence same sum and loss multisets.
            for label,reverse in [('constructed_first',False),('constructed_last',True)]:
                pp=['0??' if p[0]=='0' else '?'+p[1:] for p in raw]
                for g,v in group_info.items():
                    for a,n in [('0',v['negative_full_selected']),('1',v['positive_full_selected'])]:
                        idx=sorted((i for i,p in enumerate(raw) if p==a+g),reverse=reverse)
                        for i in idx[:n]: pp[i]=raw[i]
                a=audit(pp,0);require(a['cost']==299 and a['protected_one']==8,'constructed nominal face');ties.append({'name':label,**a})
            for label,wit in [('archived_R12',json.loads(y.read('inputs/Jupyter/k0_certificate.json'))['witness']),('archived_R56',nominal['witness'])]:
                pp=decode(wit);a=audit(pp,0);t=totals(pp);require(a['cost']==299 and a['protected_one']==8 and all(q in allowed[p] for p,q in zip(raw,pp)) and all(t[x['side']]-initial[x['side']]==x['required'] for x in terms),'archived face saturation');ties.append({'name':label,**a})
            require(all(t['nominal_bounds']==ties[0]['nominal_bounds'] and t['critical_forms_one']==ties[0]['critical_forms_one'] and t['first_loss']==ties[0]['first_loss'] for t in ties),'nominal tie invariance')
            # A deterministic constructive extension across EVERY integer budget.
            # The lower bound above is valid for any k; the following independently
            # checks sufficiency of the chosen row counts against the entire frozen
            # family, including the unresolved endpoints. No solver is used.
            complete_frontier=[]
            for k in range(N+1):
                pp=['0??' if p[0]=='0' else '?'+p[1:] for p in raw]
                for gi,g in enumerate(map(''.join,product('01',repeat=2))):
                    v=group_info[g]; n0=v['negative_full_selected']+2*cap(6+3*gi,k)
                    n1=1+cap(5+3*gi,k) if v['positive'] else 0
                    require(n0<=v['negative'] and n1<=v['positive'],'constructive capacity')
                    for a,n in [('0',n0),('1',n1)]:
                        ix=[i for i,p in enumerate(raw) if p==a+g]
                        for i in ix[:n]: pp[i]=raw[i]
                require(all(q in allowed[p] for p,q in zip(raw,pp)),'constructive options')
                t=totals(pp);require(states(t)==ss and (t[8],t[C+8])==(full[8],full[C+8]),'constructive nominal states/endpoints');checks['all_budget_nominal_claim_checks']+=C
                protected=0
                for j,side in sides.items():
                    h=cap(j,k);target=1 if ss[j]=='T' else 0
                    ix=sorted(range(N),key=lambda i:(-(endpoint(pp[i])[side]-b[side]),i));bad=set(ix[:h]);restored=['???' if i in bad else p for i,p in enumerate(pp)]
                    exact=sum(endpoint(p)[side] for p in restored);closed=sum(independent_ext(p)[side] for p in restored)
                    require(exact==closed==t[side]-sum(endpoint(pp[i])[side]-b[side] for i in bad) and exact>=target,'constructive capped worst subset');checks['all_budget_capped_worst_subset_checks']+=1
                    protected+=int(t[side]-sum(endpoint(pp[i])[side]-b[side] for i in ix[:k])>=target)
                require(protected==sum(r is None or r>k for r in radii.values()),'constructive full-budget protection')
                req={j:1+cap(j,k) for j in PRES};req.update({C+j:N+2*cap(j,k) for j in MAJ})
                num=sum(w[s]*req[s] for s in w)+row_term; cost=sum(v!='?' for p in pp for v in p)
                require(num==cost*den and all(t[s]-initial[s]>=req[s] for s in req),'constructive lower=upper');checks['all_budget_exact_cost_checks']+=1
                complete_frontier.append({'budget':k,'exact_cost':cost,'protected_of_15':protected})
            require(all(complete_frontier[r['budget']]['exact_cost']==r['exact_minimum'] for r in results),'six budget crosscheck')
            require(all(a['exact_cost']<=b0['exact_cost'] for a,b0 in zip(complete_frontier,complete_frontier[1:])) and complete_frontier[-1]['exact_cost']==422,'monotone full closure')
            checks['small_finite_lemma_oracle']=elementary_oracle();checks['input_manifest_entries']=len(m);checks['source_literal_codes']=3*N;checks['source_literal_responses']=3*N;checks['local_pattern_formula_checks']=27;checks['nominal_face_patterns']=sum(len(v) for v in adj.values());checks['exact_cost_bounds']=len(results)
            return {'status':'R57_CANDIDATE_EXACT_FRONTIER_PASS','source_sha256':SOURCE,'replay_sha256':REPLAY,'projection_sha256':PROJECTION,'n_forms':N,'blocks':N,'determinate_values':422,'claims':[c['id'] for c in cs],'full_bounds':[[full[j],-full[C+j]] for j in range(C)],'full_first_loss':{cs[j]['id']:v for j,v in radii.items()},'raw_pattern_counts':dict(sorted(counts.items())),'dual_denominator':den,'dual_row_term':row_term,'nominal_lower_numerator':base_num,'nominal_allowed_patterns':allowed,'group_face':group_info,'nominal_exact_protected_range':[8,8],'nominal_witness_count_as_coordinate_subsets':str(all_nominal_count),'nominal_ties':ties,'frontier':results,'complete_frontier':complete_frontier,'checks':dict(checks),'scope':'Exact only for frozen 146-form literal predicates, all-unknown initial patterns, Cartesian completions, one form per fixed disjoint block, unit additional-value cost and capped full-register attainable protection. No solver or human recoding. R56 manuscript unchanged.'}

if __name__=='__main__':
    p=argparse.ArgumentParser();p.add_argument('--replay',type=Path,required=True);p.add_argument('--source',type=Path,required=True);p.add_argument('--out',type=Path,required=True);a=p.parse_args();r=verify(a.replay,a.source);a.out.mkdir(parents=True,exist_ok=True);(a.out/'JUPYTER_EXACT_FRONTIER.json').write_text(json.dumps(r,indent=2)+'\n');
    with (a.out/'JUPYTER_ALL_BUDGETS.csv').open('w',newline='') as f:
        w=csv.DictWriter(f,fieldnames=list(r['complete_frontier'][0]));w.writeheader();w.writerows(r['complete_frontier'])
    print(json.dumps({'status':r['status'],'frontier':[{k:v for k,v in d.items() if k not in ('caps','witness_audit')} for d in r['frontier']],'checks':r['checks'],'nominal_protection':r['nominal_exact_protected_range']},indent=2))
