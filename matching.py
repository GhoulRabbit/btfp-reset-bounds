"""Universal exclusion of any three identifiers with principal information.
Use mobile payment blocks left after protecting the final installment.
All arithmetic is integral except for the exact Fraction gain bounds.
"""
from fractions import Fraction
from collections import Counter,defaultdict
from heapq import nlargest
from accounts import *

EXCEPTION={65,68,1587}
UNIT=500000
def mobile(plan):
    due=Counter()
    mass=Counter()
    safe=Counter()
    for a in L:
        if a.no in RECEIVER:continue
        eligible=screen(a,EVENT,540)
        if eligible:safe[a.bank]+=Fraction(error2(a,EVENT),200)
        final=(a.f-EVENT).days
        for h,p in plan[a.no]:
            k,r=divmod(p,UNIT)
            # For a nonzero remainder or a final payment, retain one whole
            # block too, when available. A small final bullet stays intact.
            if k and (r or h==final):k-=1
            locked=p-UNIT*k
            assert not locked or locked>=UNIT or (a.n==p and h==final)
            assert h!=final or locked>0
            if h>0 and eligible:
                safe[a.bank]+=Fraction(locked*(a.c-476)*h,100*BASIS)
            mass[a.no]+=k
            due[T+h]+=k
    assert sum(mass.values())==sum(due.values())==149139318
    assert len(safe)==547 and max(safe.values())<Fraction(95847,1000)
    return due,mass,safe

def largest_three(extra):
    keys=nlargest(4,extra,key=extra.get)
    if set(keys[:3])==EXCEPTION:
        keys.pop(2)
    return sum(extra[b]for b in keys[:3])

def windows(plan):
    due,mass,safe=mobile(plan)
    sums=[];running=0
    for j in range(J):
        running+=due[j];sums.append(running)
    # All left endpoints, including originations outside the screen.
    starts=defaultdict(list)
    for a in L:
        if a.no not in RECEIVER:starts[idx(a.s)].append(a)
    ends=sorted({T}|{idx(a.f) for a in L if a.no not in RECEIVER and a.f>EVENT})
    totals=Counter()
    by_end=defaultdict(Counter)
    eligible=Counter()
    for i in sorted(starts,reverse=True):
        for a in starts[i]:
            j=idx(a.f);k=mass[a.no]
            totals[j]+=k
            if screen(a,EVENT,540):
                by_end[j][a.bank]+=k
                eligible[a.bank]+=k
        if i>=T:continue
        base=sum(v for j,v in totals.items()if j<T)
        extra=eligible.copy()
        for j in ends:
            base+=totals[j]
            extra.subtract(by_end[j])
            high=largest_three(extra)
            room=sums[j]-sums[i]-base
            assert room>=high>=0
            if high:
                yield [date_of(i),date_of(j),sums[j]-sums[i],base,high,room-high]

def reassign(plan,chosen):
    """A constructive check. Use the earliest available deadline at each date."""
    from heapq import heappush,heappop
    assert len(chosen)<=3 and set(chosen)!=EXCEPTION
    due,mass,_=mobile(plan)
    queue=[]
    opening=defaultdict(list)
    kept=defaultdict(Counter)
    for a in L:
        if a.no in RECEIVER:continue
        f=idx(a.f)
        if a.bank in chosen and screen(a,EVENT,540):f=T
        if mass[a.no]:opening[idx(a.s)+1].append((f,a.no,mass[a.no]))
        for h,p in plan[a.no]:
            n,r=divmod(p,UNIT)
            if n and (r or T+h==idx(a.f)):n-=1
            if p-UNIT*n:kept[a.no][h]=p-UNIT*n
    for j in range(J):
        for job in opening[j]:heappush(queue,job)
        capacity=due[j]
        while capacity:
            deadline,no,k=heappop(queue)
            assert j<=deadline and business(date_of(j))
            n=min(capacity,k)
            kept[no][j-T]+=n*UNIT
            capacity-=n
            if k>n:heappush(queue,(deadline,no,k-n))
    assert not queue
    result=[]
    for a in L:
        p=plan[a.no] if a.no in RECEIVER else sorted(kept[a.no].items())
        assert sum(w for h,w in p)==a.n and p[-1][0]==idx(a.f)-T
        if len(p)>1:
            assert min(w for h,w in p)>=UNIT
            result.append([a.no,p[:-1]])
    return dict(id='transport',hurdle=10000,discount_bp=540,receipts=False,payments=result)
