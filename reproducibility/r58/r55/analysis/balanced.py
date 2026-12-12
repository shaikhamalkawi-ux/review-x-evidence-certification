"""Exact unit-cost robust disclosure for fixed binary count constraints.
Each capacity counts additional known matches (or nonmatches) in one disjoint block.
Initial known values are not withdrawn. Unknown reference values cannot be disclosed.
"""
from bisect import bisect_right
from itertools import product

def waterfill(cap, m):
    if not cap or any(type(c)!=int or c<0 for c in cap) or not 0<=m<=sum(cap): raise ValueError('invalid capacity or total')
    lo,hi=0,max(cap)
    while lo<hi:
        t=(lo+hi+1)//2
        if sum(min(c,t) for c in cap)<=m:lo=t
        else:hi=t-1
    x=[min(c,lo) for c in cap]; rem=m-sum(x)
    for i,c in enumerate(cap):
        if rem and x[i]<c:x[i]+=1;rem-=1
    assert rem==0
    return x

def surviving(x,k):
    return sum(x)-sum(sorted(x,reverse=True)[:k])

def minimum(cap, requirements):
    """requirements [(k,r), ...]: at least r additional values survive any <=k blocks."""
    if not cap or any(type(c)!=int or c<0 for c in cap):raise ValueError('invalid capacity')
    ms=[]; ranked=sorted(cap,reverse=True); prefix=[0]
    for x in ranked:prefix.append(prefix[-1]+x)
    for k,r in requirements:
        if type(k)!=int or type(r)!=int or not 0<=k<=len(cap) or r<0:raise ValueError('invalid requirement')
        if r==0:ms.append(0);continue
        if prefix[-1]-prefix[k]<r:raise ValueError('infeasible')
        if k==0:ms.append(r);continue
        # S(t)-kt is concave, maximized at the kth largest capacity (ties permitted).
        lo,hi=0,ranked[k-1]
        while lo<hi:
            t=(lo+hi)//2
            if sum(min(c,t) for c in cap)-k*t>=r:hi=t
            else:lo=t+1
        assert sum(min(c,lo) for c in cap)-k*lo>=r
        ms.append(r+k*lo)
    m=max(ms,default=0);x=waterfill(cap,m)
    assert all(surviving(x,k)>=r for k,r in requirements)
    return m,x,ms
